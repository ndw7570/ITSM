package com.interxlab.frame.sample.service;

import java.time.Instant;
import java.util.Map;
import java.util.Set;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.interxlab.frame.core.audit.Audit;
import com.interxlab.frame.core.error.CoreCodes;
import com.interxlab.frame.core.error.FrameException;
import com.interxlab.frame.sample.entity.Item;
import com.interxlab.frame.sample.entity.Item.Status;
import com.interxlab.frame.users.security.CurrentUser;

@Service
public class ItemFlow {

    private record Step(Set<Status> from, Status to, String label) {
    }

    private static final Map<String, Step> STEPS = Map.of(
            "submit", new Step(Set.of(Status.DRAFT, Status.REJECTED), Status.SUBMITTED, "제출"),
            "approve", new Step(Set.of(Status.SUBMITTED), Status.APPROVED, "승인"),
            "reject", new Step(Set.of(Status.SUBMITTED), Status.REJECTED, "반려"));

    private final Audit audit;

    public ItemFlow(Audit audit) {
        this.audit = audit;
    }

    @Transactional
    public Item submit(Item locked, CurrentUser actor) {
        move(locked, "submit");
        audit.record(actor, "샘플 제출", locked.getTitle(), locked);
        return locked;
    }

    @Transactional
    public Item approve(Item locked, CurrentUser actor) {
        move(locked, "approve");
        locked.approve(actor.id(), Instant.now());
        audit.record(actor, "샘플 승인", locked.getTitle(), locked);
        return locked;
    }

    @Transactional
    public Item reject(Item locked, CurrentUser actor, String reason) {
        move(locked, "reject");
        audit.record(actor, "샘플 반려", reason, locked);
        return locked;
    }

    private static void move(Item item, String name) {
        Step step = STEPS.get(name);
        if (!step.from().contains(item.getStatus())) {
            throw new FrameException(CoreCodes.VALIDATION_FAILED,
                    item.getStatus().label() + " 상태에서는 " + step.label() + "할 수 없습니다.");
        }
        item.setStatus(step.to());
    }
}
