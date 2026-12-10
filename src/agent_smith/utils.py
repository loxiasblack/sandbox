import builtins

from typing import Any

import ast
import os

real_import = builtins.__import__
real_open = builtins.open

ALLOWED_IMPORTS = [
    "math", "math.*",
    "collections", "collections.*",
    "itertools", "re", "json",
    "typing", "typing.*",
    "functools", "operator",
    "heapq", "bisect", "copy",
    "string", "random",
    "datetime", "datetime.*",
    "array", "cmath",
]


ALLOWED_DIRECTORIES = [
    "/testbed", "/tmp/agent"
]


def is_path_allowed(path: str) -> bool:
    real_path = os.path.realpath(path)
    for directory in ALLOWED_DIRECTORIES:
        allowed = os.path.realpath(directory)
        if os.path.commonpath([real_path, allowed]) == allowed:
            return True
    return False

def safe_open(file, mode="r", *args, **kwargs):
    if not isinstance(file, str):
        raise PermissionError("open() only accepts a path string in the sandbox")
    if not is_path_allowed(file):
        allowed = ", ".join(ALLOWED_DIRECTORIES)
        raise PermissionError(
            f"Access to '{file}' is not allowed. "
            f"Allowed folders: {allowed}"
        )
    return real_open(file, mode, *args, **kwargs)


def find_violations(code: str) -> list[str]:
    tree = ast.parse(code)
    problems = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            problems.append(
                f"line {node.lineno}: access to '.{node.attr}' is not allowed "
                f"(names starting with '_' are blocked)"
            )
        elif isinstance(node, ast.Name) and node.id.startswith("__"):
            problems.append(
                f"line {node.lineno}: use of '{node.id}' is not allowed"
            )
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name.startswith("_"):
                    problems.append(
                        f"line {node.lineno}: importing '{alias.name}' is not allowed"
                    )
        elif isinstance(node, ast.Attribute) and node.attr == "mro":
            problems.append(
                f"line {node.lineno}: '.mro' is not allowed"
            )

        elif isinstance(node, ast.ExceptHandler):
            if node.type is None:
                problems.append(
                    f"line {node.lineno}: bare 'except:' is not allowed, use 'except Exception:'"
                )
            if isinstance(node.type, ast.Name) and node.type.id == "BaseException":
                problems.append(
                    f"line {node.lineno}: BaseException not allowed to catch error"
                )
            if isinstance(node.type, ast.Tuple):
                for elts in node.type.elts:
                    if isinstance(elts, ast.Name) and elts.id == "BaseException":
                        problems.append(
                        f"line {node.lineno}: BaseException not allowed to catch errors"
                        )

    return problems


BLOCKED_BUILTINS = [
    "eval", "exec", "compile",      # run code from a string, which bypasses the inspection
    "input", "breakpoint", "help",  # would freeze, waiting for a human
    "exit", "quit",                 # would kill the sandbox
    "globals", "locals", "vars",    # expose the namespace dictionaries
]


def get_attr_safe(obj, name, *default):
    if isinstance(name, str) and name.startswith("_"):
        raise AttributeError(f"Access to '{name}' is not allowed in the sandbox")
    return getattr(obj, name, *default)


def set_attr_safe(obj, name, value):
    if isinstance(name, str) and name.startswith("_"):
        raise AttributeError(f"Setting '{name}' is not allowed in the sandbox")
    return setattr(obj, name, value)

def safe_delattr(obj, name):
    if isinstance(name, str) and name.startswith("_"):
        raise AttributeError(f"Deleting '{name}' is not allowed in the sandbox")
    return delattr(obj, name)


def builtins_safe() -> dict:
    safe = dict(vars(builtins))
    for name in BLOCKED_BUILTINS:
        safe.pop(name, None)
    
    safe["__import__"] = safe_import
    safe["getattr"] = get_attr_safe
    safe["setattr"] = set_attr_safe
    safe["delattr"] = safe_delattr
    safe["open"] = safe_open

    return safe



def is_allowed(name: str) -> bool:
    for rule in ALLOWED_IMPORTS:
        if rule.endswith(".*"):
            base = rule[:-2]
            if name.startswith(base + '.'):
                return True
        elif name == rule:
            return True
    
    return False


def safe_import(
    name: str,
    globals,
    locals,
    fromlist,
    level,
    ) -> Any:
    if level != 0:
        raise ImportError("Relative imports are not allowed in the sandbox")
    if not is_allowed(name):
        raise ImportError(f"Import of '{name}' is not allowed in the sandbox")
    
    return real_import(name, globals, locals, fromlist, level)


class FinalAnswerSignal(BaseException):
    pass