package com.interxlab.frame.core.entity;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.hibernate.boot.Metadata;
import org.hibernate.boot.MetadataSources;
import org.hibernate.boot.registry.StandardServiceRegistry;
import org.hibernate.boot.registry.StandardServiceRegistryBuilder;
import org.junit.jupiter.api.Test;

import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.entity.Item;
import com.interxlab.frame.sample.entity.ItemNote;

import badfixture.Basket;
import badfixture.Orphan;

class RelationRulesTest {

    private static Metadata metadata(Class<?>... types) {
        StandardServiceRegistry registry = new StandardServiceRegistryBuilder()
                .applySetting("hibernate.dialect", "org.hibernate.dialect.H2Dialect")
                .applySetting("hibernate.boot.allow_jdbc_metadata_access", "false")
                .build();
        MetadataSources sources = new MetadataSources(registry);
        for (Class<?> type : types) {
            sources.addAnnotatedClass(type);
        }
        return sources.buildMetadata();
    }

    @Test
    void aLinkToASoftParentWithoutARuleStopsTheServer() {
        Metadata metadata = metadata(Category.class, Orphan.class);

        assertThatThrownBy(() -> new SoftDeleteRelations(metadata))
                .hasMessageContaining("@ParentRule")
                .hasMessageContaining("Orphan.category");
    }

    @Test
    void aCollectionOfSoftRowsWithoutTheAliveFilterStopsTheServer() {
        Metadata metadata = metadata(Category.class, Basket.class);

        assertThatThrownBy(() -> new SoftDeleteRelations(metadata))
                .hasMessageContaining("@Filter")
                .hasMessageContaining("Basket.categories");
    }

    @Test
    void declaredLinksAreIndexed() {
        SoftDeleteRelations relations = new SoftDeleteRelations(metadata(Category.class, Item.class, ItemNote.class));

        assertThat(relations.childrenOf(Category.class.getName())).singleElement()
                .satisfies(child -> assertThat(child.rule()).isEqualTo(ParentRule.OnParentDelete.PROTECT));
        assertThat(relations.liveParentsOf(Item.class.getName())).singleElement()
                .satisfies(parent -> assertThat(parent.lockSql()).endsWith("and is_deleted = false for update"));
    }
}
