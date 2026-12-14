"""Load and validate YAML config files."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from givememynews.config.models import AppConfig


class ConfigError(Exception):
    """Config could not be read or did not match the schema."""


def load_config(path: Path | str) -> AppConfig:
    """Load ``path`` as YAML and validate it as an ``AppConfig``.

    Raises:
        ConfigError: Missing file, unreadable file, invalid YAML, or schema
            validation failure. Messages name the path and the concrete problem.
    """
    config_path = Path(path)

    if not config_path.is_file():
        raise ConfigError(f"config file not found: {config_path}")

    try:
        raw = config_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"could not read config file: {config_path}: {exc}") from exc

    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {config_path}: {exc}") from exc

    if data is None:
        raise ConfigError(f"config file is empty: {config_path}")

    if not isinstance(data, dict):
        raise ConfigError(
            f"config root must be a mapping, got {type(data).__name__}: {config_path}"
        )

    try:
        return AppConfig.model_validate(data)
    except ValidationError as exc:
        raise ConfigError(_format_validation_error(config_path, exc)) from exc


def _format_validation_error(config_path: Path, exc: ValidationError) -> str:
    lines = [f"invalid config in {config_path}:"]
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"]) or "<root>"
        lines.append(f"  - {location}: {error['msg']}")
    return "\n".join(lines)
