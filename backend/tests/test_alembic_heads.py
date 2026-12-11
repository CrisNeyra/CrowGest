from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_alembic_tiene_un_solo_head() -> None:
    ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    script = ScriptDirectory.from_config(Config(str(ini)))
    heads = script.get_heads()
    assert len(heads) == 1, f"Alembic debe tener un head, hay {heads}"
    assert heads[0] == "20261210_015"
