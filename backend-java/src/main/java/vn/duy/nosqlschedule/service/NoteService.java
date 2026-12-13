package vn.duy.nosqlschedule.service;

import lombok.RequiredArgsConstructor;
import org.bson.types.ObjectId;
import org.springframework.data.domain.Sort;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.data.mongodb.core.query.TextCriteria;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import vn.duy.nosqlschedule.domain.mongo.Note;
import vn.duy.nosqlschedule.repository.NoteRepository;
import vn.duy.nosqlschedule.web.ApiException;
import vn.duy.nosqlschedule.web.dto.ApiRequests;

import java.util.List;

@Service
@RequiredArgsConstructor
public class NoteService {

    private final NoteRepository noteRepository;
    private final MongoTemplate mongoTemplate;
    private final CassandraService cassandraService;

    public List<Note> list(String userId, String q, String tag, String eventId) {
        Query query = new Query(Criteria.where("userId").is(userId));
        if (tag != null && !tag.isBlank()) query.addCriteria(Criteria.where("tags").is(tag));
        if (eventId != null && !eventId.isBlank()) query.addCriteria(Criteria.where("eventId").is(eventId));
        if (q != null && !q.isBlank()) query.addCriteria(TextCriteria.forDefaultLanguage().matching(q));
        query.with(Sort.by(Sort.Order.desc("pinned"), Sort.Order.desc("createdAt"))).limit(200);
        return mongoTemplate.find(query, Note.class);
    }

    public Note create(String userId, ApiRequests.NoteBody body) {
        Note note = new Note();
        note.setUserId(userId);
        note.setTitle(body.title() == null ? "" : body.title());
        note.setContent(body.content() == null ? "" : body.content());
        note.setMood(body.mood() == null ? "" : body.mood());
        note.setEventId(body.eventId());
        note.setTags(body.tags() == null ? List.of() : body.tags());
        note.setPinned(Boolean.TRUE.equals(body.pinned()));
        note.setImages(body.images() == null ? List.of() : body.images());
        note = noteRepository.save(note);
        cassandraService.logActivity(userId, "create_note", note.getId().toHexString(), null);
        return note;
    }

    public Note update(String userId, String id, ApiRequests.NoteBody body) {
        Note note = get(userId, id);
        if (body.title() != null) note.setTitle(body.title());
        if (body.content() != null) note.setContent(body.content());
        if (body.mood() != null) note.setMood(body.mood());
        if (body.eventId() != null) note.setEventId(body.eventId());
        if (body.tags() != null) note.setTags(body.tags());
        if (body.pinned() != null) note.setPinned(body.pinned());
        if (body.images() != null) note.setImages(body.images());
        return noteRepository.save(note);
    }

    public void delete(String userId, String id) {
        Note note = get(userId, id);
        noteRepository.delete(note);
    }

    private Note get(String userId, String id) {
        if (id == null || !ObjectId.isValid(id)) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Mã ghi chú không hợp lệ");
        }
        return noteRepository.findByIdAndUserId(new ObjectId(id), userId)
                .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Không tìm thấy ghi chú"));
    }
}
