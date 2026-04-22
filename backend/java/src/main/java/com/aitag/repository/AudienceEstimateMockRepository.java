package com.aitag.repository;

import com.aitag.entity.AudienceEstimateMock;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface AudienceEstimateMockRepository extends JpaRepository<AudienceEstimateMock, Long> {
    Optional<AudienceEstimateMock> findByTagSignature(String tagSignature);
}
