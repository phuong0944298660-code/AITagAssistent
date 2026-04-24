import pytest
from app.orchestrator import _build_roaming_filter


class TestBuildRoamingFilter:
    """Unit tests for _build_roaming_filter helper."""

    def test_roaming_keyword(self):
        assert _build_roaming_filter("漫游") == {"is_roaming": "true"}
        assert _build_roaming_filter("预付费漫游标签") == {"is_roaming": "true"}
        assert _build_roaming_filter("有哪些漫游相关的") == {"is_roaming": "true"}

    def test_location_keyword_zhu(self):
        assert _build_roaming_filter("驻留") == {"is_roaming": "false"}
        assert _build_roaming_filter("位置驻留") == {"is_roaming": "false"}

    def test_location_keyword_dou(self):
        assert _build_roaming_filter("逗留") == {"is_roaming": "false"}
        assert _build_roaming_filter("区域逗留天数") == {"is_roaming": "false"}

    def test_neutral_keyword(self):
        assert _build_roaming_filter("投诉") == {}
        assert _build_roaming_filter("ARPU") == {}
        assert _build_roaming_filter("5G") == {}

    def test_empty_and_none(self):
        assert _build_roaming_filter("") == {}
        assert _build_roaming_filter(None) == {}

    def test_roaming_takes_precedence(self):
        """If both roaming and location keywords appear, roaming wins (first match)."""
        assert _build_roaming_filter("漫游驻留") == {"is_roaming": "true"}
