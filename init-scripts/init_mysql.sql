-- DMP Tag Assistant Demo Database Init Script
-- Run against aitag_demo database on 192.168.5.184

-- Use database
USE aitag_demo;

-- ============================================
-- Table: marketing_case
-- ============================================
CREATE TABLE IF NOT EXISTS marketing_case (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    case_name VARCHAR(200) NOT NULL COMMENT '案例名称',
    case_desc TEXT COMMENT '案例描述',
    target_audience VARCHAR(50) COMMENT '目标客群：后付费/预付费/家宽',
    marketing_goal VARCHAR(200) COMMENT '营销目标',
    execution_date DATE COMMENT '执行日期',
    channel VARCHAR(100) COMMENT '营销渠道',
    conversion_rate DECIMAL(5,2) COMMENT '转化率%',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='营销案例表';

-- ============================================
-- Table: case_tag_relation
-- ============================================
CREATE TABLE IF NOT EXISTS case_tag_relation (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    case_id BIGINT NOT NULL,
    tag_name VARCHAR(200) NOT NULL COMMENT '标签名称',
    tag_condition VARCHAR(500) COMMENT '筛选条件，如">=3"',
    FOREIGN KEY (case_id) REFERENCES marketing_case(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='案例-标签关联表';

-- ============================================
-- Table: audience_estimate_mock
-- ============================================
CREATE TABLE IF NOT EXISTS audience_estimate_mock (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    tag_signature VARCHAR(500) NOT NULL COMMENT '标签组合签名（MD5）',
    total_users INT COMMENT '估算人数',
    coverage_percent DECIMAL(5,2) COMMENT '覆盖占比%',
    estimate_sql TEXT COMMENT '对应SQL（展示用）',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_signature (tag_signature)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='人群估算Mock数据表';

-- ============================================
-- Table: chat_conversation_log
-- ============================================
CREATE TABLE IF NOT EXISTS chat_conversation_log (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    session_id VARCHAR(100) NOT NULL COMMENT '前端会话ID',
    user_text TEXT NOT NULL COMMENT '用户输入',
    history_text MEDIUMTEXT COMMENT '前端传入的历史上下文',
    assistant_response MEDIUMTEXT COMMENT '助手响应正文',
    response_type VARCHAR(50) COMMENT '响应类型，如 clarify/recommend/tag_list',
    intent VARCHAR(50) COMMENT '识别意图',
    slots_json JSON COMMENT '槽位JSON',
    request_at DATETIME NOT NULL COMMENT '请求时间',
    response_at DATETIME COMMENT '响应时间',
    success TINYINT(1) NOT NULL COMMENT '是否成功',
    error_message TEXT COMMENT '失败原因',
    latency_ms BIGINT COMMENT '耗时毫秒',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_chat_session_request (session_id, request_at),
    KEY idx_chat_intent_request (intent, request_at),
    KEY idx_chat_success_request (success, request_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='问答助手对话日志表';

-- ============================================
-- Seed data: marketing_case
-- ============================================
INSERT INTO marketing_case (case_name, case_desc, target_audience, marketing_goal, execution_date, channel, conversion_rate) VALUES
('5G套餐升级推广', '针对高ARPU后付费用户推送5G套餐升级优惠，通过短信+APP Push双渠道触达', '后付费', '5G升级', '2024-03-15', '短信+APP', 3.20),
('国际漫游权益包推广', '为近3个月有国际漫游使用记录的用户推荐漫游权益包', '后付费', '增值业务推广', '2024-04-01', '短信', 4.50),
('终端换机营销', '合约到期且终端使用超过24个月的用户推送换机优惠', '后付费', '终端销售', '2024-02-20', '外呼', 2.80),
('账单关怀活动', '近3个月投诉账单问题的用户推送账单解读和自动提醒服务', '后付费', '客户关怀', '2024-05-10', 'APP', 5.10),
('高价值用户保有', '网龄5年以上且近6个月ARPU下降超过20%的用户进行定向维系', '后付费', '用户保有', '2024-01-15', '外呼+短信', 6.30),
('流量溢出包推荐', '近3个月流量溢出次数大于等于2次的用户推荐流量升级包', '后付费', '流量经营', '2024-06-01', '短信', 7.40),
('家庭宽带融合营销', '家宽用户中未办理融合套餐的推荐全家享融合套餐', '家宽', '融合升档', '2024-03-20', '外呼', 4.10),
('预付费沉默用户唤醒', '连续90天无主动通信行为的预付费用户推送充值返券活动', '预付费', '沉默唤醒', '2024-04-15', '短信', 1.80),
('预付费流量包推广', '近7天流量使用超过80%的预付费用户推荐加购流量包', '预付费', '流量包销售', '2024-05-20', 'APP', 8.20),
('家宽提速营销', '100M以下带宽用户推荐免费体验千兆宽带3个月', '家宽', '宽带提速', '2024-02-10', '短信+外呼', 3.60),
('后付费套餐升档', '当前套餐使用率超过90%的用户推荐升档至高一级套餐', '后付费', '套餐升档', '2024-06-15', 'APP', 5.50),
('携号离网预警挽留', '触发携号离网预警模型的用户由专属客服进行挽留', '后付费', '离网挽留', '2024-01-20', '外呼', 12.50),
('预付费充值优惠', '近30天余额低于10元的预付费用户推送充值翻倍券', '预付费', '充值促活', '2024-03-01', '短信', 9.10),
('家宽到期续约', '宽带合约60天内到期的用户推送续约优惠', '家宽', '续约留存', '2024-05-05', '外呼', 15.20),
('5G终端合约营销', '使用4G终端超过18个月的后付费用户推荐5G终端合约计划', '后付费', '终端合约', '2024-04-25', 'APP+外呼', 2.90);

-- ============================================
-- Seed data: case_tag_relation
-- ============================================
INSERT INTO case_tag_relation (case_id, tag_name, tag_condition) VALUES
(1, '近3个月月均ARPU', '>= 150'),
(1, '是否5G用户', '= 否'),
(1, '在网时长', '>= 24个月'),
(2, '近3个月国际漫游使用次数', '>= 1'),
(2, '是否订购国际漫游权益包', '= 否'),
(3, '终端使用时长', '>= 24个月'),
(3, '合约剩余时长', '<= 3个月'),
(4, '近3个月投诉工单数量', '>= 1'),
(4, '投诉类型', '包含"账单"'),
(5, '在网时长', '>= 60个月'),
(5, '近6个月ARPU环比变化', '<= -20%'),
(6, '近3个月流量溢出次数', '>= 2'),
(7, '是否家宽用户', '= 是'),
(7, '是否融合套餐用户', '= 否'),
(8, '连续无主动通信天数', '>= 90'),
(8, '用户类型', '= 预付费'),
(9, '近7天流量使用率', '>= 80%'),
(9, '用户类型', '= 预付费'),
(10, '家宽带宽', '< 100M'),
(11, '当前套餐使用率', '>= 90%'),
(12, '携号离网预警评分', '>= 80'),
(13, '近30天最低余额', '<= 10'),
(13, '用户类型', '= 预付费'),
(14, '宽带合约剩余天数', '<= 60'),
(15, '终端网络类型', '= 4G'),
(15, '终端使用时长', '>= 18个月');

-- ============================================
-- Seed data: audience_estimate_mock
-- ============================================
INSERT INTO audience_estimate_mock (tag_signature, total_users, coverage_percent, estimate_sql) VALUES
('audience=后付费&近3个月月均ARPU.>=.150&是否5G用户.=.否&', 28500, 2.85, 'SELECT COUNT(DISTINCT user_id) AS total_users\nFROM dmp_user_wide_table\nWHERE audience = ''后付费''\n  AND 近3个月月均ARPU >= 150\n  AND 是否5G用户 = 否\n'),
('audience=后付费&近3个月投诉工单数量.>=.3&', 12400, 1.24, 'SELECT COUNT(DISTINCT user_id) AS total_users\nFROM dmp_user_wide_table\nWHERE audience = ''后付费''\n  AND 近3个月投诉工单数量 >= 3\n'),
('audience=预付费&连续无主动通信天数.>=.90&', 45200, 4.52, 'SELECT COUNT(DISTINCT user_id) AS total_users\nFROM dmp_user_wide_table\nWHERE audience = ''预付费''\n  AND 连续无主动通信天数 >= 90\n'),
('audience=家宽&家宽带宽.<.100M&', 18700, 1.87, 'SELECT COUNT(DISTINCT user_id) AS total_users\nFROM dmp_user_wide_table\nWHERE audience = ''家宽''\n  AND 家宽带宽 < 100M\n'),
('audience=后付费&终端网络类型.=.4G&终端使用时长.>=.18个月&', 36100, 3.61, 'SELECT COUNT(DISTINCT user_id) AS total_users\nFROM dmp_user_wide_table\nWHERE audience = ''后付费''\n  AND 终端网络类型 = 4G\n  AND 终端使用时长 >= 18个月\n');
