package com.aitag.dto;

import java.math.BigDecimal;

public class AudienceEstimateResponse {
    private Integer totalUsers;
    private BigDecimal coveragePercent;
    private String estimateSql;
    private boolean fromMock;

    public AudienceEstimateResponse() {}

    public AudienceEstimateResponse(Integer totalUsers, BigDecimal coveragePercent, String estimateSql, boolean fromMock) {
        this.totalUsers = totalUsers;
        this.coveragePercent = coveragePercent;
        this.estimateSql = estimateSql;
        this.fromMock = fromMock;
    }

    public Integer getTotalUsers() { return totalUsers; }
    public void setTotalUsers(Integer totalUsers) { this.totalUsers = totalUsers; }
    public BigDecimal getCoveragePercent() { return coveragePercent; }
    public void setCoveragePercent(BigDecimal coveragePercent) { this.coveragePercent = coveragePercent; }
    public String getEstimateSql() { return estimateSql; }
    public void setEstimateSql(String estimateSql) { this.estimateSql = estimateSql; }
    public boolean isFromMock() { return fromMock; }
    public void setFromMock(boolean fromMock) { this.fromMock = fromMock; }
}
