package vn.duy.nosqlschedule.web;

import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import vn.duy.nosqlschedule.domain.mongo.Note;
import vn.duy.nosqlschedule.service.NoteService;
import vn.duy.nosqlschedule.web.dto.ApiRequests;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/notes")
@RequiredArgsConstructor
public class NoteController {

    private final NoteService noteService;

    @GetMapping
    public List<Note> list(@RequestParam(required = false) String q,
                           @RequestParam(required = false) String tag,
                           @RequestParam(required = false) String eventId,
                           Authentication auth) {
        return noteService.list(auth.getName(), q, tag, eventId);
    }

    @PostMapping
    public ResponseEntity<Note> create(@RequestBody ApiRequests.NoteBody body, Authentication auth) {
        return ResponseEntity.status(HttpStatus.CREATED).body(noteService.create(auth.getName(), body));
    }

    @PutMapping("/{id}")
    public Note update(@PathVariable String id, @RequestBody ApiRequests.NoteBody body, Authentication auth) {
        return noteService.update(auth.getName(), id, body);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(@PathVariable String id, Authentication auth) {
        noteService.delete(auth.getName(), id);
        return Map.of("ok", true);
    }
}
