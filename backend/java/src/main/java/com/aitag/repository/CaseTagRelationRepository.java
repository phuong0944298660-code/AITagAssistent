package com.aitag.repository;

import com.aitag.entity.CaseTagRelation;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface CaseTagRelationRepository extends JpaRepository<CaseTagRelation, Long> {
    List<CaseTagRelation> findByMarketingCaseId(Long caseId);
}
