package vn.duy.nosqlschedule.service;

import com.datastax.oss.driver.api.core.CqlSession;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import vn.duy.nosqlschedule.domain.mongo.User;
import vn.duy.nosqlschedule.repository.UserRepository;

import java.util.LinkedHashMap;
import java.util.Map;

@Slf4j
@Component
@RequiredArgsConstructor
public class StartupRunner implements ApplicationRunner {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final GraphService graphService;
    private final CassandraService cassandraService;
    private final RedisService redisService;
    private final CqlSession cqlSession;
    private final org.springframework.data.redis.core.StringRedisTemplate redisTemplate;

    @Value("${app.admin.username}")
    private String adminUsername;

    @Value("${app.admin.password}")
    private String adminPassword;

    @Override
    public void run(ApplicationArguments args) {
        Map<String, String> status = new LinkedHashMap<>();
        try {
            status.put("mongo", "ok (" + userRepository.count() + " users)");
        } catch (Exception e) {
            status.put("mongo", "fail: " + e.getMessage());
        }
        try {
            redisTemplate.getConnectionFactory().getConnection().ping();
            status.put("redis", "ok");
        } catch (Exception e) {
            status.put("redis", "fail: " + e.getMessage());
        }
        try {
            cqlSession.execute("SELECT release_version FROM system.local").one();
            status.put("cassandra", "ok");
        } catch (Exception e) {
            status.put("cassandra", "fail: " + e.getMessage());
        }
        try {
            graphService.ping();
            status.put("neo4j", "ok");
        } catch (Exception e) {
            status.put("neo4j", "fail: " + e.getMessage());
        }
        log.info("[BOOTSTRAP] Database status: {}", status);

        try {
            graphService.ensureConstraints();
        } catch (Exception e) {
            log.warn("[BOOTSTRAP] Neo4j constraints: {}", e.getMessage());
        }

        try {
            if (adminUsername == null || adminUsername.isBlank()
                    || adminPassword == null || adminPassword.isBlank()) {
                log.warn("[BOOTSTRAP] Bo qua tao ADMIN: chua dat ADMIN_PASSWORD (dat bien moi truong truoc khi chay)");
            } else {
                User admin = userRepository.findByUsername(adminUsername).orElse(null);
                if (admin == null) {
                    admin = new User();
                    admin.setUsername(adminUsername);
                    admin.setEmail(adminUsername + "@local");
                    admin.setPasswordHash(passwordEncoder.encode(adminPassword));
                    admin.setFullName("Quản trị hệ thống");
                    admin.setRole("ADMIN");
                    admin = userRepository.save(admin);
                    log.info("[BOOTSTRAP] Đã tạo tài khoản ADMIN '{}'", adminUsername);
                    graphService.upsertUser(admin.getId().toHexString(), admin.getUsername(), admin.getFullName());
                } else if (!"ADMIN".equals(admin.getRole())) {
                    // Khong tu nang quyen: tai khoan trung ten da ton tai tu truoc (co the do nguoi khac dang ky).
                    log.warn("[BOOTSTRAP] Username '{}' da ton tai voi role={} — KHONG tu nang len ADMIN. "
                            + "Neu day la admin that, doi role trong MongoDB thu cong.",
                            adminUsername, admin.getRole());
                } else {
                    log.info("[BOOTSTRAP] Tai khoan ADMIN '{}' da ton tai, giu nguyen.", adminUsername);
                }
            }
        } catch (Exception e) {
            log.warn("[BOOTSTRAP] Không tao duoc tai khoan ADMIN: {}", e.getMessage());
        }
    }
}
