package vn.duy.nosqlschedule.config;

import lombok.RequiredArgsConstructor;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.server.ServerHttpRequest;
import org.springframework.http.server.ServerHttpResponse;
import org.springframework.web.socket.WebSocketHandler;
import org.springframework.web.socket.config.annotation.EnableWebSocket;
import org.springframework.web.socket.config.annotation.WebSocketConfigurer;
import org.springframework.web.socket.config.annotation.WebSocketHandlerRegistry;
import org.springframework.web.socket.server.HandshakeInterceptor;
import vn.duy.nosqlschedule.security.JwtService;
import vn.duy.nosqlschedule.service.NotificationWebSocketHandler;
import vn.duy.nosqlschedule.service.RedisService;

import java.util.Map;

@Configuration
@EnableWebSocket
@RequiredArgsConstructor
public class WebSocketConfig implements WebSocketConfigurer {

    private final NotificationWebSocketHandler handler;
    private final JwtService jwtService;
    private final RedisService redisService;

    @Override
    public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) {
        registry.addHandler(handler, "/ws").setAllowedOriginPatterns("*")
                .addInterceptors(new HandshakeInterceptor() {
                    @Override
                    public boolean beforeHandshake(ServerHttpRequest request, ServerHttpResponse response,
                                                   WebSocketHandler wsHandler, Map<String, Object> attributes) {
                        try {
                            String query = request.getURI().getRawQuery();
                            String token = null;
                            if (query != null) {
                                for (String pair : query.split("&")) {
                                    if (pair.startsWith("token=")) token = pair.substring(6);
                                }
                            }
                            if (token == null || token.isBlank()) return false;
                            String userId = jwtService.parse(token).getSubject();
                            if (userId == null || !userId.equals(redisService.getSession(token))) return false;
                            attributes.put("userId", userId);
                            return true;
                        } catch (Exception e) {
                            return false;
                        }
                    }

                    @Override
                    public void afterHandshake(ServerHttpRequest request, ServerHttpResponse response,
                                               WebSocketHandler wsHandler, Exception exception) {
                    }
                });
    }
}
