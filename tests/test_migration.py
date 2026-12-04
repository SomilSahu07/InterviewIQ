from pathlib import Path

import core
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_migrations_reproduce_schema(tmp_path, monkeypatch):
    engine = create_engine("sqlite:///" + str(tmp_path / "migration.db"))
    monkeypatch.setattr(core, "engine", engine)
    cfg = Config(str(Path(__file__).resolve().parents[1] / "apps/api/alembic.ini"))
    command.upgrade(cfg, "head")
    command.check(cfg)
    command.downgrade(cfg, "base")
    assert not set(core.Base.metadata.tables).intersection(inspect(engine).get_table_names())
    command.upgrade(cfg, "head")
    command.check(cfg)
    engine.dispose()
