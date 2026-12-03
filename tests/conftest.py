"""테스트가 실제 사용자의 ytaccess 설정을 변경하지 않도록 격리한다."""
import pytest
import ytaccess.config as config_module


@pytest.fixture(autouse=True)
def isolate_ytaccess_config(monkeypatch, tmp_path):
    monkeypatch.setattr(config_module, 'default_config_path', lambda: tmp_path / 'settings.json')
