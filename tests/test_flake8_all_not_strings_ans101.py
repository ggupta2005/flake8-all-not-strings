import ast
from typing import Set

from flake8_all_not_strings import Plugin


def get_results(s: str) -> Set[str]:
    tree = ast.parse(s)
    plugin = Plugin(tree)
    return {"{}:{}: {}".format(*r) for r in plugin.run()}


# ---------------------------------------------------------------------------
# ANS101 - duplicate entries in __all__
# ---------------------------------------------------------------------------

class TestANS101:
    def test_no_duplicates(self):
        assert get_results('__all__ = ["foo", "bar"]') == set()

    def test_single_duplicate(self):
        results = get_results('__all__ = ["foo", "bar", "foo"]')
        assert any(
            "ANS101: 'foo' is a duplicate entry in __all__." in r
            for r in results
        )

    def test_multiple_duplicates(self):
        results = get_results('__all__ = ["a", "b", "a", "b"]')
        assert any("ANS101" in r and "'a'" in r for r in results)
        assert any("ANS101" in r and "'b'" in r for r in results)

    def test_duplicate_does_not_suppress_ans100(self):
        # Non-string plus a duplicate string: both ANS100 and ANS101 fire
        results = get_results('__all__ = [foo, "bar", "bar"]')
        assert any("ANS100" in r and "foo" in r for r in results)
        assert any("ANS101" in r and "bar" in r for r in results)

    def test_no_false_positive_single_entry(self):
        assert get_results('__all__ = ["foo"]') == set()

    def test_multiline_duplicate(self):
        code = '__all__ = [\n    "foo",\n    "bar",\n    "foo",\n]'
        results = get_results(code)
        assert any("ANS101" in r and "foo" in r for r in results)

    def test_duplicate_reports_second_occurrence(self):
        results = get_results('__all__ = ["foo", "foo"]')
        assert results == {
            "1:18: ANS101: 'foo' is a duplicate entry in __all__."
        }

    def test_triplicate_reports_each_repeat(self):
        results = get_results('__all__ = ["a", "a", "a"]')
        assert results == {
            "1:16: ANS101: 'a' is a duplicate entry in __all__.",
            "1:21: ANS101: 'a' is a duplicate entry in __all__.",
        }

    def test_duplicates_not_tracked_across_if_else(self):
        # Each branch is a separate definition of __all__
        code = (
            "if cond:\n"
            "    __all__ = ['foo']\n"
            "else:\n"
            "    __all__ = ['foo']\n"
        )
        assert get_results(code) == set()

    def test_annotated_assignment_duplicate(self):
        results = get_results('__all__: list = ["foo", "foo"]')
        assert any("ANS101" in r and "'foo'" in r for r in results)
