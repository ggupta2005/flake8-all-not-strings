import ast
import importlib.metadata as importlib_metadata
from typing import Any, Generator, List, Set, Tuple, Type

# Literal containers that are valid for __all__ at runtime but are not lists.
_NON_LIST_LITERALS = (ast.Tuple, ast.Set, ast.Dict, ast.Constant)

# List methods which add entries to an existing __all__.
_EXTENDING_METHODS = ('append', 'extend', 'insert')


def _is_all_name(node: ast.AST) -> bool:
    """Return True if ``node`` is the bare name ``__all__``."""
    return isinstance(node, ast.Name) and node.id == '__all__'


def _element_label(element: ast.AST) -> str:
    """Return a human readable label for a non-string element."""
    if isinstance(element, ast.Name):
        return element.id
    if isinstance(element, ast.Constant):
        return repr(element.value)
    return type(element).__name__


class Visitor(ast.NodeVisitor):
    def __init__(self) -> None:
        """Initialize the Visitor with an empty list to store errors."""
        self.errors: List[Tuple[int, int, str]] = []
        # ANS102 candidates; dropped if __all__ is extended later on.
        self._empty_all: List[Tuple[int, int, str]] = []
        self._all_extended = False

    def report(self) -> List[Tuple[int, int, str]]:
        """Return all errors found once the tree has been visited."""
        errors = list(self.errors)
        if not self._all_extended:
            errors.extend(self._empty_all)
        return sorted(errors)

    def _check_elements(
        self, elements: List[ast.expr], check_duplicates: bool
    ) -> None:
        """
        Check the elements of an __all__ list for:
          ANS100 - elements that are not strings
          ANS101 - duplicate entries (when ``check_duplicates`` is set)
        """
        seen: Set[str] = set()
        for element in elements:
            if isinstance(element, ast.Starred):
                # e.g. [*submodule.__all__, "foo"]; contents are unknown.
                continue
            if isinstance(element, ast.Constant) and isinstance(
                element.value, str
            ):
                if check_duplicates and element.value in seen:
                    self.errors.append((
                        element.lineno,
                        element.col_offset,
                        "ANS101: '{0}' is a duplicate"
                        " entry in __all__.".format(element.value),
                    ))
                seen.add(element.value)
            else:
                self.errors.append((
                    element.lineno,
                    element.col_offset,
                    "ANS100: '{0}' import under __all__"
                    " is not a string.".format(_element_label(element)),
                ))

    def _check_definition(self, target: ast.AST, value: ast.AST) -> None:
        """
        Check a value assigned to __all__ for:
          ANS100 - elements that are not strings
          ANS101 - duplicate entries
          ANS102 - empty __all__
          ANS103 - __all__ is not a list

        Values which are computed at runtime (calls, concatenations,
        names, comprehensions) cannot be checked and are ignored.
        """
        if isinstance(value, ast.List):
            if not value.elts:
                self._empty_all.append((
                    target.lineno,
                    target.col_offset,
                    "ANS102: '__all__' is defined but empty.",
                ))
            self._check_elements(value.elts, check_duplicates=True)
        elif isinstance(value, _NON_LIST_LITERALS):
            self.errors.append((
                target.lineno,
                target.col_offset,
                "ANS103: '__all__' is not defined as a list.",
            ))

    def visit_Assign(self, node: ast.Assign) -> None:
        """
        Visit assignment nodes (including chained assignments such as
        ``x = __all__ = [...]``) and check any assignment to __all__.

        Args:
            node (ast.Assign): The assignment node to visit.
        """
        for target in node.targets:
            if _is_all_name(target):
                self._check_definition(target, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        """
        Visit annotated assignment nodes (e.g. ``__all__: List[str] = [...]``)
        and check any assignment to __all__.

        Args:
            node (ast.AnnAssign): The annotated assignment node to visit.
        """
        if _is_all_name(node.target) and node.value is not None:
            self._check_definition(node.target, node.value)
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        """
        Visit augmented assignment nodes (e.g. __all__ += [...]) and apply
        the same ANS100 check for non-string elements.

        Args:
            node (ast.AugAssign): The augmented assignment node to visit.
        """
        if _is_all_name(node.target):
            self._all_extended = True
            if isinstance(node.value, (ast.List, ast.Tuple)):
                self._check_elements(node.value.elts, check_duplicates=False)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        """
        Visit call nodes to detect __all__ being extended in place
        (e.g. ``__all__.extend([...])``), which makes an initially
        empty __all__ legitimate.

        Args:
            node (ast.Call): The call node to visit.
        """
        func = node.func
        if (
            isinstance(func, ast.Attribute)
            and _is_all_name(func.value)
            and func.attr in _EXTENDING_METHODS
        ):
            self._all_extended = True
        self.generic_visit(node)


class Plugin:
    name = __name__
    version = importlib_metadata.version(__name__)

    def __init__(self, tree: ast.AST):
        """
        Initialize the Plugin with the AST tree to be checked.

        Args:
            tree (ast.AST): The abstract syntax tree of the file.
        """
        self._tree = tree

    def run(self) -> Generator[Tuple[int, int, str, Type[Any]], None, None]:
        """
        Run the plugin to find issues in __all__ assignments.

        Yields:
            Tuple[int, int, str, Type[Any]]: Line, column,
                                             error message
                                             and plugin type.
        """
        visitor = Visitor()
        visitor.visit(self._tree)
        for line, col, message in visitor.report():
            yield line, col, message, type(self)
