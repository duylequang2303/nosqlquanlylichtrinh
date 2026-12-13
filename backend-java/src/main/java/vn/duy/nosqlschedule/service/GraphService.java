package vn.duy.nosqlschedule.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.neo4j.core.Neo4jClient;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Slf4j
@Service
@RequiredArgsConstructor
public class GraphService {

    private final Neo4jClient neo4j;

    private List<Map<String, Object>> run(String cypher, Map<String, Object> params) {
        return new ArrayList<>(neo4j.query(cypher).bindAll(params).fetch().all());
    }

    public void ensureConstraints() {
        String[] statements = {
                "CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE",
                "CREATE CONSTRAINT event_id_unique IF NOT EXISTS FOR (e:Event) REQUIRE e.id IS UNIQUE",
                "CREATE CONSTRAINT tag_name_unique IF NOT EXISTS FOR (t:Tag) REQUIRE t.name IS UNIQUE",
                "CREATE INDEX user_username IF NOT EXISTS FOR (u:User) ON (u.username)"
        };
        for (String statement : statements) {
            run(statement, Map.of());
        }
    }

    public void upsertUser(String id, String username, String fullName) {
        run("""
                MERGE (u:User {id: $id})
                SET u.username = $username, u.fullName = $fullName
                """, Map.of("id", id, "username", username, "fullName", fullName == null ? "" : fullName));
    }

    public void upsertEvent(String id, String userId, String title, Instant startAt) {
        run("""
                MERGE (e:Event {id: $id})
                SET e.title = $title, e.startAt = $startAt
                """, Map.of(
                "id", id,
                "title", title,
                "startAt", startAt == null ? "" : startAt.toString()
        ));
        run("""
                MATCH (u:User {id: $userId}), (e:Event {id: $eventId})
                MERGE (u)-[:CREATED]->(e)
                """, Map.of("userId", userId, "eventId", id));
    }

    public void upsertTag(String name) {
        if (name == null || name.isBlank()) return;
        run("MERGE (t:Tag {name: $name})", Map.of("name", name));
    }

    public void deleteEvent(String eventId) {
        run("MATCH (e:Event {id: $eventId}) DETACH DELETE e", Map.of("eventId", eventId));
    }

    public void replaceEventTags(String eventId, List<String> tags) {
        run("""
                MATCH (e:Event {id: $eventId})-[r:TAGGED_WITH]->() DELETE r
                WITH e
                UNWIND $tags AS name
                MERGE (t:Tag {name: name})
                MERGE (e)-[:TAGGED_WITH]->(t)
                """, Map.of("eventId", eventId, "tags", tags == null ? List.of() : tags));
    }

    public void linkEventTag(String eventId, String tagName) {
        run("""
                MATCH (e:Event {id: $eventId}), (t:Tag {name: $tagName})
                MERGE (e)-[:TAGGED_WITH]->(t)
                """, Map.of("eventId", eventId, "tagName", tagName));
    }

    public void follow(String followerId, String followeeId) {
        run("""
                MATCH (a:User {id: $followerId}), (b:User {id: $followeeId})
                MERGE (a)-[:FOLLOWS]->(b)
                """, Map.of("followerId", followerId, "followeeId", followeeId));
    }

    public void interestedIn(String userId, String tagName) {
        if (tagName == null || tagName.isBlank()) return;
        run("MERGE (t:Tag {name: $tagName})", Map.of("tagName", tagName));
        run("""
                MATCH (u:User {id: $userId}), (t:Tag {name: $tagName})
                MERGE (u)-[:INTERESTED_IN]->(t)
                """, Map.of("userId", userId, "tagName", tagName));
    }

    public List<Map<String, Object>> suggestEvents(String userId, int limit) {
        return run("""
                MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)
                WHERE NOT (u)-[:CREATED]->(e)
                RETURN e.id AS eventId, e.title AS title, collect(t.name) AS matchedTags, count(t) AS score
                ORDER BY score DESC
                LIMIT $limit
                """, Map.of("userId", userId, "limit", limit));
    }

    public List<Map<String, Object>> similarUsers(String userId, int limit) {
        return run("""
                MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:INTERESTED_IN]-(other:User)
                WHERE other.id <> $userId
                RETURN other.id AS userId, other.username AS username, collect(t.name) AS commonTags, count(t) AS common
                ORDER BY common DESC
                LIMIT $limit
                """, Map.of("userId", userId, "limit", limit));
    }

    public List<Map<String, Object>> relatedEvents(String eventId, int limit) {
        return run("""
                MATCH (e:Event {id: $eventId})-[:TAGGED_WITH]->(t:Tag)<-[:TAGGED_WITH]-(other:Event)
                WHERE other.id <> $eventId
                RETURN other.id AS eventId, other.title AS title, collect(t.name) AS sharedTags, count(t) AS score
                ORDER BY score DESC
                LIMIT $limit
                """, Map.of("eventId", eventId, "limit", limit));
    }

        public List<Map<String, Object>> usernamesByIds(List<String> ids) {
        if (ids == null || ids.isEmpty()) return List.of();
        return run("""
                MATCH (u:User) WHERE u.id IN $ids
                RETURN u.id AS id, u.username AS username
                """, Map.of("ids", ids));
    }

    public List<Map<String, Object>> findConnection(String userA, String userB) {
        return run("""
                MATCH path = shortestPath((a:User {id: $userA})-[:FOLLOWS*..3]-(b:User {id: $userB}))
                RETURN [n IN nodes(path) | n.username] AS chain, length(path) AS hops
                """, Map.of("userA", userA, "userB", userB));
    }

    public List<Map<String, Object>> ping() {
        List<Map<String, Object>> rows = run("RETURN 1 AS ok", Map.of());
        return rows.isEmpty() ? List.of(new LinkedHashMap<>()) : rows;
    }
}
