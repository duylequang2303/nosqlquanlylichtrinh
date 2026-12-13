package vn.duy.nosqlschedule.repository;

import org.bson.types.ObjectId;
import org.springframework.data.mongodb.repository.MongoRepository;
import vn.duy.nosqlschedule.domain.mongo.Event;

import java.util.List;
import java.util.Optional;

public interface EventRepository extends MongoRepository<Event, ObjectId> {
    Optional<Event> findByIdAndUserId(ObjectId id, String userId);
    List<Event> findByUserIdAndStatusNot(String userId, String status);
}
