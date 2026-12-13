package vn.duy.nosqlschedule.web;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import vn.duy.nosqlschedule.domain.mongo.Event;
import vn.duy.nosqlschedule.domain.mongo.Note;
import vn.duy.nosqlschedule.repository.EventRepository;
import vn.duy.nosqlschedule.repository.NoteRepository;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/ai")
@RequiredArgsConstructor
public class AiController {

    private static final Pattern LINE = Pattern.compile(
            "^(.+?)\\s+[\\u2014\\u2013]\\s+(\\d{1,2})/(\\d{1,2})/(\\d{4})\\s+(\\d{1,2}):(\\d{2})\\s*(?:[\\u2014\\u2013]\\s*(.*))?$");
    private static final Pattern BRACKET_TAG = Pattern.compile("\\[([^\\]]+)\\]");

    private final EventRepository eventRepository;
    private final NoteRepository noteRepository;
    private final ObjectMapper objectMapper;

    @Value("${app.ai.base-url:https://tokenharbor.ai/v1}")
    private String baseUrl;

    @Value("${app.ai.model:deepseek-v4.1-flash:free}")
    private String model;

    @Value("${app.ai.api-key:}")
    private String apiKey;

    private static final String SYSTEM_PROMPT = String.join("\n",
            "Bạn là trợ lý lập lịch cá nhân, trả lời bằng tiếng Việt.",
            "Dựa vào các việc và ghi chú của người dùng, đề xuất đúng 3 việc nên thêm vào lịch.",
            "Mỗi việc viết trên một dòng theo mẫu: \"- Tiêu đề — dd/MM/yyyy HH:mm — lý do ngắn\".",
            "Lý do không quá 12 từ. Không dùng Markdown, không thêm lời mở đầu.",
            "Không đề xuất lại đúng tiêu đề đã có trong danh sách việc.",
            "Chỉ chọn thời điểm sau thời điểm hiện tại.",
            "Ưu tiên việc sát ngày hôm nay và các nhãn người dùng đã dùng.");

    @PostMapping("/suggestions")
    public Map<String, Object> suggestions(Authentication auth) {
        if (apiKey == null || apiKey.isBlank()) {
            throw new ApiException(HttpStatus.SERVICE_UNAVAILABLE, "Chưa cấu hình AI trên máy chủ");
        }
        String userId = auth.getName();
        List<Event> events = eventRepository.findByUserIdAndStatusNot(userId, "done").stream()
                .sorted((a, b) -> {
                    Instant x = a.getStartAt(), y = b.getStartAt();
                    if (x == null && y == null) return 0;
                    if (x == null) return 1;
                    if (y == null) return -1;
                    return x.compareTo(y);
                }).limit(20).collect(Collectors.toList());
        List<Note> notes = noteRepository.findByUserId(userId).stream()
                .sorted((a, b) -> {
                    Instant x = a.getCreatedAt(), y = b.getCreatedAt();
                    if (x == null && y == null) return 0;
                    if (x == null) return 1;
                    if (y == null) return -1;
                    return y.compareTo(x);
                }).limit(8).collect(Collectors.toList());

        StringBuilder prompt = new StringBuilder();
        prompt.append("Hôm nay: ").append(LocalDateTime.now().format(DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm"))).append("\n\n");
        prompt.append("Việc đang mở:\n");
        if (events.isEmpty()) {
            prompt.append("(chưa có việc nào)\n");
        } else {
            for (Event e : events) {
                prompt.append("- ").append(e.getTitle()).append(" | ")
                        .append(e.getStartAt()).append(" | ").append(e.getPriority());
                if (e.getTags() != null && !e.getTags().isEmpty()) {
                    prompt.append(" [").append(String.join(", ", e.getTags())).append("]");
                }
                prompt.append("\n");
            }
        }
        prompt.append("\nGhi chú gần đây:\n");
        if (notes.isEmpty()) {
            prompt.append("(chưa có ghi chú)");
        } else {
            for (Note n : notes) {
                String content = n.getContent() == null ? "" : n.getContent();
                if (content.length() > 120) content = content.substring(0, 120);
                prompt.append("- ").append(n.getTitle() == null || n.getTitle().isBlank() ? "(không tiêu đề)" : n.getTitle())
                        .append(": ").append(content).append("\n");
            }
        }

        try {
            String url = baseUrl.replaceAll("/+$", "") + "/chat/completions";
            Map<String, Object> reqBody = new LinkedHashMap<>();
            reqBody.put("model", model);
            reqBody.put("messages", List.of(
                    Map.of("role", "system", "content", SYSTEM_PROMPT),
                    Map.of("role", "user", "content", prompt.toString())));
            reqBody.put("temperature", 0.6);
            reqBody.put("max_tokens", 400);
            reqBody.put("stream", false);

            HttpRequest request = HttpRequest.newBuilder(URI.create(url))
                    .timeout(Duration.ofSeconds(30))
                    .header("Content-Type", "application/json")
                    .header("Authorization", "Bearer " + apiKey)
                    .POST(HttpRequest.BodyPublishers.ofString(objectMapper.writeValueAsString(reqBody)))
                    .build();
            HttpResponse<String> resp = HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString());
            if (resp.statusCode() == 429) {
                throw new ApiException(HttpStatus.BAD_GATEWAY, "AI đang bận, thử lại sau ít phút");
            }
            if (resp.statusCode() < 200 || resp.statusCode() >= 300) {
                throw new ApiException(HttpStatus.BAD_GATEWAY, "Dịch vụ AI lỗi (" + resp.statusCode() + ")");
            }
            JsonNode root = objectMapper.readTree(resp.body());
            String text = root.path("choices").path(0).path("message").path("content").asText("").trim();
            if (text.isBlank()) {
                throw new ApiException(HttpStatus.BAD_GATEWAY, "AI trả lời rỗng, thử lại");
            }
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("text", text);
            out.put("items", parseSuggestions(text));
            out.put("model", model);
            return out;
        } catch (ApiException e) {
            throw e;
        } catch (Exception e) {
            throw new ApiException(HttpStatus.BAD_GATEWAY, "Không gọi được AI, thử lại sau");
        }
    }

    static List<Map<String, Object>> parseSuggestions(String text) {
        List<Map<String, Object>> items = new ArrayList<>();
        long now = System.currentTimeMillis();
        for (String raw : text.split("\\n")) {
            String line = raw.trim().replaceFirst("^[-*•]\\s*", "");
            if (line.isEmpty()) continue;
            Matcher m = LINE.matcher(line);
            if (!m.matches()) continue;
            Instant startAt = LocalDateTime.of(
                    Integer.parseInt(m.group(4)), Integer.parseInt(m.group(3)), Integer.parseInt(m.group(2)),
                    Integer.parseInt(m.group(5)), Integer.parseInt(m.group(6)))
                    .atZone(ZoneId.systemDefault()).toInstant();
            if (startAt.toEpochMilli() <= now) continue;
            String reason = m.group(7) == null ? "" : m.group(7);
            List<String> tags = new ArrayList<>();
            Matcher tm = BRACKET_TAG.matcher(reason);
            while (tm.find()) {
                for (String t : tm.group(1).split("[,;]")) {
                    String tag = t.trim().replaceFirst("^#", "");
                    if (!tag.isEmpty()) tags.add(tag);
                }
            }
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("title", m.group(1).trim());
            item.put("startAt", startAt.toString());
            item.put("reason", reason.replaceAll("\\[[^\\]]*\\]", "").trim());
            item.put("tags", tags);
            items.add(item);
            if (items.size() >= 5) break;
        }
        return items;
    }
}
