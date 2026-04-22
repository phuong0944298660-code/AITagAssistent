package com.aitag.controller;

import com.aitag.config.PythonServiceClient;
import com.aitag.dto.RecommendRequestDto;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
public class RecommendController {

    private final PythonServiceClient pythonClient;

    public RecommendController(PythonServiceClient pythonClient) {
        this.pythonClient = pythonClient;
    }

    @PostMapping("/recommend")
    public ResponseEntity<?> recommend(@RequestBody RecommendRequestDto req) {
        Map<String, Object> result = pythonClient.recommendTags(req.getAudience(), req.getGoal(), req.getCategory());
        return ResponseEntity.ok(Map.of(
                "recommendation", result.getOrDefault("recommendation", result.getOrDefault("content", "")),
                "tags_used", result.getOrDefault("tags_used", List.of())
        ));
    }
}
