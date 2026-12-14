"""Tests for the YAML config loader."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from givememynews.config import AppConfig, ConfigError, load_config

EXAMPLE_CONFIG = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "givememynews"
    / "config"
    / "config.example.yaml"
)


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


def _write_yaml(path: Path, data: object) -> Path:
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def test_load_example_config() -> None:
    config = load_config(EXAMPLE_CONFIG)

    assert isinstance(config, AppConfig)
    assert config.user.timezone == "Asia/Tokyo"
    assert len(config.topics) == 1
    assert len(config.sources) == 3
    assert config.ai.provider == "anthropic"


def test_load_valid_config_from_temp_file(tmp_path: Path) -> None:
    path = _write_yaml(tmp_path / "config.yaml", _valid_config_dict())

    config = load_config(path)

    assert config.delivery.email == "me@example.com"
    assert config.search.max_queries_per_run == 30


def test_missing_file_raises_clear_error(tmp_path: Path) -> None:
    path = tmp_path / "missing.yaml"

    with pytest.raises(ConfigError, match="config file not found") as exc_info:
        load_config(path)

    assert str(path) in str(exc_info.value)


def test_invalid_yaml_raises_clear_error(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text("user: [\n  - broken", encoding="utf-8")

    with pytest.raises(ConfigError, match="invalid YAML") as exc_info:
        load_config(path)

    assert str(path) in str(exc_info.value)


def test_empty_file_raises_clear_error(tmp_path: Path) -> None:
    path = tmp_path / "empty.yaml"
    path.write_text("", encoding="utf-8")

    with pytest.raises(ConfigError, match="config file is empty") as exc_info:
        load_config(path)

    assert str(path) in str(exc_info.value)


def test_non_mapping_root_raises_clear_error(tmp_path: Path) -> None:
    path = _write_yaml(tmp_path / "list.yaml", ["not", "a", "mapping"])

    with pytest.raises(ConfigError, match="config root must be a mapping") as exc_info:
        load_config(path)

    assert str(path) in str(exc_info.value)


@pytest.mark.parametrize(
    ("patch", "expected_fragment"),
    [
        ({"user": {"timezone": "Not/AZone"}}, "user.timezone"),
        (
            {
                "delivery": {
                    "frequency": "weekly",
                    "times": ["07:00"],
                    "email": "me@example.com",
                }
            },
            "delivery.frequency",
        ),
        ({"topics": []}, "topics"),
        ({"ai": {"provider": "openai", "article_summary_length": 150}}, "ai.provider"),
    ],
    ids=["bad_timezone", "bad_frequency", "empty_topics", "bad_ai_provider"],
)
def test_invalid_schema_raises_clear_error(
    tmp_path: Path,
    patch: dict,
    expected_fragment: str,
) -> None:
    data = _valid_config_dict()
    data.update(patch)
    path = _write_yaml(tmp_path / "invalid.yaml", data)

    with pytest.raises(ConfigError, match="invalid config") as exc_info:
        load_config(path)

    message = str(exc_info.value)
    assert str(path) in message
    assert expected_fragment in message
