package vn.duy.nosqlschedule.domain.mongo;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;
import org.bson.types.ObjectId;
import org.springframework.data.annotation.CreatedDate;
import org.springframework.data.annotation.Id;
import org.springframework.data.annotation.LastModifiedDate;
import org.springframework.data.mongodb.core.mapping.Document;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

@Data
@Document("events")
public class Event {

    @Id
    @JsonProperty("_id")
    private ObjectId id;

    private String userId;
    private String title;
    private String description = "";
    private String location = "";
    private Instant startAt;
    private Instant endAt;
    private Boolean allDay = false;
    private String categoryId;
    private List<String> tags = new ArrayList<>();
    private String priority = "medium";
    private String status = "pending";
    private Recurrence recurrence = new Recurrence();
    private List<Reminder> reminders = new ArrayList<>();
    private List<ChecklistItem> checklist = new ArrayList<>();
    private List<String> attachments = new ArrayList<>();

    @CreatedDate
    private Instant createdAt;

    @LastModifiedDate
    private Instant updatedAt;

    @Data
    public static class Recurrence {
        private String rule = "none";
        private Instant until;
    }

    @Data
    public static class Reminder {
        private Integer minutesBefore;
        private String channel = "push";
        private Boolean sent = false;
        private Instant sentAt;
    }

    @Data
    public static class ChecklistItem {
        private String text;
        private Boolean done = false;
    }
}
