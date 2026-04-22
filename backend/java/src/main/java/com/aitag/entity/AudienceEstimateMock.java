package com.aitag.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "audience_estimate_mock",
       indexes = @Index(columnList = "tag_signature", unique = true))
public class AudienceEstimateMock {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "tag_signature", nullable = false, length = 500)
    private String tagSignature;

    @Column(name = "total_users")
    private Integer totalUsers;

    @Column(name = "coverage_percent", precision = 5, scale = 2)
    private java.math.BigDecimal coveragePercent;

    @Column(name = "estimate_sql", columnDefinition = "TEXT")
    private String estimateSql;

    @Column(name = "created_at")
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
    }

    // Getters and Setters
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getTagSignature() { return tagSignature; }
    public void setTagSignature(String tagSignature) { this.tagSignature = tagSignature; }

    public Integer getTotalUsers() { return totalUsers; }
    public void setTotalUsers(Integer totalUsers) { this.totalUsers = totalUsers; }

    public java.math.BigDecimal getCoveragePercent() { return coveragePercent; }
    public void setCoveragePercent(java.math.BigDecimal coveragePercent) { this.coveragePercent = coveragePercent; }

    public String getEstimateSql() { return estimateSql; }
    public void setEstimateSql(String estimateSql) { this.estimateSql = estimateSql; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
}
