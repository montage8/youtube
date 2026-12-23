"""Exercise the actual Cocoa search action without requiring AppKit on Linux."""
import ast
from pathlib import Path
from types import SimpleNamespace


def load_method(class_name, name, globals_):
    tree = ast.parse(Path('src/ytaccess/ui/cocoa.py').read_text(encoding='utf8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)
    scope = {'Any': object, **globals_}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[method], type_ignores=[])), '<cocoa>', 'exec'), scope)
    return scope[name]


def test_dialog_search_only_on_confirmation(monkeypatch):
    class Bridge:
        result = None
        def ask_text(self, title, message, **kwargs):
            assert kwargs['field_label'] == '동영상 검색어'
            return self.result
    bridge = Bridge()
    tree = ast.parse(Path('src/ytaccess/ui/cocoa.py').read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and any(isinstance(m, ast.FunctionDef) and m.name == 'focus_search' for m in n.body))
    focus = load_method(cls.name, 'focus_search', {'cocoa_bridge': bridge})
    found, messages, events = [], [], []
    view = SimpleNamespace(_search_dialog_open=False, player=None, window=SimpleNamespace(makeKeyAndOrderFront_=lambda _: events.append('front')),
                           controller=SimpleNamespace(search=found.append),
                           focus_table=lambda: events.append('table'), view_announce=messages.append)
    focus(view)
    assert not found and '취소' in messages[-1]
    bridge.result = '  '
    focus(view)
    assert not found and '비어' in messages[-1]
    bridge.result = '  CBS 성경동화  '
    focus(view)
    assert found == ['CBS 성경동화']


def test_search_button_opens_dialog_not_inline_search():
    action = load_method('_MenuActions', 'performSearch_', {})
    calls = []
    action(SimpleNamespace(view=SimpleNamespace(focus_search=lambda: calls.append('dialog'))), None)
    assert calls == ['dialog']


def test_home_result_cannot_steal_focus_from_dialog():
    focus_table = load_method('CocoaView', 'focus_table', {})
    events=[]
    v=SimpleNamespace(_search_dialog_open=True, window=SimpleNamespace(makeKeyAndOrderFront_=lambda _:events.append('front'), makeFirstResponder_=lambda _:events.append('focus')), table=object())
    focus_table(v)
    assert not events
    v._search_dialog_open=False
    focus_table(v)
    assert events == ['front', 'focus']


def test_search_is_not_reentered():
    focus = load_method('CocoaView', 'focus_search', {})
    focus(SimpleNamespace(_search_dialog_open=True))
