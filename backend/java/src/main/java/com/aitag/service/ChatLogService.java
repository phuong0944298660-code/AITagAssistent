package com.aitag.service;

import com.aitag.entity.ChatConversationLog;
import com.aitag.repository.ChatConversationLogRepository;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.Map;

@Service
public class ChatLogService {

    private final ChatConversationLogRepository repository;
    private final ObjectMapper objectMapper;

    public ChatLogService(ChatConversationLogRepository repository, ObjectMapper objectMapper) {
        this.repository = repository;
        this.objectMapper = objectMapper;
    }

    public void logSuccess(
            String sessionId,
            String userText,
            String historyText,
            Map<String, Object> response,
            LocalDateTime requestAt,
            LocalDateTime responseAt,
            long latencyMs
    ) {
        try {
            ChatConversationLog log = baseLog(sessionId, userText, historyText, requestAt, responseAt, latencyMs);
            log.setAssistantResponse(asString(response.get("content")));
            log.setResponseType(asString(response.get("type")));
            log.setIntent(asString(response.get("intent")));
            log.setSlotsJson(toJson(response.get("slots")));
            log.setSuccess(true);
            repository.save(log);
        } catch (Exception e) {
            System.err.println("[ChatLog] Failed to save success log: " + e.getMessage());
        }
    }

    public void logFailure(
            String sessionId,
            String userText,
            String historyText,
            Exception error,
            LocalDateTime requestAt,
            LocalDateTime responseAt,
            long latencyMs
    ) {
        try {
            ChatConversationLog log = baseLog(sessionId, userText, historyText, requestAt, responseAt, latencyMs);
            log.setSuccess(false);
            log.setErrorMessage(sanitizeError(error));
            repository.save(log);
        } catch (Exception e) {
            System.err.println("[ChatLog] Failed to save failure log: " + e.getMessage());
        }
    }

    private ChatConversationLog baseLog(
            String sessionId,
            String userText,
            String historyText,
            LocalDateTime requestAt,
            LocalDateTime responseAt,
            long latencyMs
    ) {
        ChatConversationLog log = new ChatConversationLog();
        log.setSessionId(sessionId);
        log.setUserText(userText);
        log.setHistoryText(historyText);
        log.setRequestAt(requestAt);
        log.setResponseAt(responseAt);
        log.setLatencyMs(latencyMs);
        return log;
    }

    private String asString(Object value) {
        return value == null ? null : String.valueOf(value);
    }

    private String toJson(Object value) throws JsonProcessingException {
        return value == null ? null : objectMapper.writeValueAsString(value);
    }

    private String sanitizeError(Exception error) {
        String message = error.getMessage();
        if (message == null || message.isBlank()) {
            return error.getClass().getSimpleName();
        }
        return message.length() > 4000 ? message.substring(0, 4000) : message;
    }
}
