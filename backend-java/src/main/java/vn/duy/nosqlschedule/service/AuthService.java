package vn.duy.nosqlschedule.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.bson.types.ObjectId;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import vn.duy.nosqlschedule.domain.mongo.User;
import vn.duy.nosqlschedule.repository.UserRepository;
import vn.duy.nosqlschedule.security.JwtService;
import vn.duy.nosqlschedule.web.ApiException;
import vn.duy.nosqlschedule.web.dto.ApiRequests;

import java.security.SecureRandom;
import java.util.LinkedHashMap;
import java.util.Map;

@Slf4j
@Service
@RequiredArgsConstructor
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final RedisService redisService;
    private final GraphService graphService;
    private final CassandraService cassandraService;
    private final SecureRandom random = new SecureRandom();

    public Map<String, Object> register(ApiRequests.Register req) {
        if (req == null || isBlank(req.username()) || isBlank(req.email()) || isBlank(req.password())) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Thiếu tên đăng nhập, email hoặc mật khẩu");
        }
        if (userRepository.existsByUsername(req.username()) || userRepository.existsByEmail(req.email())) {
            throw new ApiException(HttpStatus.CONFLICT, "Tên đăng nhập đã tồn tại");
        }

        User user = new User();
        user.setUsername(req.username());
        user.setEmail(req.email());
        user.setPasswordHash(passwordEncoder.encode(req.password()));
        user.setFullName(req.fullName() == null ? "" : req.fullName());
        user.setRole("USER");
        user = userRepository.save(user);

        try {
            graphService.upsertUser(hex(user.getId()), user.getUsername(), user.getFullName());
        } catch (Exception e) {
            log.warn("[SYNC] Neo4j register {}: {}", hex(user.getId()), e.getMessage());
        }
        cassandraService.logActivity(hex(user.getId()), "register", null, Map.of("email", user.getEmail()));

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("id", hex(user.getId()));
        out.put("username", user.getUsername());
        out.put("email", user.getEmail());
        return out;
    }

    public Map<String, Object> login(ApiRequests.Login req) {
        if (req == null || isBlank(req.username()) || isBlank(req.password())) {
            throw new ApiException(HttpStatus.UNAUTHORIZED, "Sai tên đăng nhập hoặc mật khẩu");
        }
        User user = userRepository.findFirstByUsernameOrEmail(req.username(), req.username()).orElse(null);
        if (user == null) {
            cassandraService.logLogin("unknown", null, null, false);
            throw new ApiException(HttpStatus.UNAUTHORIZED, "Sai tên đăng nhập hoặc mật khẩu");
        }
        if (user.getPasswordHash() == null || !user.getPasswordHash().startsWith("$2")
                || !passwordEncoder.matches(req.password(), user.getPasswordHash())) {
            cassandraService.logLogin(hex(user.getId()), null, null, false);
            throw new ApiException(HttpStatus.UNAUTHORIZED, "Sai tên đăng nhập hoặc mật khẩu");
        }

        cassandraService.logLogin(hex(user.getId()), null, null, true);
        String role = user.getRole() == null ? "USER" : user.getRole();
        String token = jwtService.generate(hex(user.getId()), role);
        redisService.setSession(token, hex(user.getId()), jwtService.getTtlSeconds());

        try {
            graphService.upsertUser(hex(user.getId()), user.getUsername(), user.getFullName());
        } catch (Exception e) {
            log.warn("[SYNC] Neo4j login {}: {}", hex(user.getId()), e.getMessage());
        }
        cassandraService.logActivity(hex(user.getId()), "login", null, null);

        Map<String, Object> userOut = new LinkedHashMap<>();
        userOut.put("id", user.getId());
        userOut.put("username", user.getUsername());
        userOut.put("fullName", user.getFullName());

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("token", token);
        out.put("user", userOut);
        return out;
    }

    public Map<String, Object> logout(String token, String userId) {
        if (token != null) redisService.destroySession(token);
        cassandraService.logActivity(userId, "logout", null, null);
        return Map.of("ok", true);
    }

    public User me(String userId) {
        if (!ObjectId.isValid(userId)) return null;
        User user = userRepository.findById(new ObjectId(userId)).orElse(null);
        if (user != null) user.setPasswordHash(null);
        return user;
    }

    public Map<String, Object> requestOtp(ApiRequests.OtpRequest req) {
        if (req == null || isBlank(req.email())) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Thiếu email");
        }
        String code = String.valueOf(100000 + random.nextInt(900000));
        redisService.setOtp(req.email(), code, 300);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("ok", true);
        // OTP chỉ được trả ở môi trường dev cục bộ; production không bật OTP_RETURN_CODE.
        if (Boolean.getBoolean("otp.returnCode")) out.put("devCode", code);
        return out;
    }

    public Map<String, Object> verifyOtp(ApiRequests.OtpVerify req) {
        String stored = req == null || req.email() == null ? null : redisService.getOtp(req.email());
        if (stored == null || !stored.equals(req.code())) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Mã OTP không đúng hoặc đã hết hạn");
        }
        redisService.deleteOtp(req.email());
        return Map.of("ok", true);
    }

    private String hex(ObjectId id) {
        return id == null ? null : id.toHexString();
    }

    private boolean isBlank(String value) {
        return value == null || value.isBlank();
    }
}
