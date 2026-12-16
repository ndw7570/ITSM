package com.interxlab.frame.rules;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import com.tngtech.archunit.core.domain.JavaClasses;
import com.tngtech.archunit.core.importer.ClassFileImporter;
import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.lang.ArchRule;

class FrameRulesTest {

    private static final FrameRules RULES = FrameRules.REPO;
    private static final Path MAIN = Path.of("src/main/java");
    private static final Path SAMPLE = Path.of("src/test/java/com/interxlab/frame/sample");

    private static JavaClasses mainClasses;
    private static JavaClasses allClasses;

    @BeforeAll
    static void importClasses() {
        mainClasses = new ClassFileImporter().withImportOption(ImportOption.Predefined.DO_NOT_INCLUDE_TESTS).importPackages(RULES.root());
        allClasses = new ClassFileImporter().importPackages(RULES.root());
    }

    @Test
    void dep1FrameDoesNotKnowDomainsOrConfig() {
        RULES.dep1FrameDoesNotKnowDomainsOrConfig().check(mainClasses);
    }

    @Test
    void dep2CoreReachesUsersOnlyThroughDoors() {
        RULES.dep2CoreReachesUsersOnlyThroughDoors().check(mainClasses);
    }

    @Test
    void dep3DomainsUseOnlyTheFrame() {
        RULES.dep3DomainsUseOnlyTheFrame().check(allClasses);
    }

    @Test
    void dep4NoDomainInProductionCode() {
        RULES.dep4NoDomainInProductionCode().check(mainClasses);
    }

    @Test
    void lay1DomainCodeLivesInKnownFolders() {
        RULES.lay1DomainCodeLivesInKnownFolders().check(allClasses);
    }

    @Test
    void lay2KindsLiveInTheirFolder() {
        RULES.lay2KindsLiveInTheirFolder().forEach(rule -> rule.check(allClasses));
    }

    @Test
    void lay3FrameFilesStaySmall() {
        assertThat(FrameRules.lay3FrameFilesStaySmall(MAIN.resolve("com/interxlab/frame/core"))).isEmpty();
        assertThat(FrameRules.lay3FrameFilesStaySmall(MAIN.resolve("com/interxlab/frame/users"))).isEmpty();
    }

    @Test
    void lay4LowercaseNames() {
        assertThat(FrameRules.lay4LowercaseNames(Path.of("."))).isEmpty();
    }

    @Test
    void lay5ConfigurationOnlyInConfig() {
        RULES.lay5ConfigurationOnlyInConfig().check(allClasses);
    }

    @Test
    void view1CrudControllersDeclareTheRestTable() {
        RULES.view1CrudControllersDeclareTheRestTable().check(allClasses);
    }

    @Test
    void view3CrudFlowIsNotOverridden() {
        RULES.view3CrudFlowIsNotOverridden().check(allClasses);
    }

    @Test
    void view4EveryEndpointDeclaresWhoMayCall() {
        RULES.view4EveryEndpointDeclaresWhoMayCall().check(allClasses);
    }

    @Test
    void res1DomainsDoNotBuildRawResponses() {
        RULES.res1DomainsDoNotBuildRawResponses().check(allClasses);
    }

    @Test
    void code1NoComments() {
        assertThat(FrameRules.code1NoComments(MAIN, SAMPLE)).isEmpty();
    }

    @Test
    void code2NoBulkWrites() {
        RULES.code2NoBulkWritesThroughAnnotations().check(allClasses);
        RULES.code2NoCriteriaBulkWrites().check(allClasses);
        assertThat(FrameRules.code2NoBulkJpqlStrings(MAIN, SAMPLE)).isEmpty();
    }

    @Test
    void theRulesNameTheRealDomains() {
        RULES.domains().forEach(domain -> assertThat(SAMPLE.getParent().resolve(domain)).isDirectory());
    }

    @Nested
    class TheRulesCatchViolations {

        private final FrameRules bad = new FrameRules("badfixture.frame", List.of("shop", "blog"));
        private final JavaClasses fixtures = new ClassFileImporter().importPackages("badfixture.frame");

        private boolean violated(ArchRule rule) {
            return rule.evaluate(fixtures).hasViolation();
        }

        @Test
        void eachRuleFindsItsPlantedViolation() {
            assertThat(violated(bad.dep1FrameDoesNotKnowDomainsOrConfig())).as("DEP-1").isTrue();
            assertThat(violated(bad.dep2CoreReachesUsersOnlyThroughDoors())).as("DEP-2").isTrue();
            assertThat(violated(bad.dep3DomainsUseOnlyTheFrame())).as("DEP-3").isTrue();
            assertThat(violated(bad.dep4NoDomainInProductionCode())).as("DEP-4").isTrue();
            assertThat(violated(bad.lay1DomainCodeLivesInKnownFolders())).as("LAY-1").isTrue();
            assertThat(violated(bad.lay5ConfigurationOnlyInConfig())).as("LAY-5").isTrue();
            assertThat(violated(bad.view1CrudControllersDeclareTheRestTable())).as("VIEW-1").isTrue();
            assertThat(violated(bad.view3CrudFlowIsNotOverridden())).as("VIEW-3").isTrue();
            assertThat(violated(bad.view4EveryEndpointDeclaresWhoMayCall())).as("VIEW-4").isTrue();
            assertThat(violated(bad.res1DomainsDoNotBuildRawResponses())).as("RES-1").isTrue();
            assertThat(violated(bad.code2NoBulkWritesThroughAnnotations())).as("CODE-2").isTrue();
        }

        @Test
        void theFileChecksFindTheirViolations(@TempDir Path dir) throws Exception {
            Path java = Files.createDirectories(dir.resolve("src"));
            Files.writeString(java.resolve("Commented.java"), "class Commented {\n    int a; // note\n}\n");
            Files.writeString(java.resolve("Quoted.java"), "class Quoted {\n    String url = \"http://x\";\n}\n");
            Files.writeString(java.resolve("Bulk.java"), "class Bulk {\n    String q = \"delete from Item i\";\n}\n");
            Files.writeString(java.resolve("Long.java"), "class Long {\n" + "    int a;\n".repeat(FrameRules.FRAME_FILE_MAX_LINES) + "}\n");
            Files.writeString(dir.resolve("Notes.md"), "x");

            assertThat(FrameRules.code1NoComments(java)).singleElement().asString().contains("Commented.java:2");
            assertThat(FrameRules.code2NoBulkJpqlStrings(java)).singleElement().asString().contains("Bulk.java");
            assertThat(FrameRules.lay3FrameFilesStaySmall(java)).singleElement().asString().contains("Long.java");
            assertThat(FrameRules.lay4LowercaseNames(dir)).singleElement().asString().contains("Notes.md");
        }
    }
}
