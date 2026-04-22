package com.aitag.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;

import java.util.Map;

@Component
public class PythonServiceClient {

    private final WebClient webClient;

    public PythonServiceClient(@Value("${ai.python-service-url}") String baseUrl) {
        this.webClient = WebClient.builder()
                .baseUrl(baseUrl)
                .build();
    }

    public Map<String, Object> ragQuery(String question, int k) {
        return webClient.post()
                .uri("/rag/query")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(Map.of("question", question, "k", k))
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }

    public Map<String, Object> classifyIntent(String text, String history) {
        return webClient.post()
                .uri("/intent/classify")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(Map.of("text", text, "history", history))
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }

    public Map<String, Object> recommendTags(String audience, String goal, String category) {
        Map<String, Object> body = new java.util.HashMap<>();
        body.put("audience", audience);
        body.put("goal", goal);
        if (category != null) body.put("category", category);
        return webClient.post()
                .uri("/agent/recommend")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(body)
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }

    public Map<String, Object> agentChat(String text, String threadId) {
        return webClient.post()
                .uri("/agent/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(Map.of("text", text, "thread_id", threadId))
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }

    public Map<String, Object> searchTags(String query, String audience, String category, int k) {
        java.util.Map<String, Object> body = new java.util.HashMap<>();
        body.put("query", query);
        body.put("k", k);
        if (audience != null) body.put("audience", audience);
        if (category != null) body.put("category", category);
        return webClient.post()
                .uri("/tags/search")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(body)
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }

    public Map<String, Object> getTagsByAudience(String audience) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder.path("/tags/audience/{audience}").build(audience))
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }

    public Map<String, Object> chat(String text, String history, String sessionId) {
        java.util.Map<String, Object> body = new java.util.HashMap<>();
        body.put("text", text);
        body.put("history", history);
        body.put("session_id", sessionId);
        return webClient.post()
                .uri("/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(body)
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }
}
