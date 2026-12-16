package com.interxlab.frame.rules;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.classes;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.methods;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Stream;

import jakarta.persistence.Entity;
import jakarta.persistence.criteria.CriteriaDelete;
import jakarta.persistence.criteria.CriteriaUpdate;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.context.annotation.Configuration;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Service;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.security.ActionRoles;
import com.interxlab.frame.core.security.AllowedRoles;
import com.interxlab.frame.core.security.Public;
import com.interxlab.frame.core.security.SignedIn;
import com.interxlab.frame.core.web.CrudController;
import com.interxlab.frame.core.web.ErrorBody;
import com.interxlab.frame.core.web.ErrorWriter;
import com.tngtech.archunit.base.DescribedPredicate;
import com.tngtech.archunit.core.domain.JavaClass;
import com.tngtech.archunit.core.domain.JavaMethod;
import com.tngtech.archunit.lang.ArchCondition;
import com.tngtech.archunit.lang.ArchRule;
import com.tngtech.archunit.lang.ConditionEvents;
import com.tngtech.archunit.lang.SimpleConditionEvent;

public record FrameRules(String root, List<String> domains) {

    public static final FrameRules REPO = new FrameRules("com.interxlab.frame", List.of("sample"));

    public static final Set<String> DOMAIN_SUBPACKAGES = Set.of("entity", "dto", "web", "service", "repository");
    public static final Set<String> CORE_TO_USERS_DOORS = Set.of("users.security.CurrentUser", "users.entity.Tier");
    public static final String SETTINGS_CLASS = "config.FrameProperties";
    public static final Set<String> CRUD_FLOW = Set.of("list", "retrieve", "partialUpdate", "destroy");
    public static final int FRAME_FILE_MAX_LINES = 500;
    public static final Set<String> UPPERCASE_ALLOWED = Set.of("CLAUDE.md", "AGENTS.md", "SKILL.md", "STATUS.md", "TOC.md");
    public static final Set<String> SKIP_DIRS = Set.of("target", ".git", ".idea", "floorplan", "node_modules");
    public static final String BULK_DELETE_HOME = "FrameRepositoryImpl.java";

    private String pkg(String name) {
        return root + "." + name;
    }

    private String[] frame() {
        return new String[] {pkg("core.."), pkg("users..")};
    }

    private String[] domainPackages() {
        return domains.stream().map(d -> pkg(d + "..")).toArray(String[]::new);
    }

    private DescribedPredicate<JavaClass> inDomain() {
        return DescribedPredicate.describe("도메인 코드", c -> domains.stream().anyMatch(d -> c.getPackageName().startsWith(pkg(d)))
                && !outermost(c).getSimpleName().endsWith("Test") && !outermost(c).getSimpleName().endsWith("Support"));
    }

    private static JavaClass outermost(JavaClass c) {
        JavaClass top = c;
        while (top.getEnclosingClass().isPresent()) {
            top = top.getEnclosingClass().get();
        }
        return top;
    }

    public ArchRule dep1FrameDoesNotKnowDomainsOrConfig() {
        DescribedPredicate<JavaClass> banned = DescribedPredicate.describe("도메인 · 설정(설정값 객체 제외)",
                c -> domains.stream().anyMatch(d -> c.getPackageName().startsWith(pkg(d)))
                        || (c.getPackageName().startsWith(pkg("config")) && !c.getName().startsWith(pkg(SETTINGS_CLASS))));
        return noClasses().that().resideInAnyPackage(frame()).should().dependOnClassesThat(banned)
                .as("DEP-1 틀(core · users)은 도메인과 config 를 모른다. 설정값 객체 FrameProperties 만 읽는다");
    }

    public ArchRule dep2CoreReachesUsersOnlyThroughDoors() {
        DescribedPredicate<JavaClass> outside = DescribedPredicate.describe("정해진 입구 밖의 users",
                c -> c.getPackageName().startsWith(pkg("users"))
                        && CORE_TO_USERS_DOORS.stream().noneMatch(door -> c.getName().equals(pkg(door))));
        return noClasses().that().resideInAPackage(pkg("core..")).should().dependOnClassesThat(outside)
                .as("DEP-2 core 는 users 의 정해진 입구(CurrentUser · Tier)로만 들어간다");
    }

    public ArchRule dep3DomainsUseOnlyTheFrame() {
        return noClasses().that(inDomain()).should().dependOnClassesThat(DescribedPredicate.describe("config",
                        c -> c.getPackageName().startsWith(pkg("config"))))
                .orShould(new ArchCondition<JavaClass>("다른 도메인을 쓰지 않는다") {
                    @Override
                    public void check(JavaClass item, ConditionEvents events) {
                        String own = domainOf(item);
                        item.getDirectDependenciesFromSelf().stream()
                                .map(d -> d.getTargetClass())
                                .filter(t -> domainOf(t) != null && !domainOf(t).equals(own))
                                .forEach(t -> events.add(SimpleConditionEvent.violated(item, item.getName() + " → " + t.getName())));
                    }
                })
                .as("DEP-3 도메인은 core · users 만 쓰고, 도메인끼리는 서로 모른다");
    }

    private String domainOf(JavaClass c) {
        return domains.stream().filter(d -> c.getPackageName().equals(pkg(d)) || c.getPackageName().startsWith(pkg(d) + "."))
                .findFirst().orElse(null);
    }

    public ArchRule dep4NoDomainInProductionCode() {
        return noClasses().should().resideInAnyPackage(domainPackages()).allowEmptyShould(true)
                .as("DEP-4 sample 같은 도메인 예시는 운영 코드(src/main)에 없다");
    }

    public ArchRule lay1DomainCodeLivesInKnownFolders() {
        return classes().that(inDomain()).should(new ArchCondition<JavaClass>("entity · dto · web · service · repository 안에 있다") {
            @Override
            public void check(JavaClass item, ConditionEvents events) {
                String rest = item.getPackageName().substring(pkg(domainOf(item)).length());
                String first = rest.startsWith(".") ? rest.substring(1).split("\\.")[0] : "";
                if (!DOMAIN_SUBPACKAGES.contains(first)) {
                    events.add(SimpleConditionEvent.violated(item, item.getName() + " 는 정해진 하위 폴더 밖에 있습니다"));
                }
            }
        }).as("LAY-1 도메인 코드는 entity · dto · web · service · repository 중 한 곳에 둔다");
    }

    public List<ArchRule> lay2KindsLiveInTheirFolder() {
        return List.of(
                classes().that(inDomain()).and().areAnnotatedWith(Entity.class).should().resideInAPackage("..entity")
                        .as("LAY-2 엔티티는 entity 폴더"),
                classes().that(inDomain()).and().areAnnotatedWith(RestController.class).should().resideInAPackage("..web")
                        .as("LAY-2 컨트롤러는 web 폴더"),
                classes().that(inDomain()).and().areAssignableTo(org.springframework.data.repository.Repository.class)
                        .should().resideInAPackage("..repository").as("LAY-2 저장소는 repository 폴더"),
                classes().that(inDomain()).and().areAnnotatedWith(Service.class).should().resideInAPackage("..service")
                        .as("LAY-2 서비스는 service 폴더"));
    }

    public ArchRule lay5ConfigurationOnlyInConfig() {
        return classes().that().areAnnotatedWith(Configuration.class).and().resideInAPackage(root + "..")
                .should().resideInAPackage(pkg("config"))
                .as("LAY-5 @Configuration 은 config 패키지에만 둔다");
    }

    public ArchRule view1CrudControllersDeclareTheRestTable() {
        return classes().that().areAssignableTo(CrudController.class).and().doNotHaveFullyQualifiedName(CrudController.class.getName())
                .and(inDomainOrFrame())
                .should(new ArchCondition<JavaClass>("클래스에 @AllowedRoles 나 @SignedIn 이 있다") {
                    @Override
                    public void check(JavaClass item, ConditionEvents events) {
                        boolean declared = hierarchy(item).anyMatch(c -> c.isAnnotatedWith(AllowedRoles.class) || c.isAnnotatedWith(SignedIn.class));
                        if (!declared) {
                            events.add(SimpleConditionEvent.violated(item, item.getName() + " 에 나머지 동작의 역할 표가 없습니다"));
                        }
                    }
                })
                .as("VIEW-1 공용 컨트롤러를 잇는 클래스는 나머지 동작의 역할 표(@AllowedRoles 또는 @SignedIn)를 선언한다");
    }

    public ArchRule view3CrudFlowIsNotOverridden() {
        return classes().that().areAssignableTo(CrudController.class).and().doNotHaveFullyQualifiedName(CrudController.class.getName())
                .and(inDomainOrFrame())
                .should(new ArchCondition<JavaClass>("목록 · 상세 · 쓰기 · 삭제 흐름을 덮어쓰지 않는다") {
                    @Override
                    public void check(JavaClass item, ConditionEvents events) {
                        for (JavaMethod method : item.getMethods()) {
                            if (overridesFlow(method)) {
                                events.add(SimpleConditionEvent.violated(item, method.getFullName() + " 를 덮어쓰지 말고 선언으로 표현합니다"));
                            }
                        }
                    }
                })
                .as("VIEW-3 공용 컨트롤러의 흐름(list · retrieve · create · update · partialUpdate · destroy)은 덮어쓰지 않는다");
    }

    private static boolean overridesFlow(JavaMethod method) {
        if (method.getModifiers().contains(com.tngtech.archunit.core.domain.JavaModifier.SYNTHETIC)) {
            return false;
        }
        List<String> params = method.getRawParameterTypes().stream().map(JavaClass::getName).toList();
        String json = "com.fasterxml.jackson.databind.JsonNode";
        return CRUD_FLOW.contains(method.getName())
                || ("create".equals(method.getName()) && params.equals(List.of(json)))
                || ("update".equals(method.getName()) && params.equals(List.of("long", json)));
    }

    public ArchRule view4EveryEndpointDeclaresWhoMayCall() {
        return methods().that().areDeclaredInClassesThat(inDomainOrFrame()).and().areDeclaredInClassesThat().areAnnotatedWith(RestController.class)
                .and().areMetaAnnotatedWith(RequestMapping.class)
                .should(new ArchCondition<JavaMethod>("허용 대상이 선언돼 있다") {
                    @Override
                    public void check(JavaMethod method, ConditionEvents events) {
                        if (!declared(method)) {
                            events.add(SimpleConditionEvent.violated(method, method.getFullName() + " 에 @Public · @SignedIn · @AllowedRoles · @ActionRoles 가 없습니다"));
                        }
                    }
                })
                .as("VIEW-4 모든 끝점은 누가 부를 수 있는지 선언한다(없으면 아무도 못 지나는 끝점이 생긴다)");
    }

    private static boolean declared(JavaMethod method) {
        if (method.isAnnotatedWith(Public.class) || method.isAnnotatedWith(SignedIn.class) || method.isAnnotatedWith(AllowedRoles.class)) {
            return true;
        }
        return hierarchy(method.getOwner()).anyMatch(c -> c.isAnnotatedWith(Public.class) || c.isAnnotatedWith(SignedIn.class)
                || c.isAnnotatedWith(AllowedRoles.class) || actionTables(c).anyMatch(t -> t.contains(method.getName())));
    }

    private static Stream<List<String>> actionTables(JavaClass c) {
        Stream<com.tngtech.archunit.core.domain.JavaAnnotation<?>> direct = c.getAnnotations().stream()
                .filter(a -> a.getRawType().isEquivalentTo(ActionRoles.class)).map(a -> a);
        Stream<com.tngtech.archunit.core.domain.JavaAnnotation<?>> repeated = c.getAnnotations().stream()
                .filter(a -> a.getRawType().isEquivalentTo(ActionRoles.List.class))
                .flatMap(a -> Arrays.stream((Object[]) a.get("value").orElseThrow()))
                .map(o -> (com.tngtech.archunit.core.domain.JavaAnnotation<?>) o);
        return Stream.concat(direct, repeated).map(a -> List.of((String[]) a.get("actions").orElseThrow()));
    }

    private static Stream<JavaClass> hierarchy(JavaClass c) {
        return Stream.concat(Stream.of(c), c.getAllRawSuperclasses().stream());
    }

    private DescribedPredicate<JavaClass> inDomainOrFrame() {
        return DescribedPredicate.describe("틀 또는 도메인", c -> inDomain().test(c)
                || (!isTestClass(c) && (c.getPackageName().startsWith(pkg("core")) || c.getPackageName().startsWith(pkg("users")))));
    }

    private static boolean isTestClass(JavaClass c) {
        return c.getSource().map(s -> s.getUri().toString().contains("/test-classes/")).orElse(false);
    }

    public ArchRule res1DomainsDoNotBuildRawResponses() {
        return noClasses().that(inDomain()).should().dependOnClassesThat()
                .belongToAnyOf(ResponseEntity.class, HttpServletResponse.class, ErrorBody.class, ErrorWriter.class)
                .as("RES-1 도메인은 응답을 직접 만들지 않는다. 반환값을 틀이 봉투로 감싼다");
    }

    public ArchRule code2NoBulkWritesThroughAnnotations() {
        return noMethods(Modifying.class)
                .as("CODE-2 대량 쓰기 쿼리(@Modifying)는 소프트 삭제와 감사를 건너뛰므로 쓰지 않는다");
    }

    private ArchRule noMethods(Class<? extends java.lang.annotation.Annotation> annotation) {
        return com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noMethods().that().areDeclaredInClassesThat().resideInAPackage(root + "..")
                .should().beAnnotatedWith(annotation);
    }

    public ArchRule code2NoCriteriaBulkWrites() {
        return noClasses().that().resideInAPackage(root + "..").and().resideOutsideOfPackage(pkg("rules.."))
                .and().doNotHaveSimpleName("FrameRepositoryImpl")
                .should().dependOnClassesThat().belongToAnyOf(CriteriaDelete.class, CriteriaUpdate.class)
                .as("CODE-2 Criteria 대량 삭제 · 수정은 쓰지 않는다(hardDelete 한 곳만)");
    }

    private static final Pattern BULK_JPQL = Pattern.compile("\"\\s*(?i:delete\\s+from\\b|update\\s+\\w+\\s+\\w*\\s*set\\b)");
    private static final Pattern COMMENT = Pattern.compile("//|/\\*");

    public static List<String> lay3FrameFilesStaySmall(Path sources) {
        return javaFiles(sources).filter(p -> lines(p).size() > FRAME_FILE_MAX_LINES)
                .map(p -> "LAY-3 " + p + ": " + lines(p).size() + "줄, " + FRAME_FILE_MAX_LINES + "줄을 넘으면 나눈다").toList();
    }

    public static List<String> lay4LowercaseNames(Path project) {
        try (Stream<Path> files = Files.walk(project)) {
            return files.filter(Files::isRegularFile)
                    .filter(p -> Arrays.stream(project.relativize(p).toString().split("[\\\\/]")).noneMatch(SKIP_DIRS::contains))
                    .filter(p -> p.getFileName().toString().matches(".*\\.(md|yml|yaml|properties|toml)$"))
                    .filter(p -> !p.getFileName().toString().equals(p.getFileName().toString().toLowerCase()))
                    .filter(p -> !UPPERCASE_ALLOWED.contains(p.getFileName().toString()))
                    .map(p -> "LAY-4 " + p + ": 파일 이름은 소문자로 쓴다").toList();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    public static List<String> code1NoComments(Path... sources) {
        List<String> found = new ArrayList<>();
        for (Path source : sources) {
            javaFiles(source).forEach(p -> {
                List<String> body = lines(p);
                for (int i = 0; i < body.size(); i++) {
                    if (COMMENT.matcher(withoutLiterals(body.get(i))).find()) {
                        found.add("CODE-1 " + p + ":" + (i + 1) + ": 주석을 쓰지 않는다");
                        break;
                    }
                }
            });
        }
        return found;
    }

    public static List<String> code2NoBulkJpqlStrings(Path... sources) {
        List<String> found = new ArrayList<>();
        for (Path source : sources) {
            javaFiles(source).filter(p -> !p.getFileName().toString().equals(BULK_DELETE_HOME)).forEach(p -> {
                List<String> body = lines(p);
                for (int i = 0; i < body.size(); i++) {
                    if (BULK_JPQL.matcher(body.get(i)).find()) {
                        found.add("CODE-2 " + p + ":" + (i + 1) + ": 대량 삭제 · 수정 쿼리 문자열은 쓰지 않는다");
                    }
                }
            });
        }
        return found;
    }

    static String withoutLiterals(String line) {
        StringBuilder out = new StringBuilder();
        char quote = 0;
        for (int i = 0; i < line.length(); i++) {
            char ch = line.charAt(i);
            if (quote != 0) {
                if (ch == '\\') {
                    i++;
                } else if (ch == quote) {
                    quote = 0;
                }
                continue;
            }
            if (ch == '"' || ch == '\'') {
                quote = ch;
                continue;
            }
            out.append(ch);
        }
        return out.toString();
    }

    private static Stream<Path> javaFiles(Path source) {
        if (!Files.isDirectory(source)) {
            return Stream.empty();
        }
        try (Stream<Path> files = Files.walk(source)) {
            return files.filter(p -> p.toString().endsWith(".java")).toList().stream();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private static List<String> lines(Path path) {
        try {
            return Files.readAllLines(path);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
