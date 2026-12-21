"""D-010: tools/dev.sh komut satırındaki değişkenleri .env ile ezmemeli (C-07 test modu)."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

LOADER = Path(__file__).resolve().parents[4] / "tools" / "lib" / "load_env.sh"

BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(BASH is None, reason="bash yok")


def _bash(script: str, env: dict[str, str] | None = None) -> str:
    """Testin kendi yazdığı sabit betiği çalıştırır (dış girdi yok)."""
    assert BASH is not None
    result = subprocess.run(  # noqa: S603 — betik test içinde üretiliyor
        [BASH, "-c", script], env=env, capture_output=True, text=True, check=True
    )
    return result.stdout


def _load(env_text: str, tmp_path: Path, extra_env: dict[str, str], names: list[str]) -> list[str]:
    env_file = tmp_path / ".env"
    env_file.write_text(env_text, encoding="utf-8")
    echo = "; ".join(f'printf "%s\\n" "${{{n}-<yok>}}"' for n in names)
    script = f'source "{LOADER}"; load_env "{env_file}"; {echo}'
    base = {k: v for k, v in os.environ.items() if k not in names}
    return _bash(script, {**base, **extra_env}).splitlines()


@pytest.mark.req("C-07")
def test_command_line_value_wins_over_env_file(tmp_path: Path) -> None:
    out = _load("TEST_MODE=false\n", tmp_path, {"TEST_MODE": "true"}, ["TEST_MODE"])
    assert out == ["true"]


@pytest.mark.req("C-07")
def test_env_file_value_used_when_not_set(tmp_path: Path) -> None:
    text = "# yorum\n\nTEST_MODE=false\nADAPTER_MODE=\"mock\"\nNAME='a b'\nexport X=1\r\n"
    out = _load(text, tmp_path, {}, ["TEST_MODE", "ADAPTER_MODE", "NAME", "X"])
    assert out == ["false", "mock", "a b", "1"]


@pytest.mark.req("C-07")
def test_value_containing_equals_and_hash_is_kept(tmp_path: Path) -> None:
    out = _load("ENCRYPTION_KEY=ab==\nURL=https://x/#y\n", tmp_path, {}, ["ENCRYPTION_KEY", "URL"])
    assert out == ["ab==", "https://x/#y"]


@pytest.mark.req("C-07")
def test_missing_file_is_ignored(tmp_path: Path) -> None:
    script = f'source "{LOADER}"; load_env "{tmp_path}/yok.env"; echo ok'
    assert _bash(script).strip() == "ok"
