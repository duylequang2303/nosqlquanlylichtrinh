package vn.duy.nosqlschedule.service;

import lombok.RequiredArgsConstructor;
import org.bson.types.ObjectId;
import org.springframework.stereotype.Service;
import vn.duy.nosqlschedule.domain.mongo.User;
import vn.duy.nosqlschedule.repository.UserRepository;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class LeaderboardService {

    private final RedisService redisService;
    private final UserRepository userRepository;
    private final GraphService graphService;

    public List<Map<String, Object>> board(int top) {
        List<Map<String, Object>> board = redisService.leaderboard(top);
        List<String> ids = board.stream().map(row -> String.valueOf(row.get("userId"))).toList();

        Map<String, String[]> names = new HashMap<>();
        List<ObjectId> objectIds = new ArrayList<>();
        for (String id : ids) {
            if (ObjectId.isValid(id)) objectIds.add(new ObjectId(id));
        }
        for (User user : userRepository.findByIdIn(objectIds)) {
            names.put(user.getId().toHexString(), new String[]{
                    user.getUsername(),
                    user.getFullName() == null || user.getFullName().isBlank()
                            ? user.getUsername() : user.getFullName()
            });
        }
        List<String> missing = ids.stream().filter(id -> !names.containsKey(id)).toList();
        if (!missing.isEmpty()) {
            try {
                for (Map<String, Object> row : graphService.usernamesByIds(missing)) {
                    String id = String.valueOf(row.get("id"));
                    String username = String.valueOf(row.get("username"));
                    names.put(id, new String[]{username, username});
                }
            } catch (Exception ignored) {
            }
        }

        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> row : board) {
            String id = String.valueOf(row.get("userId"));
            String[] name = names.get(id);
            Map<String, Object> item = new LinkedHashMap<>(row);
            item.put("username", name == null ? null : name[0]);
            item.put("displayName", name == null
                    ? "Người dùng " + id.substring(Math.max(0, id.length() - 4))
                    : name[1]);
            out.add(item);
        }
        return out;
    }

    public Map<String, Object> me(String userId) {
        List<Map<String, Object>> board = redisService.leaderboard(1000);
        Map<String, Object> mine = board.stream()
                .filter(row -> userId.equals(String.valueOf(row.get("userId"))))
                .findFirst().orElse(null);

        User user = null;
        if (ObjectId.isValid(userId)) {
            user = userRepository.findById(new ObjectId(userId)).orElse(null);
        }
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("userId", userId);
        out.put("username", user == null ? null : user.getUsername());
        out.put("displayName", user == null ? null
                : (user.getFullName() == null || user.getFullName().isBlank()
                ? user.getUsername() : user.getFullName()));
        out.put("points", mine == null ? 0L : mine.get("points"));
        return out;
    }
}
