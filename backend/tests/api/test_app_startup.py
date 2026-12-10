"""T1.1 — Uygulama başlatma ve yapılandırma bağlantısı."""

from pathlib import Path

import pytest

from app.config import ConfigError, Settings, get_settings
from app.enums import Platform
from app.main import create_app
from tests.conftest import make_settings


@pytest.mark.req("C-05")
def test_app_exposes_settings_and_platform_profiles(settings: Settings) -> None:
    app = create_app(settings)
    assert app.state.settings is settings
    assert app.state.platform_profiles[Platform.TIKTOK].max_duration_s == 180


@pytest.mark.req("C-02")
def test_app_does_not_start_without_required_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Geliştiricinin gerçek .env dosyası okunmasın
    monkeypatch.setitem(Settings.model_config, "env_file", tmp_path / "yok.env")
    get_settings.cache_clear()
    try:
        with pytest.raises(ConfigError, match="SECRET_KEY"):
            create_app()
    finally:
        get_settings.cache_clear()


@pytest.mark.req("C-05")
def test_app_does_not_start_with_broken_platform_profiles(tmp_path: Path) -> None:
    broken = tmp_path / "p.yaml"
    broken.write_text("TIKTOK: {}\n")
    with pytest.raises(ConfigError, match="Platform profilleri hatalı"):
        create_app(make_settings(tmp_path, platform_profiles_path=broken))
