import ast
from pathlib import Path
from types import SimpleNamespace


def method(name):
    tree = ast.parse(Path('src/ytaccess/ui/cocoa_player.py').read_text(encoding='utf8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'CocoaPlayerWindow')
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)
    scope = {'Any': object}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])), '<cocoa_player>', 'exec'), scope)
    return scope[name], scope


def test_user_gesture_uses_native_click_once_then_normal_toggle():
    fn, scope = method('player_toggle')
    clicks, js = [], []
    app = SimpleNamespace(sendEvent_=clicks.append)
    event = SimpleNamespace(mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_=lambda *a: a)
    scope['AppKit'] = SimpleNamespace(NSEventTypeLeftMouseDown=1, NSEventTypeLeftMouseUp=2, NSEvent=event,
                                      NSApplication=SimpleNamespace(sharedApplication=lambda: app))
    scope['time'] = SimpleNamespace(monotonic=lambda: 10)
    web = SimpleNamespace(bounds=lambda: SimpleNamespace(size=SimpleNamespace(width=100,height=80)),
                          convertPoint_toView_=lambda point, _: point)
    v = SimpleNamespace(_waiting_for_start_gesture=True, _webView=web, visible=True,
                        state=SimpleNamespace(engine='ytplayer', current_time=0, playback='paused'),
                        _window=SimpleNamespace(windowNumber=lambda: 123), eval_js=js.append)
    fn(v)
    assert not v._waiting_for_start_gesture and [c[0] for c in clicks] == [1, 2]
    assert clicks[0][1] == (50, 40) and js == ['window.YTACCESS.armUserStartCheck();']
    fn(v)
    assert js == ['window.YTACCESS.armUserStartCheck();', 'window.YTACCESS.toggle();']


def test_blocked_event_only_marks_unstarted_youtube_player():
    fn, _ = method('on_event')
    for engine, seconds, expected in [('ytplayer', 0, True), ('ytplayer', 10, False), ('native', 0, False)]:
        events = []
        v = SimpleNamespace(state=SimpleNamespace(engine=engine, current_time=seconds),
                            _waiting_for_start_gesture=False,
                            controller=SimpleNamespace(player_event=lambda *a:events.append(a)))
        fn(v, 'autoplay_blocked')
        assert v._waiting_for_start_gesture is expected and events == [('autoplay_blocked', '')]


def test_initial_buffering_space_is_a_start_gesture_even_before_timeout():
    fn, scope = method('player_toggle')
    clicks = []
    scope['AppKit'] = SimpleNamespace(
        NSEventTypeLeftMouseDown=1, NSEventTypeLeftMouseUp=2,
        NSEvent=SimpleNamespace(mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_=lambda *a: a),
        NSApplication=SimpleNamespace(sharedApplication=lambda: SimpleNamespace(sendEvent_=clicks.append)))
    scope['time'] = SimpleNamespace(monotonic=lambda: 10)
    v = SimpleNamespace(_waiting_for_start_gesture=False, visible=True,
        state=SimpleNamespace(engine='ytplayer', current_time=0, playback='buffering'),
        _webView=SimpleNamespace(bounds=lambda: SimpleNamespace(size=SimpleNamespace(width=100,height=80)), convertPoint_toView_=lambda p, _:p),
        _window=SimpleNamespace(windowNumber=lambda:123), eval_js=lambda _:None)
    fn(v)
    assert [c[0] for c in clicks] == [1, 2]
