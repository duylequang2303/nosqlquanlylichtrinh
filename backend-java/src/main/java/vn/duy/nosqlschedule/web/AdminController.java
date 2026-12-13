package vn.duy.nosqlschedule.web;

import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;
import vn.duy.nosqlschedule.service.AdminService;

import java.util.Map;

@RestController
@RequestMapping("/api/admin")
@RequiredArgsConstructor
public class AdminController {

    private final AdminService adminService;

    @PostMapping("/backup/{database}")
    public Map<String, Object> backup(@PathVariable String database) {
        return adminService.run("backup", database);
    }

    @PostMapping("/restore/{database}")
    public Map<String, Object> restore(@PathVariable String database) {
        return adminService.run("restore", database);
    }

    @PostMapping("/export/{database}")
    public Map<String, Object> export(@PathVariable String database) {
        return adminService.run("export", database);
    }

    @PostMapping("/import/{database}")
    public Map<String, Object> importDatabase(@PathVariable String database) {
        return adminService.run("import", database);
    }
}
