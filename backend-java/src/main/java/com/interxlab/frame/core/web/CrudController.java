package com.interxlab.frame.core.web;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.function.Supplier;

import jakarta.persistence.criteria.CriteriaBuilder;
import jakarta.persistence.criteria.Path;
import jakarta.persistence.criteria.Predicate;
import jakarta.persistence.criteria.Root;
import jakarta.validation.ConstraintViolation;
import jakarta.validation.Validator;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.http.HttpStatus;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.servlet.support.ServletUriComponentsBuilder;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.interxlab.frame.config.FrameProperties;
import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FieldError;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.core.entity.DeleteMode;
import com.interxlab.frame.core.entity.FrameRepository;
import com.interxlab.frame.core.entity.Removals;
import com.interxlab.frame.core.entity.SoftDeleteEntity;
import com.interxlab.frame.core.entity.SoftDeletes;
import com.interxlab.frame.core.text.Names;
import com.interxlab.frame.users.security.CurrentUser;

public abstract class CrudController<E extends SoftDeleteEntity, W> {

    public static final String PAGE = "page";
    public static final String PAGE_SIZE = "page_size";
    public static final String NO_PAGE = "no_page";
    public static final String DETAIL = "detail";
    public static final String VIEW = "view";
    public static final String VIEW_OPTIONS = "options";
    public static final Set<String> RESERVED_PARAMS = Set.of(PAGE, PAGE_SIZE, NO_PAGE, DETAIL, VIEW, DeleteMode.PARAM);

    private static final Set<String> TRUE_WORDS = Set.of("1", "true", "yes", "y", "on");
    private static final String IS_DELETED = "is_deleted";

    @Autowired
    private CrudQueries queries;
    @Autowired
    private SoftDeletes softDeletes;
    @Autowired
    private Removals removals;
    @Autowired
    private ObjectMapper json;
    @Autowired
    private Validator validator;
    @Autowired
    private TransactionTemplate transactions;
    @Autowired
    private FrameProperties properties;

    protected abstract Class<E> entityType();

    protected abstract FrameRepository<E, Long> repository();

    protected abstract Object listView(E row);

    protected Object detailView(E row) {
        return listView(row);
    }

    protected abstract Class<W> writeType();

    protected abstract W writeView(E row);

    protected abstract E create(W body, CurrentUser actor);

    protected abstract void update(E row, W body, CurrentUser actor);

    protected Map<String, FilterField> filterFields() {
        return Map.of();
    }

    protected Specification<E> declaredRows() {
        return (root, query, cb) -> null;
    }

    protected Sort defaultOrdering() {
        return Sort.by("id");
    }

    protected List<String> selectList() {
        return List.of();
    }

    protected List<String> selectDetail() {
        return selectList();
    }

    protected List<String> optionFields() {
        return List.of();
    }

    protected boolean unpagedByDefault() {
        return false;
    }

    protected boolean canViewDeleted(CurrentUser user) {
        return user.hasFullPower();
    }

    @GetMapping
    public Object list(@RequestParam MultiValueMap<String, String> params) {
        DeleteMode mode = readMode(params);
        Specification<E> rows = rowsFor(params, mode);
        String view = params.getFirst(VIEW);
        if (view != null) {
            return read(mode, () -> options(view, rows));
        }
        boolean detail = isTrue(params.getFirst(DETAIL));
        List<String> graph = detail ? selectDetail() : selectList();
        if (isTrue(params.getFirst(NO_PAGE)) || (unpagedByDefault() && !params.containsKey(PAGE))) {
            return read(mode, () -> render(withinCap(queries.rows(entityType(), rows, defaultOrdering(), 0,
                    properties.paging().noPageMaxRows() + 1, graph)), detail, mode));
        }
        int size = pageSize(params.getFirst(PAGE_SIZE));
        int page = pageNumber(params.getFirst(PAGE));
        return read(mode, () -> {
            long count = queries.count(entityType(), rows);
            if (page > 1 && (long) (page - 1) * size >= count) {
                throw new FrameException(CoreCodes.NOT_FOUND, "없는 페이지입니다.");
            }
            List<JsonNode> results = render(queries.rows(entityType(), rows, defaultOrdering(), (page - 1) * size, size, graph),
                    detail, mode);
            Map<String, Object> meta = new LinkedHashMap<>();
            meta.put("count", count);
            meta.put(PAGE, page);
            meta.put(PAGE_SIZE, size);
            meta.put("next", (long) page * size < count ? pageLink(page + 1) : null);
            meta.put("previous", page > 1 ? pageLink(page - 1) : null);
            return new SuccessBody(true, CoreCodes.OK.name(), CoreCodes.OK.number(), "", meta, results);
        });
    }

    @GetMapping("/{id}")
    public Object retrieve(@PathVariable long id, @RequestParam MultiValueMap<String, String> params) {
        DeleteMode mode = readMode(params);
        Specification<E> rows = rowsFor(params, mode);
        return read(mode, () -> queries.one(entityType(), rows, id, selectDetail())
                .map(row -> render(row, detailView(row), mode))
                .orElseThrow(() -> new FrameException(CoreCodes.NOT_FOUND)));
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Object create(@RequestBody JsonNode body) {
        W input = valid(convert(body));
        E row = create(input, CurrentUser.require());
        saved(() -> repository().saveAndFlush(row));
        return render(row, detailView(row), DeleteMode.ALIVE);
    }

    @PutMapping("/{id}")
    public Object update(@PathVariable long id, @RequestBody JsonNode body) {
        E row = lockForWrite(id);
        apply(row, valid(convert(body)));
        return render(row, detailView(row), DeleteMode.ALIVE);
    }

    @PatchMapping("/{id}")
    public Object partialUpdate(@PathVariable long id, @RequestBody JsonNode body) {
        E row = lockForWrite(id);
        if (!body.isObject()) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED, "JSON 객체를 보내 주세요.");
        }
        ObjectNode merged = json.valueToTree(writeView(row));
        merged.setAll((ObjectNode) body);
        apply(row, valid(convert(merged)));
        return render(row, detailView(row), DeleteMode.ALIVE);
    }

    @DeleteMapping("/{id}")
    public SuccessBody destroy(@PathVariable long id) {
        E row = lockForWrite(id);
        removals.remove(row, CurrentUser.require());
        return EnvelopeAdvice.envelope(Map.of("id", id), 200, "삭제했습니다.");
    }

    protected E lockForWrite(long id) {
        return repository().lockById(id).orElseThrow(() -> new FrameException(CoreCodes.NOT_FOUND));
    }

    protected <P> P reference(FrameRepository<P, Long> parents, Long id, String field) {
        if (id == null) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED, null, List.of(new FieldError(field, "required", "꼭 넣어야 합니다.")));
        }
        return parents.findById(id).orElseThrow(() -> new FrameException(CoreCodes.VALIDATION_FAILED, null,
                List.of(new FieldError(field, "does_not_exist", "없거나 지워진 대상입니다."))));
    }

    protected JsonNode render(E row, Object view, DeleteMode mode) {
        JsonNode node = json.valueToTree(view);
        if (node instanceof ObjectNode object) {
            object.remove(IS_DELETED);
            if (mode == DeleteMode.ALL) {
                object.put(IS_DELETED, row.isDeleted());
            }
        }
        return node;
    }

    private void apply(E row, W input) {
        update(row, input, CurrentUser.require());
        saved(() -> repository().flush());
    }

    private static void saved(Runnable write) {
        try {
            write.run();
        } catch (DataIntegrityViolationException clash) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED, "다른 행과 겹치거나 맞지 않는 값이 있습니다.");
        }
    }

    private List<JsonNode> render(List<E> rows, boolean detail, DeleteMode mode) {
        return rows.stream().map(row -> render(row, detail ? detailView(row) : listView(row), mode)).toList();
    }

    private List<E> withinCap(List<E> rows) {
        int cap = properties.paging().noPageMaxRows();
        if (rows.size() > cap) {
            throw new FrameException(CoreCodes.TOO_MANY_ROWS, null, List.of(new FieldError(NO_PAGE, "too_many_rows",
                    "한 번에 " + cap + "행까지 받을 수 있습니다. ?page=1 처럼 페이지로 나눠 받아 주세요.")));
        }
        return rows;
    }

    private List<Map<String, Object>> options(String view, Specification<E> rows) {
        if (!VIEW_OPTIONS.equals(view)) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED, null,
                    List.of(new FieldError(VIEW, "invalid", "알 수 없는 보기입니다: " + view)));
        }
        if (optionFields().isEmpty()) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED, null,
                    List.of(new FieldError(VIEW, "invalid", "이 목록은 선택 목록을 제공하지 않습니다.")));
        }
        int cap = properties.paging().noPageMaxRows();
        List<Map<String, Object>> found = queries.options(entityType(), rows, defaultOrdering(), optionFields(), cap + 1);
        if (found.size() > cap) {
            throw new FrameException(CoreCodes.TOO_MANY_ROWS, null, List.of(new FieldError(NO_PAGE, "too_many_rows",
                    "한 번에 " + cap + "행까지 받을 수 있습니다.")));
        }
        return found;
    }

    private <R> R read(DeleteMode mode, Supplier<R> work) {
        return transactions.execute(status -> softDeletes.inMode(mode, work));
    }

    private DeleteMode readMode(MultiValueMap<String, String> params) {
        DeleteMode mode = DeleteMode.parse(params.getFirst(DeleteMode.PARAM));
        if (mode.includesDeleted() && !canViewDeleted(CurrentUser.require())) {
            throw new FrameException(CoreCodes.PERMISSION_DENIED, "삭제된 항목을 볼 권한이 없습니다.");
        }
        return mode;
    }

    private Specification<E> rowsFor(MultiValueMap<String, String> params, DeleteMode mode) {
        Map<String, FilterField> declared = filterFields();
        Set<String> unknown = new TreeSet<>(params.keySet());
        unknown.removeAll(declared.keySet());
        unknown.removeAll(RESERVED_PARAMS);
        if (!unknown.isEmpty()) {
            throw new FrameException(CoreCodes.UNKNOWN_QUERY_PARAM, null,
                    unknown.stream().map(key -> new FieldError(key, "unknown_query_param", "허용되지 않은 검색 조건입니다.")).toList());
        }
        Specification<E> filters = (root, query, cb) -> {
            List<Predicate> found = new ArrayList<>();
            declared.forEach((param, field) -> {
                Predicate one = filter(root, cb, param, field, params.get(param));
                if (one != null) {
                    found.add(one);
                }
            });
            return found.isEmpty() ? null : cb.and(found.toArray(Predicate[]::new));
        };
        return declaredRows().and(SoftDeletes.<E>rowsFor(mode)).and(filters);
    }

    private static <E> Predicate filter(Root<E> root, CriteriaBuilder cb, String param, FilterField field, List<String> values) {
        if (values == null || values.isEmpty()) {
            return null;
        }
        Path<Object> path = pathOf(root, field.path());
        return switch (field.op()) {
            case IN -> path.in(values.stream().map(v -> typed(path, v, param)).toList());
            case IS_NULL -> "true".equalsIgnoreCase(values.get(0)) ? cb.isNull(path) : cb.isNotNull(path);
            case CONTAINS -> values.get(0).isEmpty() ? null
                    : cb.like(cb.lower(path.as(String.class)), "%" + escapeLike(values.get(0).toLowerCase()) + "%", '\\');
            case EQUALS -> values.get(0).isEmpty() ? null : cb.equal(path, typed(path, values.get(0), param));
        };
    }

    private static Path<Object> pathOf(Root<?> root, String dotted) {
        Path<Object> path = null;
        for (String part : dotted.split("\\.")) {
            path = path == null ? root.get(part) : path.get(part);
        }
        return path;
    }

    private static Object typed(Path<?> path, String raw, String param) {
        Class<?> type = path.getJavaType();
        try {
            if (type == String.class) {
                return raw;
            }
            if (type == Long.class || type == long.class) {
                return Long.valueOf(raw);
            }
            if (type == Integer.class || type == int.class) {
                return Integer.valueOf(raw);
            }
            if (type == Boolean.class || type == boolean.class) {
                if (!raw.equalsIgnoreCase("true") && !raw.equalsIgnoreCase("false")) {
                    throw new IllegalArgumentException(raw);
                }
                return Boolean.valueOf(raw);
            }
        } catch (IllegalArgumentException bad) {
            throw new FrameException(CoreCodes.INVALID_FILTER_VALUE, null,
                    List.of(new FieldError(param, "invalid_filter_value", "올바른 값이 아닙니다.")));
        }
        throw new IllegalStateException("검색 조건 「" + param + "」 의 칸 형식 " + type.getName() + " 은 아직 지원하지 않습니다");
    }

    private static String escapeLike(String raw) {
        return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_");
    }

    private W convert(JsonNode body) {
        try {
            return json.treeToValue(body, writeType());
        } catch (JsonProcessingException | IllegalArgumentException bad) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED, "요청 본문의 형식이 맞지 않습니다.");
        }
    }

    private W valid(W input) {
        Set<ConstraintViolation<W>> violations = validator.validate(input);
        if (!violations.isEmpty()) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED, null, violations.stream()
                    .map(v -> new FieldError(Names.snake(v.getPropertyPath().toString()),
                            Names.snake(v.getConstraintDescriptor().getAnnotation().annotationType().getSimpleName()), v.getMessage()))
                    .sorted((a, b) -> a.field().compareTo(b.field()))
                    .toList());
        }
        return input;
    }

    private int pageSize(String raw) {
        FrameProperties.Paging paging = properties.paging();
        return raw == null ? paging.pageSize() : Math.min(positive(raw, PAGE_SIZE), paging.maxPageSize());
    }

    private static int pageNumber(String raw) {
        if (raw == null) {
            return 1;
        }
        try {
            int page = Integer.parseInt(raw);
            if (page < 1) {
                throw new NumberFormatException(raw);
            }
            return page;
        } catch (NumberFormatException bad) {
            throw new FrameException(CoreCodes.NOT_FOUND, "없는 페이지입니다.");
        }
    }

    private static int positive(String raw, String field) {
        try {
            int value = Integer.parseInt(raw);
            if (value < 1) {
                throw new NumberFormatException(raw);
            }
            return value;
        } catch (NumberFormatException bad) {
            throw new FrameException(CoreCodes.INVALID_FILTER_VALUE, null,
                    List.of(new FieldError(field, "invalid_filter_value", "1 이상의 숫자여야 합니다.")));
        }
    }

    private static boolean isTrue(String raw) {
        return raw != null && TRUE_WORDS.contains(raw.toLowerCase());
    }

    private static String pageLink(int page) {
        return ServletUriComponentsBuilder.fromCurrentRequest().replaceQueryParam(PAGE, page).toUriString();
    }
}
