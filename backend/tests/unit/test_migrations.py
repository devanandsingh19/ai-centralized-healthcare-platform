"""Unit tests for Alembic migration configuration and environment."""

import os

from alembic.config import Config
from alembic.script import ScriptDirectory

from app.database.base import Base


def test_alembic_config_script_location():
    """Verify alembic.ini points to app/migrations."""
    ini_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../alembic.ini"))
    assert os.path.exists(ini_path)

    config = Config(ini_path)
    script_loc = config.get_main_option("script_location")
    assert script_loc == "app/migrations"


def test_alembic_target_metadata():
    """Verify target_metadata in env.py references Base.metadata."""
    from app.migrations.env import target_metadata

    assert target_metadata is Base.metadata


def test_alembic_initial_revision_exists():
    """Verify initial 0001_initial_schema revision script exists in Alembic history."""
    ini_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../alembic.ini"))
    config = Config(ini_path)
    script_dir = ScriptDirectory.from_config(config)

    revisions = list(script_dir.walk_revisions())
    assert len(revisions) >= 1

    head_rev = script_dir.get_current_head()
    assert head_rev == "0001_initial_schema"
