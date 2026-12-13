package vn.duy.nosqlschedule.web;

import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import vn.duy.nosqlschedule.domain.mongo.Event;
import vn.duy.nosqlschedule.service.EventService;
import vn.duy.nosqlschedule.web.dto.ApiRequests;

import java.util.Map;

@RestController
@RequestMapping("/api/events")
@RequiredArgsConstructor
public class EventController {

    private final EventService eventService;

    @GetMapping
    public Map<String, Object> list(@RequestParam(required = false) String from,
                                    @RequestParam(required = false) String to,
                                    @RequestParam(required = false) String status,
                                    @RequestParam(required = false) String tag,
                                    @RequestParam(required = false) String q,
                                    @RequestParam(required = false, defaultValue = "startAt") String sort,
                                    Authentication auth) {
        return eventService.list(auth.getName(), from, to, status, tag, q, sort);
    }

    @GetMapping("/stats")
    public Map<String, Object> stats(Authentication auth) {
        return eventService.stats(auth.getName());
    }

    @GetMapping("/{id}")
    public Event get(@PathVariable String id, Authentication auth) {
        return eventService.get(auth.getName(), id);
    }

    @PostMapping
    public ResponseEntity<Event> create(@RequestBody ApiRequests.EventBody body, Authentication auth) {
        return ResponseEntity.status(HttpStatus.CREATED).body(eventService.create(auth.getName(), body));
    }

    @PutMapping("/{id}")
    public Event update(@PathVariable String id, @RequestBody ApiRequests.EventBody body, Authentication auth) {
        return eventService.update(auth.getName(), id, body);
    }

    @PatchMapping("/{id}/complete")
    public Map<String, Object> complete(@PathVariable String id, Authentication auth) {
        return eventService.complete(auth.getName(), id);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(@PathVariable String id, Authentication auth) {
        return eventService.delete(auth.getName(), id);
    }
}
