from ytaccess.config import Config
from ytaccess.controller import AppController, InlineExecutor
from ytaccess.demo_backend import DemoBackend
from ytaccess.models import BackendError
from ytaccess.speech import Announcer
from ytaccess.ui.base import NullView


def build(engine='ytplayer'):
    config=Config(speech_mode='off', player_engine=engine)
    view=NullView()
    backend=DemoBackend()
    controller=AppController(config,backend,view,Announcer(config),executor=InlineExecutor())
    controller.start()
    return controller,view


def test_direct_video_missing_tries_audio_before_embedded():
    controller,view=build('adfree')
    controller.backend.resolve_audio=lambda video:'https://example.test/audio.m4a'
    controller.play(0)
    assert view.player_opened == [(view.rows[0].id,'adfree','https://example.test/audio.m4a')]
    assert any('음성 전용' in text for text in view.announcements)


def test_if_neither_direct_video_nor_audio_is_available_embedded_is_attempted_once():
    controller,view=build('adfree')
    def fail(video): raise BackendError('no audio')
    controller.backend.resolve_audio=fail
    controller.play(0)
    assert view.player_opened == [(view.rows[0].id,'ytplayer',None)]
    controller.player_event('unplayable')
    assert len(view.player_opened)==1
    assert '유튜브에서' in view.announcements[-1]


def test_embedded_autoplay_blocked_requests_user_action_without_audio_fallback():
    controller,view=build()
    controller.backend.resolve_audio=lambda video:'https://example.test/audio.m4a'
    controller.play(0)
    controller.player_event('autoplay_blocked')
    assert len(view.player_opened) == 1
    assert '스페이스바' in view.announcements[-1]
    assert not controller._audio_fallback_started


def test_direct_autoplay_blocked_still_tries_audio():
    controller,view=build('adfree')
    controller.backend.resolve_stream=lambda video:'https://example.test/video.mp4'
    controller.backend.resolve_audio=lambda video:'https://example.test/audio.m4a'
    controller.play(0)
    controller.player_event('autoplay_blocked')
    assert view.player_opened[-1][1:] == ('adfree','https://example.test/audio.m4a')


def test_explicit_audio_for_selected_and_current_video():
    controller, view = build()
    controller.backend.resolve_audio=lambda video:'https://example.test/audio.m4a'
    controller.play_audio(0)
    assert view.player_opened[-1] == (view.rows[0].id, 'adfree', 'https://example.test/audio.m4a')
    assert controller._audio_fallback_started
    controller.play(1)
    controller.play_audio(current=True)
    assert view.player_opened[-1] == (view.rows[1].id, 'adfree', 'https://example.test/audio.m4a')


def test_failed_user_gesture_attempts_audio_once():
    controller, view = build()
    controller.backend.resolve_audio=lambda video:'https://example.test/audio.m4a'
    controller.play(0)
    controller.player_event('user_start_failed')
    assert view.player_opened[-1][1:] == ('adfree', 'https://example.test/audio.m4a')
    count=len(view.player_opened)
    controller.player_event('user_start_failed')
    assert len(view.player_opened)==count


def test_explicit_audio_failure_never_opens_video_even_with_direct_engine():
    controller, view=build('adfree')
    def fail(video): raise BackendError('unavailable')
    controller.backend.resolve_audio=fail
    controller.play_audio(0)
    assert not view.player_opened
    assert '자동 전환하지 않습니다' in view.announcements[-1]
