package com.aitag.service;

import com.aitag.dto.CaseDto;
import com.aitag.entity.CaseTagRelation;
import com.aitag.entity.MarketingCase;
import com.aitag.repository.CaseTagRelationRepository;
import com.aitag.repository.MarketingCaseRepository;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

@Service
public class CaseService {

    private final MarketingCaseRepository caseRepository;
    private final CaseTagRelationRepository tagRelationRepository;

    public CaseService(MarketingCaseRepository caseRepository,
                       CaseTagRelationRepository tagRelationRepository) {
        this.caseRepository = caseRepository;
        this.tagRelationRepository = tagRelationRepository;
    }

    public List<CaseDto> searchCases(String keyword, String audience) {
        List<MarketingCase> cases = caseRepository.search(
                (keyword == null || keyword.isBlank()) ? null : keyword,
                (audience == null || audience.isBlank()) ? null : audience
        );
        return cases.stream().map(this::toDto).collect(Collectors.toList());
    }

    public CaseDto getCaseDetail(Long id) {
        MarketingCase c = caseRepository.findById(id).orElse(null);
        if (c == null) return null;
        return toDto(c);
    }

    private CaseDto toDto(MarketingCase c) {
        CaseDto dto = new CaseDto();
        dto.setId(c.getId());
        dto.setCaseName(c.getCaseName());
        dto.setCaseDesc(c.getCaseDesc());
        dto.setTargetAudience(c.getTargetAudience());
        dto.setMarketingGoal(c.getMarketingGoal());
        dto.setExecutionDate(c.getExecutionDate());
        dto.setChannel(c.getChannel());
        dto.setConversionRate(c.getConversionRate());

        List<CaseTagRelation> relations = tagRelationRepository.findByMarketingCaseId(c.getId());
        List<CaseDto.TagDto> tags = relations.stream()
                .map(r -> new CaseDto.TagDto(r.getTagName(), r.getTagCondition()))
                .collect(Collectors.toList());
        dto.setTags(tags);
        return dto;
    }
}
