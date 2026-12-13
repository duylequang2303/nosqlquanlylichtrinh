package vn.duy.nosqlschedule.service;

import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import vn.duy.nosqlschedule.web.ApiException;

import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.TimeUnit;

@Slf4j
@Service
public class AdminService {

    private static final Set<String> ALLOWED_DATABASES = Set.of("mongo", "redis", "cassandra", "neo4j");
    private static final Set<String> ALLOWED_ACTIONS = Set.of("backup", "restore", "export", "import");

    @Value("${app.backup.script}")
    private String scriptPath;

    public Map<String, Object> run(String action, String database) {
        if (!ALLOWED_ACTIONS.contains(action)) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Hành động không hợp lệ");
        }
        if (!ALLOWED_DATABASES.contains(database)) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "CSDL không hợp lệ");
        }

        Path script = resolveScript();
        if (!Files.isReadable(script)) {
            throw new ApiException(HttpStatus.INTERNAL_SERVER_ERROR, "Không tìm thấy script: " + script);
        }

        try {
            ProcessBuilder builder = new ProcessBuilder("bash", script.toString(), action, database);
            builder.redirectErrorStream(true);
            Process process = builder.start();

            ByteArrayOutputStream output = new ByteArrayOutputStream();
            Thread reader = new Thread(() -> {
                try {
                    process.getInputStream().transferTo(output);
                } catch (Exception ignored) {
                }
            });
            reader.start();

            boolean finished = process.waitFor(180, TimeUnit.SECONDS);
            if (!finished) {
                process.destroyForcibly();
                throw new ApiException(HttpStatus.INTERNAL_SERVER_ERROR, "Script quá thời gian 180 giây");
            }
            reader.join(5000);

            String text = output.toString(StandardCharsets.UTF_8);
            log.info("[ADMIN] {} {} exit={}", action, database, process.exitValue());
            if (process.exitValue() != 0) {
                throw new ApiException(HttpStatus.INTERNAL_SERVER_ERROR,
                        "Script thất bại: " + text.substring(Math.max(0, text.length() - 800)));
            }

            Map<String, Object> result = new LinkedHashMap<>();
            result.put("ok", true);
            result.put("action", action);
            result.put("database", database);
            result.put("output", text);
            return result;
        } catch (ApiException e) {
            throw e;
        } catch (Exception e) {
            throw new ApiException(HttpStatus.INTERNAL_SERVER_ERROR, "Không chạy được script: " + e.getMessage());
        }
    }

    private Path resolveScript() {
        Path configured = Path.of(scriptPath).toAbsolutePath().normalize();
        if (Files.exists(configured)) return configured;
        Path fallback = Path.of("scripts", "db-admin.sh").toAbsolutePath().normalize();
        if (Files.exists(fallback)) return fallback;
        return configured;
    }
}
