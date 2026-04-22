package com.aitag.repository;

import com.aitag.entity.MarketingCase;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface MarketingCaseRepository extends JpaRepository<MarketingCase, Long> {

    @Query("SELECT c FROM MarketingCase c WHERE " +
           "(:keyword IS NULL OR c.caseName LIKE %:keyword%) AND " +
           "(:audience IS NULL OR c.targetAudience = :audience)")
    List<MarketingCase> search(@Param("keyword") String keyword,
                               @Param("audience") String audience);

    List<MarketingCase> findByTargetAudience(String targetAudience);
}
