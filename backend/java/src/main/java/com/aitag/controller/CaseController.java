package com.aitag.controller;

import com.aitag.dto.CaseDto;
import com.aitag.service.CaseService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/cases")
public class CaseController {

    private final CaseService caseService;

    public CaseController(CaseService caseService) {
        this.caseService = caseService;
    }

    @GetMapping
    public ResponseEntity<?> listCases(
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) String audience) {
        List<CaseDto> cases = caseService.searchCases(keyword, audience);
        return ResponseEntity.ok(Map.of("cases", cases));
    }

    @GetMapping("/{id}")
    public ResponseEntity<?> getCase(@PathVariable Long id) {
        CaseDto c = caseService.getCaseDetail(id);
        if (c == null) {
            return ResponseEntity.status(404).body(Map.of("error", "Case not found"));
        }
        return ResponseEntity.ok(c);
    }
}
