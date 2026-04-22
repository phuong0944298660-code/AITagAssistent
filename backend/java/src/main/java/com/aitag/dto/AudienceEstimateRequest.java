package com.aitag.dto;

import jakarta.validation.constraints.NotBlank;
import java.util.List;

public class AudienceEstimateRequest {

    @NotBlank
    private String audience;

    private List<TagCondition> tags;

    public static class TagCondition {
        private String tagName;
        private String field;
        private String operator;
        private String value;

        public String getTagName() { return tagName; }
        public void setTagName(String tagName) { this.tagName = tagName; }
        public String getField() { return field; }
        public void setField(String field) { this.field = field; }
        public String getOperator() { return operator; }
        public void setOperator(String operator) { this.operator = operator; }
        public String getValue() { return value; }
        public void setValue(String value) { this.value = value; }
    }

    public String getAudience() { return audience; }
    public void setAudience(String audience) { this.audience = audience; }
    public List<TagCondition> getTags() { return tags; }
    public void setTags(List<TagCondition> tags) { this.tags = tags; }
}
