package com.interxlab.frame.sample.dto;

import java.time.Instant;
import java.util.List;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PositiveOrZero;
import jakarta.validation.constraints.Size;

import com.interxlab.frame.sample.entity.Category;
import com.interxlab.frame.sample.entity.Item;
import com.interxlab.frame.sample.entity.ItemNote;

public final class SampleViews {

    private SampleViews() {
    }

    public record CategoryView(long id, String code, String name, int sortOrder) {

        public static CategoryView of(Category row) {
            return new CategoryView(row.getId(), row.getCode(), row.getName(), row.getSortOrder());
        }
    }

    public record CategoryWrite(@NotBlank @Size(max = 50) String code, @NotBlank @Size(max = 100) String name,
                                @PositiveOrZero Integer sortOrder) {

        public static CategoryWrite of(Category row) {
            return new CategoryWrite(row.getCode(), row.getName(), row.getSortOrder());
        }
    }

    public record ItemListView(long id, String title, String status, String statusLabel, long category, String categoryName) {

        public static ItemListView of(Item row) {
            return new ItemListView(row.getId(), row.getTitle(), row.getStatus().code(), row.getStatus().label(),
                    row.getCategory().getId(), row.getCategory().getName());
        }
    }

    public record ItemDetailView(long id, String title, String status, String statusLabel, long category, String categoryName,
                                 String body, Long owner, Long createdBy, Long approvedBy, Instant approvedAt,
                                 Instant createdAt, Instant updatedAt, List<NoteView> notes) {

        public static ItemDetailView of(Item row) {
            return new ItemDetailView(row.getId(), row.getTitle(), row.getStatus().code(), row.getStatus().label(),
                    row.getCategory().getId(), row.getCategory().getName(), row.getBody(), row.getOwnerId(),
                    row.getCreatedBy(), row.getApprovedBy(), row.getApprovedAt(), row.getCreatedAt(), row.getUpdatedAt(),
                    row.getNotes().stream().map(NoteView::of).toList());
        }
    }

    public record ItemWrite(@NotBlank @Size(max = 100) String title, @Size(max = 2000) String body, @NotNull Long category) {

        public static ItemWrite of(Item row) {
            return new ItemWrite(row.getTitle(), row.getBody(), row.getCategory().getId());
        }
    }

    public record NoteView(long id, long item, String body, Long createdBy) {

        public static NoteView of(ItemNote row) {
            return new NoteView(row.getId(), row.getItem().getId(), row.getBody(), row.getCreatedBy());
        }
    }

    public record NoteWrite(@NotNull Long item, @NotBlank @Size(max = 500) String body) {

        public static NoteWrite of(ItemNote row) {
            return new NoteWrite(row.getItem().getId(), row.getBody());
        }
    }

    public record RejectBody(@NotBlank @Size(max = 200) String reason) {
    }
}
