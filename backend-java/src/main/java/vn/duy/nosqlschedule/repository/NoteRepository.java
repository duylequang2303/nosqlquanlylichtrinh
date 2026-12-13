package vn.duy.nosqlschedule.repository;

import org.bson.types.ObjectId;
import org.springframework.data.mongodb.repository.MongoRepository;
import vn.duy.nosqlschedule.domain.mongo.Note;

import java.util.List;
import java.util.Optional;

public interface NoteRepository extends MongoRepository<Note, ObjectId> {
    Optional<Note> findByIdAndUserId(ObjectId id, String userId);
    List<Note> findByUserId(String userId);
}
