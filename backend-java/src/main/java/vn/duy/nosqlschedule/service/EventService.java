package vn.duy.nosqlschedule.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.bson.types.ObjectId;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.data.mongodb.core.query.TextCriteria;
import org.springframework.data.mongodb.core.query.Update;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import vn.duy.nosqlschedule.domain.mongo.Event;
import vn.duy.nosqlschedule.repository.EventRepository;
import vn.duy.nosqlschedule.web.ApiException;
import vn.duy.nosqlschedule.web.dto.ApiRequests;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Slf4j
@Service
@RequiredArgsConstructor
public class EventService {

    private final EventRepository eventRepository;
    private final MongoTemplate mongoTemplate;
    private final RedisService redisService;
    private final GraphService graphService;
    private final CassandraService cassandraService;
    private final ReminderService reminderService;
    private final NotificationWebSocketHandler notifier;
    private final ObjectMapper objectMapper;

    public Map<String, Object> list(String userId, String from, String to, String status,
                                    String tag, String q, String sort) {
        Query query = new Query(Criteria.where("userId").is(userId));
        if (!isBlank(from) || !isBlank(to)) {
            Criteria time = Criteria.where("startAt");
            if (!isBlank(from)) time = time.gte(Instant.parse(from));
            if (!isBlank(to)) time = time.lte(Instant.parse(to));
            query.addCriteria(time);
        }
        if (!isBlank(status)) query.addCriteria(Criteria.where("status").is(status));
        if (!isBlank(tag)) query.addCriteria(Criteria.where("tags").is(tag));
        if (!isBlank(q)) query.addCriteria(TextCriteria.forDefaultLanguage().matching(q));

        boolean useCache = isBlank(from) && isBlank(to) && isBlank(q) && isBlank(status) && isBlank(tag);
        if (useCache) {
            String cached = redisService.getCachedEvents(userId);
            if (cached != null) {
                try {
                    List<Event> items = objectMapper.readValue(cached, new TypeReference<>() {
                    });
                    return Map.of("source", "redis-cache", "items", items);
                } catch (Exception ignored) {
                }
            }
        }

        String sortField = isBlank(sort) ? "startAt" : sort;
        java.util.Set<String> allowedSorts = java.util.Set.of("startAt", "endAt", "createdAt", "priority", "title");
        if (!allowedSorts.contains(sortField)) sortField = "startAt";
        query.with(org.springframework.data.domain.Sort.by(sortField)).limit(200);
        List<Event> items = mongoTemplate.find(query, Event.class);
        if (useCache) redisService.cacheEvents(userId, items, 120);

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("source", "mongodb");
        out.put("items", items);
        return out;
    }

    public Map<String, Object> stats(String userId) {
        var byStatus = mongoTemplate.aggregate(
                org.springframework.data.mongodb.core.aggregation.Aggregation.newAggregation(
                        org.springframework.data.mongodb.core.aggregation.Aggregation.match(Criteria.where("userId").is(userId)),
                        org.springframework.data.mongodb.core.aggregation.Aggregation.group("status").count().as("count")
                ), "events", Map.class).getMappedResults();
        var byPriority = mongoTemplate.aggregate(
                org.springframework.data.mongodb.core.aggregation.Aggregation.newAggregation(
                        org.springframework.data.mongodb.core.aggregation.Aggregation.match(Criteria.where("userId").is(userId)),
                        org.springframework.data.mongodb.core.aggregation.Aggregation.group("priority").count().as("count")
                ), "events", Map.class).getMappedResults();
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("byStatus", byStatus);
        out.put("byPriority", byPriority);
        return out;
    }

    public Event get(String userId, String id) {
        return eventRepository.findByIdAndUserId(objectId(id, "Mã sự kiện không hợp lệ"), userId)
                .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Không tìm thấy sự kiện"));
    }

    public Event create(String userId, ApiRequests.EventBody body) {
        if (body == null || isBlank(body.title()) || body.startAt() == null) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Thiếu tiêu đề hoặc thời gian bắt đầu");
        }
        Instant endAt = body.endAt() == null ? body.startAt() : body.endAt();
        if (endAt.isBefore(body.startAt())) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Thời gian kết thúc phải sau thời gian bắt đầu");
        }
        Event event = new Event();
        event.setUserId(userId);
        event.setTitle(body.title());
        event.setDescription(body.description() == null ? "" : body.description());
        event.setLocation(body.location() == null ? "" : body.location());
        event.setStartAt(body.startAt());
        event.setEndAt(endAt);
        event.setAllDay(Boolean.TRUE.equals(body.allDay()));
        event.setCategoryId(body.categoryId());
        event.setTags(body.tags() == null ? List.of() : body.tags());
        event.setPriority(body.priority() == null ? "medium" : body.priority());
        event.setStatus("pending");
        if (body.recurrence() != null) event.setRecurrence(body.recurrence());
        if (body.reminders() != null) event.setReminders(body.reminders());
        if (body.checklist() != null) event.setChecklist(body.checklist());
        if (body.attachments() != null) event.setAttachments(body.attachments());

        event = eventRepository.save(event);
        redisService.invalidateEvents(userId);
        reminderService.scheduleEventReminders(event);
        syncGraph(event, false);
        cassandraService.logActivity(userId, "create_event", hex(event.getId()), null);

        Map<String, Object> message = new LinkedHashMap<>();
        message.put("type", "event_created");
        message.put("userId", userId);
        message.put("eventId", hex(event.getId()));
        message.put("title", event.getTitle());
        message.put("at", Instant.now().toString());
        notifier.broadcast(message);
        return event;
    }

    public Event update(String userId, String id, ApiRequests.EventBody body) {
        ObjectId oid = objectId(id, "Mã sự kiện không hợp lệ");
        Event event = eventRepository.findByIdAndUserId(oid, userId)
                .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Không tìm thấy sự kiện"));

        reminderService.cancelEventReminders(event);

        if (body.title() != null) event.setTitle(body.title());
        if (body.description() != null) event.setDescription(body.description());
        if (body.location() != null) event.setLocation(body.location());
        if (body.startAt() != null) event.setStartAt(body.startAt());
        if (body.endAt() != null) event.setEndAt(body.endAt());
        if (body.allDay() != null) event.setAllDay(body.allDay());
        if (body.categoryId() != null) event.setCategoryId(body.categoryId());
        if (body.tags() != null) event.setTags(body.tags());
        if (body.priority() != null) event.setPriority(body.priority());
        if (body.recurrence() != null) event.setRecurrence(body.recurrence());
        if (body.reminders() != null) event.setReminders(body.reminders());
        if (body.checklist() != null) event.setChecklist(body.checklist());
        if (body.attachments() != null) event.setAttachments(body.attachments());

        if (isBlank(event.getTitle())) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Thiếu tiêu đề sự kiện");
        }
        if (event.getStartAt() != null && event.getEndAt() != null
                && event.getEndAt().isBefore(event.getStartAt())) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Thời gian kết thúc phải sau thời gian bắt đầu");
        }

        event = eventRepository.save(event);
        redisService.invalidateEvents(userId);
        reminderService.scheduleEventReminders(event);
        syncGraph(event, true);
        cassandraService.logActivity(userId, "update_event", hex(event.getId()), null);

        Map<String, Object> message = new LinkedHashMap<>();
        message.put("type", "event_updated");
        message.put("userId", userId);
        message.put("eventId", hex(event.getId()));
        message.put("status", event.getStatus());
        message.put("title", event.getTitle());
        message.put("at", Instant.now().toString());
        notifier.broadcast(message);
        return event;
    }

    public Map<String, Object> complete(String userId, String id) {
        ObjectId oid = objectId(id, "Mã sự kiện không hợp lệ");
        Query query = new Query(Criteria.where("_id").is(oid)
                .and("userId").is(userId)
                .and("status").ne("done"));
        Update update = new Update().set("status", "done")
                .set("updatedAt", Instant.now());
        Event event = mongoTemplate.findAndModify(query, update,
                org.springframework.data.mongodb.core.FindAndModifyOptions.options().returnNew(true), Event.class);

        if (event == null) {
            Event existing = eventRepository.findByIdAndUserId(oid, userId)
                    .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Không tìm thấy sự kiện"));
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("event", existing);
            out.put("points", 0);
            out.put("alreadyDone", true);
            return out;
        }

        redisService.invalidateEvents(userId);
        reminderService.cancelEventReminders(event);
        int points = "high".equals(event.getPriority()) ? 15 : "low".equals(event.getPriority()) ? 5 : 10;
        redisService.addPoints(userId, points);
        cassandraService.logActivity(userId, "complete_event", hex(event.getId()), Map.of("points", points));

        Map<String, Object> message = new LinkedHashMap<>();
        message.put("type", "event_status_changed");
        message.put("userId", userId);
        message.put("eventId", hex(event.getId()));
        message.put("status", "done");
        message.put("title", event.getTitle());
        message.put("points", points);
        message.put("at", Instant.now().toString());
        notifier.broadcast(message);

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("event", event);
        out.put("points", points);
        return out;
    }

    public Map<String, Object> delete(String userId, String id) {
        ObjectId oid = objectId(id, "Mã sự kiện không hợp lệ");
        Event event = mongoTemplate.findAndRemove(
                new Query(Criteria.where("_id").is(oid).and("userId").is(userId)), Event.class);
        if (event == null) throw new ApiException(HttpStatus.NOT_FOUND, "Không tìm thấy sự kiện");

        redisService.invalidateEvents(userId);
        reminderService.cancelEventReminders(event);
        try {
            graphService.deleteEvent(hex(oid));
        } catch (Exception e) {
            log.warn("[SYNC] Neo4j delete_event {}: {}", hex(oid), e.getMessage());
        }
        cassandraService.logActivity(userId, "delete_event", hex(oid), null);

        Map<String, Object> message = new LinkedHashMap<>();
        message.put("type", "event_deleted");
        message.put("userId", userId);
        message.put("eventId", hex(oid));
        message.put("at", Instant.now().toString());
        notifier.broadcast(message);
        return Map.of("ok", true);
    }

    private void syncGraph(Event event, boolean replaceTags) {
        try {
            graphService.upsertEvent(hex(event.getId()), event.getUserId(), event.getTitle(), event.getStartAt());
            java.util.List<String> cleanTags = event.getTags() == null ? List.of()
                    : event.getTags().stream().filter(t -> t != null && !t.isBlank()).distinct().toList();
            if (replaceTags) {
                graphService.replaceEventTags(hex(event.getId()), cleanTags);
            } else {
                for (String tag : cleanTags) {
                    graphService.upsertTag(tag);
                    graphService.linkEventTag(hex(event.getId()), tag);
                }
            }
        } catch (Exception e) {
            log.warn("[SYNC] Neo4j event {}: {}", hex(event.getId()), e.getMessage());
        }
    }

    public ObjectId objectId(String id, String message) {
        if (id == null || !ObjectId.isValid(id)) throw new ApiException(HttpStatus.BAD_REQUEST, message);
        return new ObjectId(id);
    }

    private String hex(ObjectId id) {
        return id == null ? null : id.toHexString();
    }

    private boolean isBlank(String value) {
        return value == null || value.isBlank();
    }
}
