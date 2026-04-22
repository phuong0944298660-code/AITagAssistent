package com.aitag.controller;

import com.aitag.dto.AudienceEstimateRequest;
import com.aitag.dto.AudienceEstimateResponse;
import com.aitag.service.AudienceEstimateService;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/audience")
public class AudienceEstimateController {

    private final AudienceEstimateService estimateService;

    public AudienceEstimateController(AudienceEstimateService estimateService) {
        this.estimateService = estimateService;
    }

    @PostMapping("/estimate")
    public ResponseEntity<?> estimate(@Valid @RequestBody AudienceEstimateRequest request) {
        AudienceEstimateResponse result = estimateService.estimate(request);
        return ResponseEntity.ok(Map.of(
                "totalUsers", result.getTotalUsers(),
                "coveragePercent", result.getCoveragePercent(),
                "estimateSql", result.getEstimateSql(),
                "fromMock", result.isFromMock()
        ));
    }
}
