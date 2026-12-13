package vn.duy.nosqlschedule.web;

import lombok.RequiredArgsConstructor;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import vn.duy.nosqlschedule.service.GraphService;
import vn.duy.nosqlschedule.web.dto.ApiRequests;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/graph")
@RequiredArgsConstructor
public class GraphController {

    private final GraphService graphService;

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
