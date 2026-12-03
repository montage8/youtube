from ytaccess.backend import YtDlpBackend
from ytaccess.controller import AppController, InlineExecutor
from ytaccess.config import Config
from ytaccess.demo_backend import DemoBackend
from ytaccess.models import BackendError
from ytaccess.speech import Announcer
from ytaccess.ui.base import NullView


def app(executor=None):
    config = Config()
    config.speech_mode = 'off'
    view = NullView()
    backend = DemoBackend()
    return AppController(config, backend, view, Announcer(config, voiceover_detector=lambda: False),
                         executor=executor or InlineExecutor()), view


def test_youtube_language_is_explicitly_requested():
    backend = YtDlpBackend(ytdlp_module=object())
    assert backend._options()['extractor_args']['youtube']['lang'] == ['ko']
    assert YtDlpBackend(language='ja', ytdlp_module=object())._options()['extractor_args']['youtube']['lang'] == ['ja']


def test_unplayable_retries_as_audio_once():
    controller, view = app()
    controller.start()
    controller.backend.resolve_audio = lambda video: 'https://example.test/audio'
    controller.play(0)
    controller.player_event('unplayable')
    assert view.player_opened[-1] == (view.rows[0].id, 'adfree', 'https://example.test/audio')
    assert any('음성 전용' in a for a in view.announcements)
    n = len(view.player_opened)
    controller.player_event('error', 'no audio')
    assert len(view.player_opened) == n
    assert '유튜브에서' in view.announcements[-1]


def test_audio_error_does_not_reopen_embedded_player():
    controller, view = app()
    controller.start()
    def fail(video):
        raise BackendError('unavailable')
    controller.backend.resolve_audio = fail
    controller.play(0)
    controller.player_event('unplayable')
    assert len(view.player_opened) == 1
    assert '음성도 재생할 수 없습니다' in view.announcements[-1]


class QueuedExecutor:
    def __init__(self): self.queue = []
    def submit(self, fn, *args): self.queue.append((fn, args))
    def run_next(self):
        fn, args = self.queue.pop(0)
        fn(*args)
    def shutdown(self, wait=False): pass


def test_audio_result_after_escape_is_ignored():
    executor = QueuedExecutor()
    controller, view = app(executor)
    controller.start()
    executor.run_next()
    controller.backend.resolve_audio = lambda video: 'https://example.test/audio'
    controller.play(0)
    controller.player_event('unplayable')
    controller.handle_player_key('escape')
    executor.run_next()
    assert len(view.player_opened) == 1


def test_search_jobs_use_their_original_keyword_and_old_result_is_discarded():
    executor = QueuedExecutor()
    controller, view = app(executor)
    queries = []
    fetch = controller.backend.fetch
    def observe(query, mode, start, count):
        queries.append(query)
        return fetch(query, mode, start, count)
    controller.backend.fetch = observe
    controller.search('첫 검색')
    controller.search('두 번째')
    executor.run_next()
    assert queries == ['첫 검색']
    assert view.rows == []
    executor.run_next()
    assert queries == ['첫 검색', '두 번째']
    assert '두 번째' in view.rows[0].title


def test_deferred_search_error_keeps_its_message():
    controller, view = app()
    pending = []
    view.run_on_main = lambda fn: pending.append(fn)
    def fail(*args): raise BackendError('연결 실패 예시')
    controller.backend.fetch = fail
    controller.search('뉴스')
    assert len(pending) == 1
    pending.pop()()
    assert '연결 실패 예시' in view.errors[-1][1]
