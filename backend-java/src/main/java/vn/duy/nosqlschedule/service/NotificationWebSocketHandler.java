package vn.duy.nosqlschedule.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.TextWebSocketHandler;

import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArraySet;

@Slf4j
@Component
@RequiredArgsConstructor
public class NotificationWebSocketHandler extends TextWebSocketHandler {

    private final ObjectMapper objectMapper;
    private final Set<WebSocketSession> sessions = new CopyOnWriteArraySet<>();
    private final Map<String, Set<WebSocketSession>> byUser = new ConcurrentHashMap<>();

    @Override
    public void afterConnectionEstablished(WebSocketSession session) {
        sessions.add(session);
        Object uid = session.getAttributes().get("userId");
        if (uid != null) registerUser(String.valueOf(uid), session);
        log.info("[WS] client connected: {}", session.getId());
    }

    @Override
    public void afterConnectionClosed(WebSocketSession session, CloseStatus status) {
        sessions.remove(session);
        Object uid = session.getAttributes().get("userId");
        if (uid != null) unregisterUser(String.valueOf(uid), session);
    }

    public void broadcast(Map<String, Object> payload) {
        // Chi gui cho dung nguoi dung; khong co userId hop le thi khong phat rong.
        Object uid = payload.get("userId");
        if (uid == null) return;
        Set<WebSocketSession> targets = byUser.get(String.valueOf(uid));
        if (targets == null || targets.isEmpty()) return;
        try {
            String message = objectMapper.writeValueAsString(payload);
            for (WebSocketSession session : targets) {
                if (!session.isOpen()) continue;
                try {
                    synchronized (session) {
                        session.sendMessage(new TextMessage(message));
                    }
                } catch (Exception e) {
                    log.warn("[WS] send failed: {}", e.getMessage());
                }
            }
        } catch (Exception e) {
            log.warn("[WS] serialize failed: {}", e.getMessage());
        }
    }

    public void registerUser(String userId, WebSocketSession session) {
        byUser.computeIfAbsent(userId, k -> new CopyOnWriteArraySet<>()).add(session);
    }

    public void unregisterUser(String userId, WebSocketSession session) {
        Set<WebSocketSession> set = byUser.get(userId);
        if (set != null) set.remove(session);
    }
}
