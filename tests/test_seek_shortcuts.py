from ytaccess.ui.base import KEY_SEMICOLON, KEY_APOSTROPHE, normalize_key_action, NullView
from ytaccess.config import Config
from ytaccess.controller import AppController, InlineExecutor
from ytaccess.demo_backend import DemoBackend
from ytaccess.speech import Announcer
from ytaccess.models import PlayerState


def test_seek_keycodes_with_and_without_command_even_without_characters():
    for code, normal, long in [(KEY_SEMICOLON, 'seek_back', 'seek_back_long'),
                                (KEY_APOSTROPHE, 'seek_forward', 'seek_forward_long')]:
        assert normalize_key_action('', code, False) == normal
        assert normalize_key_action('', code, True) == long
    assert normalize_key_action('f', 3, True) == 'cmd:f'


def test_long_seek_and_clamped_spoken_position():
    cfg = Config(speech_mode='off')
    view = NullView()
    ctrl = AppController(cfg, DemoBackend(), view, Announcer(cfg), executor=InlineExecutor())
    view.state = PlayerState(current_time=100, duration=200)
    assert ctrl.handle_player_key('seek_back_long')
    assert view.player_calls[-1] == ('seek_relative', -300)
    assert '5분 뒤로' in view.announcements[-1]
    assert ctrl.handle_player_key('seek_forward_long')
    assert view.player_calls[-1] == ('seek_relative', 300)
    assert '3분 20초' in view.announcements[-1]


def test_announcement_target_calculated_before_mutating_shared_state():
    cfg = Config(speech_mode='off')
    view = NullView()
    ctrl = AppController(cfg, DemoBackend(), view, Announcer(cfg), executor=InlineExecutor())
    view.state = PlayerState(current_time=10, duration=200)
    def seek(delta): view.state.current_time += delta
    view.player_seek_relative = seek
    ctrl.handle_player_key('seek_forward')
    assert '15초' in view.announcements[-1]


def test_command_return_and_global_shortcuts_use_physical_keys():
    for code in (36,76):
        assert normalize_key_action('', code, True) == 'cmd:return'
        assert normalize_key_action('\r', code, False) == 'return'
    assert normalize_key_action('ㄹ', 3, True) == 'cmd:f'
    assert normalize_key_action('ㅂ', 12, True) == 'cmd:q'
