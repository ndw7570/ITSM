package com.interxlab.frame.rules;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.lang.reflect.Constructor;
import java.lang.reflect.Executable;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

class SourceMapTest {

    static final Path PROJECT = Path.of(".");
    static final Path DOCS = Path.of("docs");
    static final Path CODE_DOCS = DOCS.resolve("code");
    static final Path ARCHITECTURE = DOCS.resolve("architecture.md");
    static final Path SYNTAX = DOCS.resolve("java-syntax.md");
    static final Path TOC = Path.of("../../../../TOC.md");
    static final String TOC_PREFIX = "development/source/ITSM/backend-java/";
    static final Path EXPECTED = Path.of("target/sourcemap");
    static final String PACKAGE_ROOT = "com/interxlab/frame/";
    static final List<Path> SOURCE_ROOTS = List.of(Path.of("src/main/java"), Path.of("src/test/java"));
    static final List<String> CHECKED = List.of("src/main/java/com/interxlab/frame/core/web");
    static final String MACHINE = "## 기계 칸";
    static final Pattern LINK = Pattern.compile("\\]\\(([^)\\s]+)\\)");
    static final Pattern FLOW_BLOCK = Pattern.compile("```flow\\R(.*?)```", Pattern.DOTALL);
    static final Pattern HEADING = Pattern.compile("(?m)^#{1,6}\\s+(.+?)\\s*$");
    static final Pattern STEP = Pattern.compile("(?m)^\\s*-\\s+([A-Z][A-Za-z0-9]*)\\.([a-z][A-Za-z0-9]*)\\b");

    record Pair(Path source, Path doc, String className) {
    }

    @Test
    void everyCheckedSourceHasExactlyOneDocAndEveryDocHasASource() {
        List<String> missing = pairs().stream().filter(p -> !Files.isRegularFile(p.doc())).map(p -> p.doc().toString()).toList();
        List<Path> expectedDocs = pairs().stream().map(Pair::doc).toList();
        List<String> orphans = checkedDocDirs().flatMap(SourceMapTest::markdown)
                .filter(doc -> !expectedDocs.contains(doc)).map(Path::toString).toList();

        assertThat(missing).as("짝 .md 가 없는 소스").isEmpty();
        assertThat(orphans).as("소스가 없는 .md(소스를 지웠거나 이름을 바꿨으면 .md 도 옮긴다)").isEmpty();
    }

    @Test
    void theMachinePartMatchesTheSource() throws IOException {
        List<String> stale = new ArrayList<>();
        for (Pair pair : pairs()) {
            String expected = machinePart(pair);
            Path dump = EXPECTED.resolve(pair.doc());
            Files.createDirectories(dump.getParent());
            Files.writeString(dump, expected);
            if (Files.isRegularFile(pair.doc()) && !expected.strip().equals(machinePartOf(read(pair.doc())).strip())) {
                stale.add(pair.doc() + " (기대값: " + dump + ")");
            }
        }
        assertThat(stale).as("소스가 바뀌었는데 짝 .md 의 기계 칸이 그대로다. 사람 칸을 다시 확인하고 기계 칸을 기대값으로 바꾼다").isEmpty();
    }

    @Test
    void everyDocLinksToItsOwnSource() {
        List<String> unlinked = pairs().stream().filter(p -> Files.isRegularFile(p.doc()))
                .filter(p -> links(p.doc()).stream().noneMatch(target -> target.normalize().equals(p.source().normalize())))
                .map(p -> p.doc().toString()).toList();

        assertThat(unlinked).as("자기 소스로 가는 링크가 없는 .md").isEmpty();
    }

    @Test
    void everyRelativeLinkInTheDocsOpensSomething() {
        List<String> broken = allDocs()
                .filter(Files::isRegularFile)
                .flatMap(doc -> links(doc).stream().filter(target -> !Files.exists(target)).map(target -> doc + " → " + target))
                .toList();

        assertThat(broken).as("눌러도 열리지 않는 링크").isEmpty();
    }

    @Test
    void everyAnchorPointsToARealHeading() {
        List<String> missing = new ArrayList<>();
        allDocs().filter(Files::isRegularFile).forEach(doc -> {
            Matcher m = LINK.matcher(read(doc));
            while (m.find()) {
                String target = m.group(1);
                int anchor = target.indexOf('#');
                if (target.startsWith("http") || anchor < 0) {
                    continue;
                }
                Path file = anchor == 0 ? doc : doc.getParent().resolve(target.substring(0, anchor)).normalize();
                if (file.toString().endsWith(".md") && Files.isRegularFile(file)
                        && !headingSlugs(file).contains(target.substring(anchor + 1))) {
                    missing.add(doc + " → " + target);
                }
            }
        });

        assertThat(missing).as("#칸 이름이 그 문서의 제목과 맞지 않는 링크").isEmpty();
    }

    @Test
    void flowStepsNameRealClassesAndMethods() {
        Map<String, String> classes = allClassesBySimpleName();
        List<String> unknown = new ArrayList<>();
        Matcher blocks = FLOW_BLOCK.matcher(read(ARCHITECTURE));
        while (blocks.find()) {
            Matcher step = STEP.matcher(blocks.group(1));
            while (step.find()) {
                String type = step.group(1);
                String method = step.group(2);
                String fqcn = classes.get(type);
                if (fqcn == null || !hasMethod(load(fqcn), method)) {
                    unknown.add(type + "." + method);
                }
            }
        }

        assertThat(unknown).as("흐름에 적혔는데 코드에 없는 클래스 · 메서드").isEmpty();
    }

    @Test
    void everyDocIsListedInTheToc() {
        String toc = read(TOC);
        List<String> unlisted = Stream.concat(Stream.of(ARCHITECTURE, SYNTAX), pairs().stream().map(Pair::doc))
                .map(doc -> TOC_PREFIX + doc.toString().replace('\\', '/'))
                .filter(path -> !toc.contains("](" + path + ")"))
                .toList();

        assertThat(unlisted).as("TOC.md 에 한 줄이 없는 .md").isEmpty();
    }

    static Stream<Path> allDocs() {
        return Stream.concat(Stream.of(ARCHITECTURE, SYNTAX), markdown(CODE_DOCS));
    }

    static List<String> headingSlugs(Path doc) {
        List<String> slugs = new ArrayList<>();
        Matcher m = HEADING.matcher(read(doc).replace("\r\n", "\n"));
        while (m.find()) {
            slugs.add(m.group(1).toLowerCase(Locale.ROOT).replaceAll("[^\\p{L}\\p{N} _-]", "").strip().replace(' ', '-'));
        }
        return slugs;
    }

    static List<Pair> pairs() {
        return CHECKED.stream().map(Path::of).flatMap(dir -> javaFiles(dir).stream()).map(SourceMapTest::pairOf).toList();
    }

    static Pair pairOf(Path source) {
        Path root = SOURCE_ROOTS.stream().filter(source::startsWith).findFirst().orElseThrow();
        String relative = root.relativize(source).toString().replace('\\', '/');
        String className = relative.replace('/', '.').replaceAll("\\.java$", "");
        String underFrame = relative.substring(PACKAGE_ROOT.length());
        String docName = underFrame.replaceAll("\\.java$", ".md");
        int slash = docName.lastIndexOf('/');
        docName = docName.substring(0, slash + 1) + docName.substring(slash + 1).toLowerCase(Locale.ROOT);
        return new Pair(source, CODE_DOCS.resolve(docName), className);
    }

    static Stream<Path> checkedDocDirs() {
        return CHECKED.stream().map(dir -> CODE_DOCS.resolve(dir.substring(dir.indexOf(PACKAGE_ROOT) + PACKAGE_ROOT.length())))
                .filter(Files::isDirectory);
    }

    static String machinePart(Pair pair) {
        Class<?> type = load(pair.className());
        List<String> members = Stream.concat(
                        Arrays.stream(type.getDeclaredConstructors()).filter(SourceMapTest::isOpen).map(c -> signature(type.getSimpleName(), c)),
                        Arrays.stream(type.getDeclaredMethods()).filter(SourceMapTest::isOpen).map(m -> signature(m.getName(), m)))
                .sorted().distinct().map(s -> "- `" + s + "`").toList();
        String body = members.isEmpty() ? "- 없음" : String.join("\n", members);
        return MACHINE + "\n\n공개 메서드:\n\n" + body + "\n\n검토한 판: `" + fingerprint(pair.source()) + "`\n";
    }

    static boolean isOpen(Executable member) {
        return Modifier.isPublic(member.getModifiers()) && !member.isSynthetic()
                && !(member instanceof Method method && method.isBridge());
    }

    static String signature(String name, Executable member) {
        return name + "(" + Arrays.stream(member.getParameterTypes()).map(Class::getSimpleName).collect(Collectors.joining(", ")) + ")";
    }

    static String machinePartOf(String doc) {
        String text = doc.replace("\r\n", "\n");
        int at = text.indexOf(MACHINE);
        return at < 0 ? "" : text.substring(at);
    }

    static String fingerprint(Path source) {
        try {
            byte[] text = read(source).replace("\r\n", "\n").getBytes(StandardCharsets.UTF_8);
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(text)).substring(0, 8);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    static List<Path> links(Path doc) {
        List<Path> found = new ArrayList<>();
        Matcher m = LINK.matcher(read(doc));
        while (m.find()) {
            String target = m.group(1);
            if (target.startsWith("http") || target.startsWith("#")) {
                continue;
            }
            int anchor = target.indexOf('#');
            found.add(doc.getParent().resolve(anchor < 0 ? target : target.substring(0, anchor)).normalize());
        }
        return found;
    }

    static Map<String, String> allClassesBySimpleName() {
        Map<String, String> byName = new TreeMap<>();
        for (Path root : SOURCE_ROOTS) {
            for (Path file : javaFiles(root.resolve(PACKAGE_ROOT))) {
                Pair pair = pairOf(file);
                String simple = file.getFileName().toString().replace(".java", "");
                byName.merge(simple, pair.className(), (a, b) -> a.startsWith("com.interxlab.frame.core") || a.startsWith("com.interxlab.frame.users") ? a : b);
            }
        }
        return byName;
    }

    static boolean hasMethod(Class<?> type, String name) {
        for (Class<?> c = type; c != null; c = c.getSuperclass()) {
            if (Arrays.stream(c.getDeclaredMethods()).anyMatch(m -> m.getName().equals(name))) {
                return true;
            }
            if (Arrays.stream(c.getInterfaces()).anyMatch(i -> hasMethod(i, name))) {
                return true;
            }
        }
        return false;
    }

    static Class<?> load(String name) {
        try {
            return Class.forName(name, false, SourceMapTest.class.getClassLoader());
        } catch (ClassNotFoundException e) {
            throw new IllegalStateException(name + " 를 찾지 못했습니다", e);
        }
    }

    static List<Path> javaFiles(Path dir) {
        if (!Files.isDirectory(dir)) {
            return List.of();
        }
        try (Stream<Path> files = Files.walk(dir)) {
            return files.filter(p -> p.toString().endsWith(".java")).sorted().toList();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    static Stream<Path> markdown(Path dir) {
        if (!Files.isDirectory(dir)) {
            return Stream.empty();
        }
        try (Stream<Path> files = Files.walk(dir)) {
            return files.filter(p -> p.toString().endsWith(".md")).sorted().toList().stream();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    static String read(Path file) {
        try {
            return Files.readString(file);
        } catch (IOException e) {
            throw new UncheckedIOException(file + " 를 읽지 못했습니다", e);
        }
    }
}
