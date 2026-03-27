"""Helpers for loading Hermes .env files consistently across entrypoints."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


def _load_dotenv_with_fallback(path: Path, *, override: bool) -> None:
    try:
        load_dotenv(dotenv_path=path, override=override, encoding="utf-8")
    except UnicodeDecodeError:
        load_dotenv(dotenv_path=path, override=override, encoding="latin-1")


def load_hermes_dotenv(
    *,
    hermes_home: str | os.PathLike | None = None,
    project_env: str | os.PathLike | None = None,
) -> list[Path]:
    """Load Hermes environment files with user config taking precedence.

    Behavior:
    - `~/.hermes/.env` overrides stale shell-exported values when present.
    - CWD `.env` overrides `~/.hermes/.env` for per-project configuration.
    - project `.env` (in the hermes-agent source) acts as a dev fallback and
      only fills missing values when a user or CWD env exists.
    - if no user or CWD env exists, the project `.env` also overrides stale shell vars.
    """
    loaded: list[Path] = []

    home_path = Path(hermes_home or os.getenv("HERMES_HOME", Path.home() / ".hermes"))
    user_env = home_path / ".env"
    cwd_env = Path.cwd() / ".env"
    project_env_path = Path(project_env) if project_env else None

    # 1. Global user env (~/.hermes/.env)
    if user_env.exists():
        _load_dotenv_with_fallback(user_env, override=True)
        loaded.append(user_env)

    # 2. Per-project CWD env (./.env)
    if cwd_env.exists() and cwd_env.resolve() not in [p.resolve() for p in loaded]:
        # If CWD is the source tree itself, it remains a dev fallback.
        # Otherwise, CWD .env is treated as a per-project override.
        is_dev_env = (
            project_env_path and cwd_env.resolve() == project_env_path.resolve()
        )
        override = True if not is_dev_env else not loaded
        _load_dotenv_with_fallback(cwd_env, override=override)
        loaded.append(cwd_env)

    # 3. Source-tree dev fallback (.env in hermes-agent root)
    if (
        project_env_path
        and project_env_path.exists()
        and project_env_path.resolve() not in [p.resolve() for p in loaded]
    ):
        _load_dotenv_with_fallback(project_env_path, override=not loaded)
        loaded.append(project_env_path)

    return loaded
