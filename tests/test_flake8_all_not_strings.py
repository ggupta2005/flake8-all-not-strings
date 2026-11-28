import ast
import subprocess
import sys
from typing import Set

from flake8_all_not_strings import Plugin


def get_results(s: str) -> Set[str]:
    tree = ast.parse(s)
    plugin = Plugin(tree)
    return {'{}:{}: {}'.format(*r) for r in plugin.run()}


class TestFlake8AllNotStrings:
    def test_flake8_all_not_strings_in_flake8_command(self):
        result = str(subprocess.check_output(
            [sys.executable, "-m", "flake8", "--version"]
        ))
        assert "flake8_all_not_strings" in result

    def test_new_codes_reported_by_flake8_command(self, tmp_path):
        source = tmp_path / "module.py"
        source.write_text(
            '__all__ = ["foo", "foo"]\n'
            '__all__ = []\n'
            '__all__ = ("foo",)\n'
        )
        result = subprocess.run(
            [sys.executable, "-m", "flake8", "--select=ANS", str(source)],
            stdout=subprocess.PIPE,
            universal_newlines=True,
        )
        assert "ANS101" in result.stdout
        assert "ANS102" in result.stdout
        assert "ANS103" in result.stdout

    def test_flake8_all_not_strings(self):
        assert get_results("") == set()
        assert get_results(
            "__all__ = [\nsomething,\nsomething_else, something_else_else]") ==\
            set(
            [
                "3:0: ANS100: 'something_else' import under __all__ is not a "
                "string.",
                "3:16: ANS100: 'something_else_else' import under __all__ "
                "is not a string.",
                "2:0: ANS100: 'something' import under __all__ is not a string."
            ]
        )
