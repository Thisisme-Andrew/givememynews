"""Tests for Pydantic config models (dict input; no YAML loader yet)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from givememynews.config import AppConfig


def _valid_config_dict() -> dict:
    return {
        "user": {"timezone": "Asia/Tokyo"},
        "delivery": {
            "frequency": "daily",
            "times": ["07:00"],
            "email": "me@example.com",
        },
        "briefing": {
            "max_articles": 15,
            "summary_length": "medium",
            "group_by_topic": True,
        },
        "topics": [
            {
                "name": "Artificial Intelligence",
                "priority": 1,
                "keywords": ["AI agents", "LLM developments"],
            }
        ],
        "sources": [
            {"name": "Reuters", "enabled": True},
            {"name": "Associated Press", "enabled": True},
            {"name": "BBC", "enabled": False},
        ],
        "search": {
            "lookback_hours": 24,
            "overlap_hours": 3,
            "max_queries_per_topic": 5,
            "max_results_per_query": 20,
            "max_queries_per_run": 30,
        },
        "ai": {
            "provider": "anthropic",
            "article_summary_length": 150,
        },
    }


def test_valid_config_parses() -> None:
    config = AppConfig.model_validate(_valid_config_dict())

    assert config.user.timezone == "Asia/Tokyo"
    assert config.delivery.email == "me@example.com"
    assert config.briefing.max_articles == 15
    assert len(config.topics) == 1
    assert config.topics[0].keywords == ["AI agents", "LLM developments"]
    assert len(config.sources) == 3
    assert config.search.max_queries_per_run == 30
    assert config.ai.provider == "anthropic"


def test_briefing_and_ai_defaults() -> None:
    data = _valid_config_dict()
    del data["briefing"]["summary_length"]
    del data["briefing"]["group_by_topic"]
    del data["ai"]["provider"]

    config = AppConfig.model_validate(data)

    assert config.briefing.summary_length == "medium"
    assert config.briefing.group_by_topic is True
    assert config.ai.provider == "anthropic"


@pytest.mark.parametrize(
    "patch",
    [
        {"user": {"timezone": "Not/AZone"}},
        {
            "delivery": {
                "frequency": "weekly",
                "times": ["07:00"],
                "email": "me@example.com",
            }
        },
        {
            "delivery": {
                "frequency": "daily",
                "times": ["7:00"],
                "email": "me@example.com",
            }
        },
        {
            "delivery": {
                "frequency": "daily",
                "times": ["25:00"],
                "email": "me@example.com",
            }
        },
        {
            "delivery": {
                "frequency": "daily",
                "times": ["07:00"],
                "email": "not-an-email",
            }
        },
        {"delivery": {"frequency": "daily", "times": [], "email": "me@example.com"}},
        {
            "briefing": {
                "max_articles": 0,
                "summary_length": "medium",
                "group_by_topic": True,
            }
        },
        {
            "briefing": {
                "max_articles": 15,
                "summary_length": "huge",
                "group_by_topic": True,
            }
        },
        {"topics": []},
        {
            "topics": [
                {"name": "AI", "priority": 0, "keywords": ["agents"]},
            ]
        },
        {
            "topics": [
                {"name": "AI", "priority": 1, "keywords": ["  "]},
            ]
        },
        {"sources": []},
        {
            "search": {
                "lookback_hours": 0,
                "overlap_hours": 3,
                "max_queries_per_topic": 5,
                "max_results_per_query": 20,
                "max_queries_per_run": 30,
            }
        },
        {
            "search": {
                "lookback_hours": 24,
                "overlap_hours": -1,
                "max_queries_per_topic": 5,
                "max_results_per_query": 20,
                "max_queries_per_run": 30,
            }
        },
        {"ai": {"provider": "openai", "article_summary_length": 150}},
        {"ai": {"provider": "anthropic", "article_summary_length": 0}},
    ],
    ids=[
        "bad_timezone",
        "bad_frequency",
        "unpadded_time",
        "invalid_time",
        "bad_email",
        "empty_times",
        "max_articles_zero",
        "bad_summary_length",
        "empty_topics",
        "priority_zero",
        "blank_keyword",
        "empty_sources",
        "lookback_zero",
        "negative_overlap",
        "bad_ai_provider",
        "summary_length_zero",
    ],
)
def test_invalid_config_rejected(patch: dict) -> None:
    data = _valid_config_dict()
    data.update(patch)

    with pytest.raises(ValidationError):
        AppConfig.model_validate(data)
