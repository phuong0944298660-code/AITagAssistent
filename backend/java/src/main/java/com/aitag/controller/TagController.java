package com.aitag.controller;

import com.aitag.config.PythonServiceClient;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/tags")
public class TagController {

    private final PythonServiceClient pythonClient;

    public TagController(PythonServiceClient pythonClient) {
        this.pythonClient = pythonClient;
    }

    @GetMapping
    public ResponseEntity<?> searchTags(
            @RequestParam(required = false) String q,
            @RequestParam(required = false) String audience,
            @RequestParam(required = false) String category) {
        Map<String, Object> result = pythonClient.searchTags(q != null ? q : "", audience, category, 50);
        List<Map<String, Object>> results = (List<Map<String, Object>>) result.getOrDefault("results", List.of());
        List<Map<String, String>> tags = results.stream().map(r -> Map.of(
                "tagName", String.valueOf(r.getOrDefault("tag_name", "")),
                "audience", String.valueOf(r.getOrDefault("audience", "")),
                "category", String.valueOf(r.getOrDefault("category", "")),
                "subCategory", String.valueOf(r.getOrDefault("sub_category", ""))
        )).collect(Collectors.toList());
        return ResponseEntity.ok(Map.of("tags", tags, "count", tags.size()));
    }

    @GetMapping("/audience/{audience}")
    public ResponseEntity<?> getTagsByAudience(@PathVariable String audience) {
        Map<String, Object> result = pythonClient.getTagsByAudience(audience);
        return ResponseEntity.ok(result);
    }

    @GetMapping("/{name}")
    public ResponseEntity<?> getTagDetail(@PathVariable String name) {
        Map<String, Object> result = pythonClient.ragQuery(name, 3);
        return ResponseEntity.ok(Map.of(
                "tagName", name,
                "answer", result.getOrDefault("answer", ""),
                "sources", result.getOrDefault("sources", List.of())
        ));
    }
}
