import ast
from typing import Set

import pytest

from flake8_all_not_strings import Plugin


def get_results(s: str) -> Set[str]:
    tree = ast.parse(s)
    plugin = Plugin(tree)
    return {"{}:{}: {}".format(*r) for r in plugin.run()}


# ---------------------------------------------------------------------------
# ANS103 - __all__ is not a list
# ---------------------------------------------------------------------------

class TestANS103:
    def test_tuple_triggers_ans103(self):
        results = get_results('__all__ = ("foo", "bar")')
        assert any("ANS103" in r for r in results)

    def test_set_triggers_ans103(self):
        results = get_results('__all__ = {"foo", "bar"}')
        assert any("ANS103" in r for r in results)

    def test_list_no_ans103(self):
        results = get_results('__all__ = ["foo"]')
        assert not any("ANS103" in r for r in results)

    def test_ans103_error_message(self):
        results = get_results('__all__ = ("foo",)')
        assert any(
            "ANS103: '__all__' is not defined as a list." in r for r in results
        )

    def test_ans103_does_not_also_emit_ans100(self):
        # When ANS103 fires we return early — no ANS100/ANS102 should fire
        results = get_results('__all__ = ("foo", bar)')
        assert any("ANS103" in r for r in results)
        assert not any("ANS100" in r for r in results)
        assert not any("ANS102" in r for r in results)

    def test_ans103_reports_correct_line(self):
        code = "x = 1\n__all__ = ()"
        results = get_results(code)
        assert any(r.startswith("2:") and "ANS103" in r for r in results)

    @pytest.mark.parametrize("code", [
        '__all__ = "foo"',
        '__all__ = {"foo": 1}',
        '__all__: tuple = ("foo",)',
        'x = __all__ = ("foo",)',
    ])
    def test_other_literals_trigger_ans103(self, code):
        results = get_results(code)
        assert any("ANS103" in r for r in results)

    @pytest.mark.parametrize("code", [
        '__all__ = ["foo"] + other.__all__',
        '__all__ = list(names)',
        '__all__ = sorted(["b", "a"])',
        '__all__ = other.__all__',
        '__all__ = [name for name in dir() if not name.startswith("_")]',
    ])
    def test_computed_values_are_not_flagged(self, code):
        # Values computed at runtime cannot be checked statically
        assert get_results(code) == set()
