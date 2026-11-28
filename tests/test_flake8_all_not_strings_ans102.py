import ast
from typing import Set

import pytest

from flake8_all_not_strings import Plugin


def get_results(s: str) -> Set[str]:
    tree = ast.parse(s)
    plugin = Plugin(tree)
    return {"{}:{}: {}".format(*r) for r in plugin.run()}


# ---------------------------------------------------------------------------
# ANS102 - __all__ is defined but empty
# ---------------------------------------------------------------------------

class TestANS102:
    def test_empty_all(self):
        results = get_results("__all__ = []")
        assert any("ANS102" in r for r in results)

    def test_non_empty_all_no_error(self):
        assert get_results('__all__ = ["foo"]') == set()

    def test_empty_all_error_message(self):
        results = get_results("__all__ = []")
        assert any(
            "ANS102: '__all__' is defined but empty." in r for r in results
        )

    def test_empty_all_reports_correct_line(self):
        code = "x = 1\n__all__ = []"
        results = get_results(code)
        assert any(r.startswith("2:") and "ANS102" in r for r in results)

    def test_empty_all_then_augmented_assignment(self):
        code = '__all__ = []\n__all__ += ["foo"]'
        assert get_results(code) == set()

    @pytest.mark.parametrize("method", ["append", "extend", "insert"])
    def test_empty_all_then_extended_in_place(self, method):
        args = {
            "append": '"foo"',
            "extend": '["foo"]',
            "insert": '0, "foo"',
        }[method]
        code = "__all__ = []\n__all__.{0}({1})".format(method, args)
        assert get_results(code) == set()

    def test_annotated_empty_all(self):
        results = get_results("__all__: list = []")
        assert any("ANS102" in r for r in results)
