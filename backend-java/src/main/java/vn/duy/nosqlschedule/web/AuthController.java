package vn.duy.nosqlschedule.web;

import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import vn.duy.nosqlschedule.service.AuthService;
import vn.duy.nosqlschedule.web.dto.ApiRequests;

import java.util.Map;

@RestController
@RequestMapping("/api/auth")
@RequiredArgsConstructor
public class AuthController {

    private final AuthService authService;

    @PostMapping("/register")
    public ResponseEntity<Map<String, Object>> register(@RequestBody ApiRequests.Register req) {
        return ResponseEntity.status(HttpStatus.CREATED).body(authService.register(req));
    }

    @PostMapping("/login")
    public Map<String, Object> login(@RequestBody ApiRequests.Login req) {
        return authService.login(req);
    }

    @PostMapping("/logout")
    public Map<String, Object> logout(@RequestHeader(value = "Authorization", required = false) String header,
                                      Authentication auth) {
        return authService.logout(token(header), auth.getName());
    }

    @GetMapping("/me")
    public Object me(Authentication auth) {
        Object user = authService.me(auth.getName());
        if (user == null) {
            throw new ApiException(HttpStatus.UNAUTHORIZED, "Phiên không hợp lệ");
        }
        return user;
    }

    @PostMapping("/otp/request")
    public Map<String, Object> requestOtp(@RequestBody ApiRequests.OtpRequest req) {
        return authService.requestOtp(req);
    }

    @PostMapping("/otp/verify")
    public Map<String, Object> verifyOtp(@RequestBody ApiRequests.OtpVerify req) {
        return authService.verifyOtp(req);
    }

    private String token(String header) {
        return header != null && header.startsWith("Bearer ") ? header.substring(7) : null;
    }
}
