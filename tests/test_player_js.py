"""재생 창 player.js 동작 검사 (Node.js가 있을 때만 실행)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

CHECK = Path(__file__).resolve().parent / "player_js_check.js"


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js가 없어 건너뜁니다")
def test_player_js_playback_rate() -> None:
    result = subprocess.run(
        ["node", str(CHECK)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "NO_ERROR" in result.stdout


def test_seek_coalescing_js():
    import subprocess
    import shutil
    from pathlib import Path
    import pytest
    if not shutil.which('node'):
        pytest.skip('node unavailable')
    script = Path(__file__).with_name('seek_js_check.js')
    subprocess.run(['node', str(script)], check=True, timeout=10)


def test_user_start_timeout():
    if not shutil.which('node'):
        pytest.skip('node unavailable')
    subprocess.run(['node', str(Path(__file__).with_name('user_start_js_check.js'))], check=True, timeout=10)
