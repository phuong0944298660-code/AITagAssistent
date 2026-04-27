package com.aitag.controller;

import com.aitag.config.PythonServiceClient;
import com.aitag.service.ChatLogService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.Duration;
import java.time.LocalDateTime;
import java.util.Map;

@RestController
@RequestMapping("/api/chat")
public class ChatController {

    private final PythonServiceClient pythonClient;
    private final ChatLogService chatLogService;

    public ChatController(PythonServiceClient pythonClient, ChatLogService chatLogService) {
        this.pythonClient = pythonClient;
        this.chatLogService = chatLogService;
    }

    @PostMapping
    public ResponseEntity<?> chat(@RequestBody Map<String, Object> request) {
        String text = (String) request.getOrDefault("text", "");
        String history = (String) request.getOrDefault("history", "");
        String sessionId = (String) request.getOrDefault("session_id", "default");
        LocalDateTime requestAt = LocalDateTime.now();
        long startNanos = System.nanoTime();

        try {
            Map<String, Object> result = pythonClient.chat(text, history, sessionId);
            LocalDateTime responseAt = LocalDateTime.now();
            long latencyMs = Duration.ofNanos(System.nanoTime() - startNanos).toMillis();
            chatLogService.logSuccess(sessionId, text, history, result, requestAt, responseAt, latencyMs);
            return ResponseEntity.ok(result);
        } catch (RuntimeException e) {
            LocalDateTime responseAt = LocalDateTime.now();
            long latencyMs = Duration.ofNanos(System.nanoTime() - startNanos).toMillis();
            chatLogService.logFailure(sessionId, text, history, e, requestAt, responseAt, latencyMs);
            throw e;
        }
    }
}
