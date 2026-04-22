package com.aitag.dto;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;

public class CaseDto {
    private Long id;
    private String caseName;
    private String caseDesc;
    private String targetAudience;
    private String marketingGoal;
    private LocalDate executionDate;
    private String channel;
    private BigDecimal conversionRate;
    private List<TagDto> tags;

    public static class TagDto {
        private String tagName;
        private String tagCondition;

        public TagDto() {}
        public TagDto(String tagName, String tagCondition) {
            this.tagName = tagName;
            this.tagCondition = tagCondition;
        }

        public String getTagName() { return tagName; }
        public void setTagName(String tagName) { this.tagName = tagName; }
        public String getTagCondition() { return tagCondition; }
        public void setTagCondition(String tagCondition) { this.tagCondition = tagCondition; }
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
    public List<TagDto> getTags() { return tags; }
    public void setTags(List<TagDto> tags) { this.tags = tags; }
}
