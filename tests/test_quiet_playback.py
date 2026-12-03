from html.parser import HTMLParser
from pathlib import Path

from ytaccess.config import Config
from ytaccess.controller import AppController, InlineExecutor
from ytaccess.demo_backend import DemoBackend
from ytaccess.models import PlayerState
from ytaccess.speech import Announcer
from ytaccess.ui.base import NullView


class StatusParser(HTMLParser):
    status = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id') == 'status':
            self.status = attrs


def test_player_status_is_not_an_accessibility_live_region():
    parser = StatusParser()
    parser.feed((Path(__file__).resolve().parents[1] / 'src/ytaccess/resources/player.html').read_text())
    assert parser.status is not None
    assert parser.status.get('aria-hidden') == 'true'
    assert parser.status.get('aria-live') in (None, 'off')


def test_periodic_progress_updates_are_silent_but_l_key_announces_position():
    config = Config(speech_mode='off')
    view = NullView()
    controller = AppController(config, DemoBackend(), view, Announcer(config), executor=InlineExecutor())
    for second in range(1, 10):
        controller.set_player_state(PlayerState(title='테스트 영상', current_time=second, duration=100))
    assert view.announcements == []
    assert '0:09' in view.player_status
    view.state = PlayerState(title='테스트 영상', current_time=9, duration=100)
    assert controller.handle_player_key('time')
    assert len(view.announcements) == 1
    assert '9초' in view.announcements[0]
