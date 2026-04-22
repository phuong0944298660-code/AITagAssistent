package com.aitag.entity;

import jakarta.persistence.*;

@Entity
@Table(name = "case_tag_relation")
public class CaseTagRelation {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "case_id", nullable = false)
    private MarketingCase marketingCase;

    @Column(name = "tag_name", nullable = false, length = 200)
    private String tagName;

    @Column(name = "tag_condition", length = 500)
    private String tagCondition;

    // Getters and Setters
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public MarketingCase getMarketingCase() { return marketingCase; }
    public void setMarketingCase(MarketingCase marketingCase) { this.marketingCase = marketingCase; }

    public String getTagName() { return tagName; }
    public void setTagName(String tagName) { this.tagName = tagName; }

    public String getTagCondition() { return tagCondition; }
    public void setTagCondition(String tagCondition) { this.tagCondition = tagCondition; }
}
