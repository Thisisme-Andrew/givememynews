"""Pydantic models for the YAML config surface."""

from __future__ import annotations

import re
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field, field_validator

_HH_MM = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserConfig(BaseModel):
    """Recipient preferences that affect scheduling and display."""

    timezone: str

    @field_validator("timezone")
    @classmethod
    def must_be_iana_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"unknown IANA timezone: {value!r}") from exc
        return value


class DeliveryConfig(BaseModel):
    """When and where the digest is sent."""

    frequency: Literal["daily"]
    times: list[str] = Field(min_length=1)
    email: str

    @field_validator("times")
    @classmethod
    def times_must_be_hh_mm(cls, values: list[str]) -> list[str]:
        for value in values:
            if not _HH_MM.fullmatch(value):
                raise ValueError(f"time must be HH:MM (24-hour): {value!r}")
        return values

    @field_validator("email")
    @classmethod
    def email_must_look_valid(cls, value: str) -> str:
        if not _EMAIL.fullmatch(value):
            raise ValueError(f"invalid email address: {value!r}")
        return value


class BriefingConfig(BaseModel):
    """Shape and length of each digest."""

    max_articles: int = Field(ge=1)
    summary_length: Literal["short", "medium", "long"] = "medium"
    group_by_topic: bool = True


class TopicConfig(BaseModel):
    """A search topic and its keywords."""

    name: str = Field(min_length=1)
    priority: int = Field(ge=1)
    keywords: list[str] = Field(min_length=1)

    @field_validator("keywords")
    @classmethod
    def keywords_must_be_nonempty(cls, values: list[str]) -> list[str]:
        for value in values:
            if not value.strip():
                raise ValueError("keywords must be non-empty strings")
        return values


class SourceConfig(BaseModel):
    """An outlet or source name used for filtering and attribution."""

    name: str = Field(min_length=1)
    enabled: bool = True


class SearchConfig(BaseModel):
    """Lookback windows and per-run search budgets."""

    lookback_hours: int = Field(ge=1)
    overlap_hours: int = Field(ge=0)
    max_queries_per_topic: int = Field(ge=1)
    max_results_per_query: int = Field(ge=1)
    max_queries_per_run: int = Field(ge=1)


class AIConfig(BaseModel):
    """LLM provider and summary sizing."""

    provider: Literal["anthropic"] = "anthropic"
    article_summary_length: int = Field(ge=1)


class AppConfig(BaseModel):
    """Root config: user, delivery, briefing, topics, sources, search, AI."""

    user: UserConfig
    delivery: DeliveryConfig
    briefing: BriefingConfig
    topics: list[TopicConfig] = Field(min_length=1)
    sources: list[SourceConfig] = Field(min_length=1)
    search: SearchConfig
    ai: AIConfig
