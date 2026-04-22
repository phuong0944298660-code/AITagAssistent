package com.aitag.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "marketing_case")
public class MarketingCase {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "case_name", nullable = false, length = 200)
    private String caseName;

    @Column(name = "case_desc", columnDefinition = "TEXT")
    private String caseDesc;

    @Column(name = "target_audience", length = 50)
    private String targetAudience;

    @Column(name = "marketing_goal", length = 200)
    private String marketingGoal;

    @Column(name = "execution_date")
    private LocalDate executionDate;

    @Column(name = "channel", length = 100)
    private String channel;

    @Column(name = "conversion_rate", precision = 5, scale = 2)
    private BigDecimal conversionRate;

    @Column(name = "created_at")
    private LocalDateTime createdAt;

    @OneToMany(mappedBy = "marketingCase", cascade = CascadeType.ALL, fetch = FetchType.LAZY)
    private List<CaseTagRelation> tags = new ArrayList<>();

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
    }

    // Getters and Setters
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getCaseName() { return caseName; }
    public void setCaseName(String caseName) { this.caseName = caseName; }

    public String getCaseDesc() { return caseDesc; }
    public void setCaseDesc(String caseDesc) { this.caseDesc = caseDesc; }

    public String getTargetAudience() { return targetAudience; }
    public void setTargetAudience(String targetAudience) { this.targetAudience = targetAudience; }

    public String getMarketingGoal() { return marketingGoal; }
    public void setMarketingGoal(String marketingGoal) { this.marketingGoal = marketingGoal; }

    public LocalDate getExecutionDate() { return executionDate; }
    public void setExecutionDate(LocalDate executionDate) { this.executionDate = executionDate; }

    public String getChannel() { return channel; }
    public void setChannel(String channel) { this.channel = channel; }

    public BigDecimal getConversionRate() { return conversionRate; }
    public void setConversionRate(BigDecimal conversionRate) { this.conversionRate = conversionRate; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }

    public List<CaseTagRelation> getTags() { return tags; }
    public void setTags(List<CaseTagRelation> tags) { this.tags = tags; }
}
