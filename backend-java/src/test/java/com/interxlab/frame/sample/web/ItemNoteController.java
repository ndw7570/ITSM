package com.interxlab.frame.sample.web;

import java.util.Map;

import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.interxlab.frame.core.entity.FrameRepository;
import com.interxlab.frame.core.security.ActionRoles;
import com.interxlab.frame.core.security.AllowedRoles;
import com.interxlab.frame.core.web.CrudController;
import com.interxlab.frame.core.web.FilterField;
import com.interxlab.frame.sample.dto.SampleViews.NoteView;
import com.interxlab.frame.sample.dto.SampleViews.NoteWrite;
import com.interxlab.frame.sample.entity.ItemNote;
import com.interxlab.frame.sample.repository.ItemNoteRepository;
import com.interxlab.frame.sample.repository.ItemRepository;
import com.interxlab.frame.users.security.CurrentUser;

@RestController
@RequestMapping("/api/sample/notes")
@ActionRoles(actions = {"list", "retrieve"}, roles = AllowedRoles.ANY_ROLE)
@AllowedRoles(SampleRoles.EDITOR)
public class ItemNoteController extends CrudController<ItemNote, NoteWrite> {

    private final ItemNoteRepository notes;
    private final ItemRepository items;

    public ItemNoteController(ItemNoteRepository notes, ItemRepository items) {
        this.notes = notes;
        this.items = items;
    }

    @Override
    protected Class<ItemNote> entityType() {
        return ItemNote.class;
    }

    @Override
    protected FrameRepository<ItemNote, Long> repository() {
        return notes;
    }

    @Override
    protected Object listView(ItemNote row) {
        return NoteView.of(row);
    }

    @Override
    protected Class<NoteWrite> writeType() {
        return NoteWrite.class;
    }

    @Override
    protected NoteWrite writeView(ItemNote row) {
        return NoteWrite.of(row);
    }

    @Override
    protected ItemNote create(NoteWrite body, CurrentUser actor) {
        return new ItemNote(reference(items, body.item(), "item"), body.body(), actor.id());
    }

    @Override
    protected void update(ItemNote row, NoteWrite body, CurrentUser actor) {
        row.change(reference(items, body.item(), "item"), body.body());
    }

    @Override
    protected Map<String, FilterField> filterFields() {
        return Map.of("item", FilterField.equalsTo("item.id"));
    }
}
