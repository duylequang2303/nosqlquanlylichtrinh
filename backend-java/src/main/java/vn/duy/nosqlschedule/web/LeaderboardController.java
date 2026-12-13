package vn.duy.nosqlschedule.web;

import lombok.RequiredArgsConstructor;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import vn.duy.nosqlschedule.service.LeaderboardService;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/leaderboard")
@RequiredArgsConstructor
public class LeaderboardController {

    private final LeaderboardService leaderboardService;

    @GetMapping
    public List<Map<String, Object>> board(@RequestParam(defaultValue = "10") int top) {
        return leaderboardService.board(top);
    }

    @GetMapping("/me")
    public Map<String, Object> me(Authentication auth) {
        return leaderboardService.me(auth.getName());
    }
}
