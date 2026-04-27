package com.aitag.repository;

import com.aitag.entity.ChatConversationLog;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface ChatConversationLogRepository extends JpaRepository<ChatConversationLog, Long> {
    List<ChatConversationLog> findTop20BySessionIdOrderByRequestAtDesc(String sessionId);
}
