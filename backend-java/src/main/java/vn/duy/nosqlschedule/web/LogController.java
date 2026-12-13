package vn.duy.nosqlschedule.web;

import lombok.RequiredArgsConstructor;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import vn.duy.nosqlschedule.service.CassandraService;

import java.time.YearMonth;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/logs")
@RequiredArgsConstructor
public class LogController {

    private final CassandraService cassandraService;

    @GetMapping("/history")
    public List<Map<String, Object>> history(@RequestParam(required = false) String month,
                                             @RequestParam(defaultValue = "50") int limit,
                                             Authentication auth) {
        return cassandraService.getActivityHistory(auth.getName(), month(month), limit);
    }

    @GetMapping("/history/{action}")
    public List<Map<String, Object>> historyByAction(@PathVariable String action,
                                                     @RequestParam(required = false) String month,
                                                     @RequestParam(defaultValue = "50") int limit,
                                                     Authentication auth) {
        return cassandraService.getActivityByAction(auth.getName(), month(month), action, limit);
    }

    @GetMapping("/daily-stats")
    public List<Map<String, Object>> dailyStats(@RequestParam(required = false) String month,
                                                Authentication auth) {
        return cassandraService.getDailyCounts(auth.getName(), month(month));
    }

    private String month(String value) {
        return value == null || value.isBlank() ? YearMonth.now().toString() : value;
    }
}
