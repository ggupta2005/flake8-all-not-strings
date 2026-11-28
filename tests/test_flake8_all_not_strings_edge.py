import ast

from flake8_all_not_strings import Plugin


def get_results(s: str):
    tree = ast.parse(s)
    plugin = Plugin(tree)
    return sorted(['{}:{}: {}'.format(*r) for r in plugin.run()])


def test_nested_lists_in_all():
    code = """
__all__ = ["foo", ["bar", "baz"], 123]
"""
    results = get_results(code)
    assert any("is not a string" in r for r in results)


def test_augmented_assignment():
    code = """
__all__ = ["foo"]
__all__ += [bar]
"""
    results = get_results(code)
    assert any("bar" in r for r in results)


def test_conditional_all():
    code = """
if True:
    __all__ = [foo]
else:
    __all__ = ["bar"]
"""
    results = get_results(code)
    assert any("foo" in r for r in results)


def test_multiline_all():
    code = """
__all__ = [
    "foo",
    bar,
    "baz",
]
"""
    results = get_results(code)
    assert any("bar" in r for r in results)


def test_all_with_comments_and_whitespace():
    code = """
__all__ = [  # exports
    "foo",  # ok
    bar,     # not ok
]
"""
    results = get_results(code)
    assert any("bar" in r for r in results)


def test_starred_unpacking_is_not_flagged():
    assert not get_results('__all__ = [*submodule.__all__, "foo"]')


def test_annotated_assignment():
    results = get_results('__all__: list = ["foo", bar]')
    assert set(results) == {
        "1:24: ANS100: 'bar' import under __all__ is not a string."
    }


def test_chained_assignment():
    results = get_results('x = __all__ = ["foo", bar]')
    assert set(results) == {
        "1:22: ANS100: 'bar' import under __all__ is not a string."
    }


def test_augmented_assignment_with_tuple():
    results = get_results('__all__ = ["foo"]\n__all__ += (bar,)')
    assert set(results) == {
        "2:12: ANS100: 'bar' import under __all__ is not a string."
    }


def test_attribute_named_all_is_ignored():
    assert not get_results("obj.__all__ = [foo]")
