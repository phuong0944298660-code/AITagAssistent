package com.aitag.dto;

public class RecommendRequestDto {
    private String audience;
    private String goal;
    private String category;

    public String getAudience() { return audience; }
    public void setAudience(String audience) { this.audience = audience; }
    public String getGoal() { return goal; }
    public void setGoal(String goal) { this.goal = goal; }
    public String getCategory() { return category; }
    public void setCategory(String category) { this.category = category; }
}
