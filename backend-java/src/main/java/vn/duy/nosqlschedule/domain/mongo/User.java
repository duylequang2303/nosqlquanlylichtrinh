package vn.duy.nosqlschedule.domain.mongo;

import com.fasterxml.jackson.annotation.JsonInclude;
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
@Document("users")
public class User {

    @Id
    @JsonProperty("_id")
    private ObjectId id;

    private String username;
    private String email;
    @JsonInclude(JsonInclude.Include.NON_NULL)
    private String passwordHash;
    private String fullName = "";
    private String avatarUrl = "";
    private String timezone = "Asia/Ho_Chi_Minh";
    private Settings settings = new Settings();
    private List<String> tags = new ArrayList<>();
    private String role = "USER";

    @CreatedDate
    private Instant createdAt;

    @LastModifiedDate
    private Instant updatedAt;

    @Data
    public static class Settings {
        private String theme = "light";
        private List<String> reminderChannels = new ArrayList<>(List.of("push"));
        private Boolean dailyDigest = true;
    }
}
