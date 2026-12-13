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
@Document("notes")
public class Note {

    @Id
    @JsonProperty("_id")
    private ObjectId id;

    private String userId;
    private String eventId;
    private String title = "";
    private String content = "";
    private String mood = "";
    private List<String> tags = new ArrayList<>();
    private Boolean pinned = false;
    private List<String> images = new ArrayList<>();

    @CreatedDate
    private Instant createdAt;

    @LastModifiedDate
    private Instant updatedAt;
}
