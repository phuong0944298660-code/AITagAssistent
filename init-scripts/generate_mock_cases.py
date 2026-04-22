#!/usr/bin/env python3
"""
Generate Hong Kong mobile operator marketing cases using REAL tags from Excel.
Uses pymysql to connect to MySQL.
Exports Excel to docs/ for user review.
Usage:
    cd backend/python && source venv/Scripts/activate
    python ../../init-scripts/generate_mock_cases.py
"""

import argparse
import hashlib
import random
import os
import sys
from datetime import date, timedelta

import pandas as pd
import pymysql

# Path to the tag Excel
EXCEL_PATH = os.path.join(
    os.path.dirname(__file__), '..', 'docs',
    'DMP标签宽表_20250724_全量标签_在线标签(临时).xlsx'
)


def load_tags_by_audience():
    """Load real tags from Excel, grouped by audience (标签中类)."""
    df = pd.read_excel(EXCEL_PATH)
    df = df[df['标签名称'].notna()].copy()

    tags_by_audience = {}
    for audience in df['标签中类'].dropna().unique():
        sub = df[df['标签中类'] == audience]
        tags = []
        for _, row in sub.iterrows():
            tags.append({
                'tag_name': str(row['标签名称']).strip(),
                'audience': audience,
                'category': str(row.get('客户领域分类', '')).strip(),
                'sub_category': str(row.get('客户领域二级分类', '')).strip(),
                'field': str(row.get('字段', '')).strip(),
                'meaning': str(row.get('业务含义', '')).strip(),
                'scenario': str(row.get('适用场景', '')).strip(),
            })
        tags_by_audience[audience] = tags
    return tags_by_audience


def pick_tags(tags_by_audience, audience, count=5, category_hint=None):
    """Pick random real tags from audience, optionally filtered by category hint."""
    pool = tags_by_audience.get(audience, [])
    if category_hint:
        filtered = [t for t in pool
                    if category_hint in t['category'] or category_hint in t['sub_category']]
        if len(filtered) >= count:
            pool = filtered
    if len(pool) <= count:
        return pool
    return random.sample(pool, count)


def build_case_definitions(tags_by_audience):
    """Define 18 HK mobile operator marketing cases with real tag relations."""
    cases = []
    case_id = 0

    # ========== 后付费 (8 cases) ==========
    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '5G网络升级推广 - 高用量后付费用户',
        'case_desc': '针对近三个月月均数据用量较高的后付费用户，推送5G网络升级优惠计划，提供首年7折月费及额外数据包，提升用户ARPU及5G渗透率。',
        'target_audience': '后付费',
        'marketing_goal': '提升5G渗透率及ARPU',
        'execution_date': date(2024, 3, 15),
        'channel': 'App Push + 短信 + 门店',
        'conversion_rate': 18.5,
        'tags': pick_tags(tags_by_audience, '后付费', 5, '业务用量')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '国际漫游商旅套餐推广',
        'case_desc': '识别近半年有国际漫游使用记录或频繁出境的后付费用户，推荐环球商旅数据包，覆盖亚洲及欧美主要城市。',
        'target_audience': '后付费',
        'marketing_goal': '提升国际漫游收入及用户粘性',
        'execution_date': date(2024, 5, 20),
        'channel': '客服外呼 + 电邮',
        'conversion_rate': 12.3,
        'tags': pick_tags(tags_by_audience, '后付费', 5, '漫游')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '合约到期用户续约挽留计划',
        'case_desc': '针对未来60天内合约到期的后付费用户，提前推送续约优惠：承诺继续使用24个月可获额外数据及优先换机权益。',
        'target_audience': '后付费',
        'marketing_goal': '降低合约到期流失率',
        'execution_date': date(2024, 6, 1),
        'channel': 'App Push + 客服外呼',
        'conversion_rate': 42.0,
        'tags': pick_tags(tags_by_audience, '后付费', 5, '合约')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '高端用户关怀 - 投诉修复专项',
        'case_desc': '筛选近3个月内有投诉记录的后付费高价值用户，由专属客户经理跟进，赠送账单减免及网络优化服务。',
        'target_audience': '后付费',
        'marketing_goal': '修复高价值用户满意度，降低离网风险',
        'execution_date': date(2024, 7, 10),
        'channel': '客户经理 + 电邮',
        'conversion_rate': 65.0,
        'tags': pick_tags(tags_by_audience, '后付费', 6, '投诉')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '家庭宽带融合套餐升级',
        'case_desc': '针对已使用家庭宽带但尚未办理融合套餐的后付费用户，推广家居全享计划，手机月费加宽带组合优惠。',
        'target_audience': '后付费',
        'marketing_goal': '提升融合套餐渗透率',
        'execution_date': date(2024, 8, 5),
        'channel': '短信 + 门店 + App',
        'conversion_rate': 15.8,
        'tags': pick_tags(tags_by_audience, '后付费', 5, '家宽')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '旗舰手机换机优惠',
        'case_desc': '锁定使用旧机型的后付费用户，推送新机换机计划：合约加旧机折价，月供优惠。',
        'target_audience': '后付费',
        'marketing_goal': '提升终端合约绑定率',
        'execution_date': date(2024, 9, 20),
        'channel': 'App + 门店 + 社交媒体广告',
        'conversion_rate': 22.4,
        'tags': pick_tags(tags_by_audience, '后付费', 5, '终端')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '5G电竞数据包 - 年轻用户推广',
        'case_desc': '识别偏好游戏视频应用的高流量后付费年轻用户，推出低延迟网络保障及游戏专属流量包。',
        'target_audience': '后付费',
        'marketing_goal': '吸引年轻用户，提升数据用量',
        'execution_date': date(2024, 10, 1),
        'channel': '社交媒体 + KOL合作 + App',
        'conversion_rate': 28.6,
        'tags': pick_tags(tags_by_audience, '后付费', 5, '上网偏好')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '年末账单回馈 - 忠诚用户奖励',
        'case_desc': '针对在网时间长且无欠费记录的后付费用户，推出年末Loyalty Reward，免费升级月费计划或赠送礼券。',
        'target_audience': '后付费',
        'marketing_goal': '提升忠诚用户粘性及口碑传播',
        'execution_date': date(2024, 11, 15),
        'channel': '短信 + App + 电邮',
        'conversion_rate': 55.2,
        'tags': pick_tags(tags_by_audience, '后付费', 5, '在网')
    })

    # ========== 预付费 (6 cases) ==========
    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '预付费流量包限时加购',
        'case_desc': '识别数据余量低的预付费用户，推送限时加购流量包，有效期30天。',
        'target_audience': '预付费',
        'marketing_goal': '提升预付费用户数据消费',
        'execution_date': date(2024, 4, 10),
        'channel': 'USSD + 短信 + App',
        'conversion_rate': 31.5,
        'tags': pick_tags(tags_by_audience, '预付费', 5, '流量')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '预付费转后付费升档优惠',
        'case_desc': '针对月均充值较高且连续使用多月以上的预付费用户，推出转后付费享折扣计划，赠送额外数据。',
        'target_audience': '预付费',
        'marketing_goal': '提升预付费向后付费转化',
        'execution_date': date(2024, 5, 5),
        'channel': '客服外呼 + App + 门店',
        'conversion_rate': 14.2,
        'tags': pick_tags(tags_by_audience, '预付费', 5, '充值')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '沉默用户唤醒 - 关怀活动',
        'case_desc': '识别连续多天无通话短信数据使用的预付费用户，发送关怀短信并赠送话费券及体验包。',
        'target_audience': '预付费',
        'marketing_goal': '降低沉默用户流失',
        'execution_date': date(2024, 6, 20),
        'channel': '短信 + App Push',
        'conversion_rate': 8.7,
        'tags': pick_tags(tags_by_audience, '预付费', 5, '沉默')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '学生专属 - 校园数据无限包',
        'case_desc': '针对学生身份的预付费用户，推出校园无限计划，享本地无限数据及通话优惠。',
        'target_audience': '预付费',
        'marketing_goal': '抢占学生市场份额',
        'execution_date': date(2024, 8, 25),
        'channel': '校园推广 + 社交媒体 + App',
        'conversion_rate': 35.0,
        'tags': pick_tags(tags_by_audience, '预付费', 5, '学生')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '节日充值双倍送 - 春节活动',
        'case_desc': '春节期间预付费用户单次充值满额即送等额数据流量，鼓励节前大额充值。',
        'target_audience': '预付费',
        'marketing_goal': '提升节日期间预付费充值金额',
        'execution_date': date(2024, 2, 5),
        'channel': '短信 + App + 门店海报',
        'conversion_rate': 45.3,
        'tags': pick_tags(tags_by_audience, '预付费', 4, '充值')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '长者关怀计划 - 语音套餐',
        'case_desc': '针对年长预付费用户，推出长者关爱计划，享无限本地通话及优惠数据，简化账单及优先客服。',
        'target_audience': '预付费',
        'marketing_goal': '提升长者用户满意度及品牌口碑',
        'execution_date': date(2024, 9, 1),
        'channel': '社区中心 + 客服外呼 + 门店',
        'conversion_rate': 28.0,
        'tags': pick_tags(tags_by_audience, '预付费', 5, '长者')
    })

    # ========== 家宽 (4 cases) ==========
    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '光纤宽带提速推广',
        'case_desc': '针对现有低带宽家宽用户，推广光纤提速升级计划，月费加价享双倍速度，赠送新路由器。',
        'target_audience': '家宽',
        'marketing_goal': '提升家宽ARPU及用户粘性',
        'execution_date': date(2024, 4, 20),
        'channel': '客服外呼 + 电邮 + 门店',
        'conversion_rate': 20.5,
        'tags': pick_tags(tags_by_audience, '家宽', 5, '宽带')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '全屋Wi-Fi覆盖优化服务',
        'case_desc': '识别报修过网络覆盖不佳的家宽用户，推荐全屋Mesh Wi-Fi方案，专业团队上门安装。',
        'target_audience': '家宽',
        'marketing_goal': '提升家宽服务满意度',
        'execution_date': date(2024, 7, 1),
        'channel': '客服外呼 + App + 短信',
        'conversion_rate': 25.0,
        'tags': pick_tags(tags_by_audience, '家宽', 5, '网络')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '家宽到期续约 - 融合升级优惠',
        'case_desc': '针对家宽合约即将到期的用户，推出续约加升级手机计划融合优惠。',
        'target_audience': '家宽',
        'marketing_goal': '降低家宽到期流失率',
        'execution_date': date(2024, 8, 15),
        'channel': '电邮 + 短信 + 客服外呼',
        'conversion_rate': 38.0,
        'tags': pick_tags(tags_by_audience, '家宽', 5, '合约')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '4K影视娱乐套餐 - 家庭用户推广',
        'case_desc': '针对使用家宽且有影视OTT应用高流量使用的家庭用户，推出4K影视娱乐包，包含电影频道及数据免流。',
        'target_audience': '家宽',
        'marketing_goal': '提升家宽增值业务收入',
        'execution_date': date(2024, 10, 10),
        'channel': 'App + 电邮 + 门店',
        'conversion_rate': 16.5,
        'tags': pick_tags(tags_by_audience, '家宽', 5, '影视')
    })

    # ========== 携号离网 (2 cases) ==========
    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '携号离网预警用户专项挽留',
        'case_desc': '针对触发携号离网预警模型的用户，由专属客服进行挽留，提供月费减免或额外数据权益。',
        'target_audience': '携号离网',
        'marketing_goal': '降低携号离网率',
        'execution_date': date(2024, 6, 15),
        'channel': '客服外呼 + 短信',
        'conversion_rate': 18.0,
        'tags': pick_tags(tags_by_audience, '携号离网', 5, '离网')
    })

    case_id += 1
    cases.append({
        'id': case_id,
        'case_name': '高价值离网风险用户定向维系',
        'case_desc': '识别高价值但离网风险评分较高的用户，提供专属维系方案及优先服务通道。',
        'target_audience': '携号离网',
        'marketing_goal': '保护高价值用户资产',
        'execution_date': date(2024, 9, 10),
        'channel': '客户经理 + 电邮',
        'conversion_rate': 25.5,
        'tags': pick_tags(tags_by_audience, '携号离网', 5, '风险')
    })

    return cases


def insert_into_mysql(cases, host, port, user, password, database):
    """Insert cases and real tag relations into MySQL."""
    conn = pymysql.connect(
        host=host, port=port, user=user, password=password,
        database=database, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    try:
        with conn.cursor() as cur:
            # Idempotent: clear existing data
            cur.execute("DELETE FROM case_tag_relation")
            cur.execute("DELETE FROM audience_estimate_mock")
            cur.execute("DELETE FROM marketing_case")
            conn.commit()

            case_id_map = {}
            for case in cases:
                cur.execute(
                    """INSERT INTO marketing_case
                    (case_name, case_desc, target_audience, marketing_goal, execution_date, channel, conversion_rate)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (case['case_name'], case['case_desc'], case['target_audience'],
                     case['marketing_goal'], case['execution_date'],
                     case['channel'], case['conversion_rate'])
                )
                case_id_map[case['id']] = cur.lastrowid
            conn.commit()
            print(f"Inserted {len(cases)} marketing cases.")

            total_tags = 0
            for case in cases:
                case_id = case_id_map[case['id']]
                for tag in case['tags']:
                    cur.execute(
                        "INSERT INTO case_tag_relation (case_id, tag_name, tag_condition) VALUES (%s, %s, %s)",
                        (case_id, tag['tag_name'], '')
                    )
                    total_tags += 1
            conn.commit()
            print(f"Inserted {total_tags} case-tag relations with REAL tags.")

            # Insert audience estimate mocks
            ESTIMATE_MOCKS = [
                ("audience=后付费&近3个月月均ARPU.>=.150&是否5G用户.=.否&", 28500, 2.85),
                ("audience=后付费&近3个月投诉工单数量.>=.3&", 12400, 1.24),
                ("audience=预付费&连续无主动通信天数.>=.90&", 45200, 4.52),
                ("audience=家宽&家宽带宽.<.100M&", 18700, 1.87),
                ("audience=后付费&终端网络类型.=.4G&终端使用时长.>=.18个月&", 36100, 3.61),
            ]
            for sig, total, coverage in ESTIMATE_MOCKS:
                sql = build_sql(sig)
                cur.execute(
                    """INSERT INTO audience_estimate_mock
                    (tag_signature, total_users, coverage_percent, estimate_sql)
                    VALUES (%s, %s, %s, %s)""",
                    (sig, total, coverage, sql)
                )
            conn.commit()
            print(f"Inserted {len(ESTIMATE_MOCKS)} audience estimate mocks.")

    finally:
        conn.close()


def build_sql(signature: str) -> str:
    lines = ["SELECT COUNT(DISTINCT user_id) AS total_users", "FROM dmp_user_wide_table"]
    parts = signature.split("&")
    audience_part = parts[0]
    audience = audience_part.split("=")[1]
    lines.append(f"WHERE audience = '{audience}'")
    for part in parts[1:]:
        if not part:
            continue
        tag, op, val = part.split(".")
        lines.append(f"  AND {tag} {op} {val}")
    return "\n".join(lines)


def export_excel(cases, output_path):
    """Export cases to Excel for user review."""
    rows = []
    for case in cases:
        tag_names = "、".join([t['tag_name'] for t in case['tags']])
        tag_categories = "、".join(sorted(set([t['category'] for t in case['tags']])))
        rows.append({
            '案例编号': case['id'],
            '案例名称': case['case_name'],
            '目标客群': case['target_audience'],
            '营销目标': case['marketing_goal'],
            '执行日期': case['execution_date'],
            '营销渠道': case['channel'],
            '转化率(%)': case['conversion_rate'],
            '案例描述': case['case_desc'],
            '关联标签数量': len(case['tags']),
            '关联标签名称': tag_names,
            '标签涉及领域': tag_categories,
        })

    df = pd.DataFrame(rows)
    df.to_excel(output_path, index=False, engine='openpyxl')
    print(f"Excel exported to: {output_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.getenv("MYSQL_HOST", "localhost"))
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--user", default="root")
    parser.add_argument("--password", default=os.getenv("MYSQL_PASSWORD", ""))
    parser.add_argument("--database", default="aitag_demo")
    args = parser.parse_args()

    print("Loading real tags from Excel...")
    tags_by_audience = load_tags_by_audience()
    print(f"Loaded tags for audiences: {list(tags_by_audience.keys())}")
    for k, v in tags_by_audience.items():
        print(f"  {k}: {len(v)} tags")

    print("\nBuilding case definitions with REAL tags...")
    cases = build_case_definitions(tags_by_audience)

    print("\nInserting into MySQL...")
    insert_into_mysql(cases, args.host, args.port, args.user, args.password, args.database)

    output_path = os.path.join(
        os.path.dirname(__file__), '..', 'docs', '营销案例表_验收版.xlsx'
    )
    print("\nExporting Excel review file...")
    export_excel(cases, output_path)

    print("\nDone!")


if __name__ == "__main__":
    main()
