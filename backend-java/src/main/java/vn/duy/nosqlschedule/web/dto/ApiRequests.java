package vn.duy.nosqlschedule.web.dto;

import vn.duy.nosqlschedule.domain.mongo.Event;

import java.time.Instant;
import java.util.List;

public final class ApiRequests {

    private ApiRequests() {
    }

    public record Register(String username, String email, String password, String fullName) {
    }

    public record Login(String username, String password) {
    }

    public record OtpRequest(String email) {
    }

    public record OtpVerify(String email, String code) {
    }

    public record EventBody(
            String title,
            String description,
            String location,
            Instant startAt,
            Instant endAt,
            Boolean allDay,
            String categoryId,
            List<String> tags,
            String priority,
            Event.Recurrence recurrence,
            List<Event.Reminder> reminders,
            List<Event.ChecklistItem> checklist,
            List<String> attachments
    ) {
    }

    public record NoteBody(
            String eventId,
            String title,
            String content,
            String mood,
            List<String> tags,
            Boolean pinned,
            List<String> images
    ) {
    }

    public record InterestBody(String tag) {
    }
}
