package vn.duy.nosqlschedule.web;

import lombok.RequiredArgsConstructor;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.aggregation.Aggregation;
import org.springframework.data.mongodb.core.aggregation.AggregationResults;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import vn.duy.nosqlschedule.service.GraphService;
import vn.duy.nosqlschedule.web.dto.ApiRequests;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/graph")
@RequiredArgsConstructor
public class GraphController {

    private final GraphService graphService;
    private final MongoTemplate mongoTemplate;

    @GetMapping("/tags")
    public List<Map<String, Object>> popularTags(@RequestParam(defaultValue = "12") int limit) {
        int lim = Math.max(1, Math.min(limit, 30));
        Aggregation agg = Aggregation.newAggregation(
                Aggregation.unwind("tags"),
                Aggregation.match(org.springframework.data.mongodb.core.query.Criteria.where("tags").ne("")),
                Aggregation.group("tags").count().as("count"),
                Aggregation.sort(org.springframework.data.domain.Sort.Direction.DESC, "count"),
                Aggregation.limit(lim));
        AggregationResults<Map> results = mongoTemplate.aggregate(agg, "events", Map.class);
        List<Map<String, Object>> out = new java.util.ArrayList<>();
        for (Map row : results.getMappedResults()) {
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("tag", row.get("_id"));
            item.put("count", row.get("count"));
            out.add(item);
        }
        return out;
    }

    @GetMapping("/suggest-events")
    public List<Map<String, Object>> suggestEvents(@RequestParam(defaultValue = "10") int limit, Authentication auth) {
        return graphService.suggestEvents(auth.getName(), limit);
    }

    @GetMapping("/similar-users")
    public List<Map<String, Object>> similarUsers(@RequestParam(defaultValue = "10") int limit, Authentication auth) {
        return graphService.similarUsers(auth.getName(), limit);
    }

    @GetMapping("/related-events/{eventId}")
    public List<Map<String, Object>> relatedEvents(@PathVariable String eventId,
                                                   @RequestParam(defaultValue = "10") int limit) {
        return graphService.relatedEvents(eventId, limit);
    }

    @PostMapping("/interest")
    public Map<String, Object> interest(@RequestBody ApiRequests.InterestBody body, Authentication auth) {
        if (body == null || body.tag() == null || body.tag().isBlank()) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Thiếu tag");
        }
        graphService.interestedIn(auth.getName(), body.tag());
        return Map.of("ok", true);
    }

    @PostMapping("/follow/{userId}")
    public Map<String, Object> follow(@PathVariable String userId, Authentication auth) {
        graphService.follow(auth.getName(), userId);
        return Map.of("ok", true);
    }

    @GetMapping("/connection/{userId}")
    public List<Map<String, Object>> connection(@PathVariable String userId, Authentication auth) {
        return graphService.findConnection(auth.getName(), userId);
    }
}
