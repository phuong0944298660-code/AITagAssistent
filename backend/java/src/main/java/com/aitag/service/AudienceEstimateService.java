package com.aitag.service;

import com.aitag.dto.AudienceEstimateRequest;
import com.aitag.dto.AudienceEstimateResponse;
import com.aitag.entity.AudienceEstimateMock;
import com.aitag.repository.AudienceEstimateMockRepository;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Comparator;
import java.util.Optional;
import java.util.concurrent.ThreadLocalRandom;

@Service
public class AudienceEstimateService {

    private final AudienceEstimateMockRepository mockRepository;

    public AudienceEstimateService(AudienceEstimateMockRepository mockRepository) {
        this.mockRepository = mockRepository;
    }

    public AudienceEstimateResponse estimate(AudienceEstimateRequest request) {
        String signature = buildSignature(request);
        Optional<AudienceEstimateMock> existing = mockRepository.findByTagSignature(signature);

        if (existing.isPresent()) {
            AudienceEstimateMock m = existing.get();
            return new AudienceEstimateResponse(
                    m.getTotalUsers(),
                    m.getCoveragePercent(),
                    m.getEstimateSql(),
                    true
            );
        }

        // Generate mock estimate
        int totalUsers = ThreadLocalRandom.current().nextInt(5000, 50001);
        BigDecimal coverage = BigDecimal.valueOf(totalUsers)
                .multiply(BigDecimal.valueOf(100))
                .divide(BigDecimal.valueOf(1_000_000), 2, RoundingMode.HALF_UP);
        String sql = buildMockSql(request);

        // Save for consistency
        AudienceEstimateMock mock = new AudienceEstimateMock();
        mock.setTagSignature(signature);
        mock.setTotalUsers(totalUsers);
        mock.setCoveragePercent(coverage);
        mock.setEstimateSql(sql);
        mockRepository.save(mock);

        return new AudienceEstimateResponse(totalUsers, coverage, sql, false);
    }

    private String buildSignature(AudienceEstimateRequest request) {
        StringBuilder sb = new StringBuilder();
        sb.append("audience=").append(request.getAudience()).append("&");
        if (request.getTags() != null) {
            request.getTags().stream()
                    .sorted(Comparator.comparing(AudienceEstimateRequest.TagCondition::getTagName))
                    .forEach(t -> sb.append(t.getTagName())
                            .append(".")
                            .append(t.getField())
                            .append(".")
                            .append(t.getOperator())
                            .append(".")
                            .append(t.getValue())
                            .append("&"));
        }
        return md5(sb.toString());
    }

    private String buildMockSql(AudienceEstimateRequest request) {
        StringBuilder sql = new StringBuilder();
        sql.append("SELECT COUNT(DISTINCT user_id) AS total_users\n");
        sql.append("FROM dmp_user_wide_table\n");
        sql.append("WHERE audience = '").append(request.getAudience()).append("'\n");
        if (request.getTags() != null) {
            for (AudienceEstimateRequest.TagCondition t : request.getTags()) {
                String op = t.getOperator();
                String val = t.getValue();
                sql.append("  AND ").append(t.getField()).append(" ");
                if ("BETWEEN".equalsIgnoreCase(op) && val.contains("-")) {
                    String[] parts = val.split("-", 2);
                    sql.append("BETWEEN ").append(parts[0].trim())
                       .append(" AND ").append(parts[1].trim()).append("\n");
                } else {
                    sql.append(op).append(" ").append(val).append("\n");
                }
            }
        }
        return sql.toString();
    }

    private String md5(String input) {
        try {
            MessageDigest md = MessageDigest.getInstance("MD5");
            byte[] digest = md.digest(input.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : digest) {
                sb.append(String.format("%02x", b));
            }
            return sb.toString();
        } catch (NoSuchAlgorithmException e) {
            return input;
        }
    }
}
