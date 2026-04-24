import pytest
from app.vector_store import _is_roaming_tag, build_documents
import pandas as pd


class TestIsRoamingTag:
    """Unit tests for _is_roaming_tag helper."""

    def test_roaming_tag(self):
        assert _is_roaming_tag("最近1个月漫游日本漫出次数") == "true"
        assert _is_roaming_tag("当月漫游亚洲漫出次数") == "true"
        assert _is_roaming_tag("12个月内有漫游服务收费争议投诉") == "true"

    def test_location_tag(self):
        assert _is_roaming_tag("在娱乐区域的子区域故宫博物館驻留的天数") == "false"
        assert _is_roaming_tag("于工作时间在子区域Sha Tin驻留的天数") == "false"
        assert _is_roaming_tag("在医疗区域的子区域Tung Wah Eastern Hospital(P)驻留的天数") == "false"

    def test_irrelevant_tag(self):
        assert _is_roaming_tag("近3个月ARPU") == ""
        assert _is_roaming_tag("年龄") == ""
        assert _is_roaming_tag("是否5G用户") == ""

    def test_roaming_takes_precedence(self):
        """A tag with '漫游' in name should be true even if it also has other words."""
        assert _is_roaming_tag("漫游驻留") == "true"


class TestBuildDocuments:
    """Integration tests for build_documents with is_roaming metadata."""

    def test_metadata_contains_is_roaming_for_roaming(self):
        df = pd.DataFrame({
            "标签名称": ["最近1个月漫游日本漫出次数"],
            "业务含义": ["test"],
            "适用场景": ["test"],
            "标签中类": ["后付费"],
            "客户领域分类": ["业务用量"],
            "客户领域二级分类": ["漫游用量"],
            "字段": ["roam_jp_cnt"],
            "英文表名": ["t_roaming"],
        })
        docs = build_documents(df)
        assert len(docs) == 1
        assert docs[0].metadata.get("is_roaming") == "true"

    def test_metadata_contains_is_roaming_for_location(self):
        df = pd.DataFrame({
            "标签名称": ["在娱乐区域的子区域故宫博物館驻留的天数"],
            "业务含义": ["test"],
            "适用场景": ["test"],
            "标签中类": ["后付费"],
            "客户领域分类": ["分析评价"],
            "客户领域二级分类": ["位置偏好"],
            "字段": ["loc_museum_days"],
            "英文表名": ["t_location"],
        })
        docs = build_documents(df)
        assert len(docs) == 1
        assert docs[0].metadata.get("is_roaming") == "false"

    def test_metadata_omits_is_roaming_for_irrelevant(self):
        df = pd.DataFrame({
            "标签名称": ["近3个月ARPU"],
            "业务含义": ["test"],
            "适用场景": ["test"],
            "标签中类": ["后付费"],
            "客户领域分类": ["财务状况"],
            "客户领域二级分类": ["账单收入"],
            "字段": ["arpu_3m"],
            "英文表名": ["t_finance"],
        })
        docs = build_documents(df)
        assert len(docs) == 1
        assert "is_roaming" not in docs[0].metadata
