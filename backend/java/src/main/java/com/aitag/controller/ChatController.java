package com.aitag.controller;

import com.aitag.config.PythonServiceClient;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/chat")
public class ChatController {

    private final PythonServiceClient pythonClient;

    public ChatController(PythonServiceClient pythonClient) {
        this.pythonClient = pythonClient;
    }

    @PostMapping
    public ResponseEntity<?> chat(@RequestBody Map<String, Object> request) {
        String text = (String) request.getOrDefault("text", "");
        String history = (String) request.getOrDefault("history", "");
        String sessionId = (String) request.getOrDefault("session_id", "default");

        // Pass-through to Python central orchestrator
        Map<String, Object> result = pythonClient.chat(text, history, sessionId);
        return ResponseEntity.ok(result);
    }
}
