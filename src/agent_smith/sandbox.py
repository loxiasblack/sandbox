from __future__ import annotations

import io
import contextlib
import traceback

import builtins
import ast

import os

from dataclasses import dataclass


class FinalAnswerSignal(BaseException):
    """Raised by final_answer() to stop the code. A signal, not an error."""

    def __init__(self, value: str) -> None:
        super().__init__(value)
        self.value = value

@dataclass
class ExecutionResult:
    output: str
    final_answer: str | None = None


real_open = builtins.open

ALLOWED_DIRECTORIES = ["/testbed", "/tmp/agent"]

def is_allowed_path(path: str) -> bool:
    real_path = os.path.realpath(path)
    for directory in ALLOWED_DIRECTORIES:
        allowed = os.path.realpath(directory)
        if os.path.commonpath([real_path, allowed]) == allowed:
            return True
    return False


def safe_open(file, mode="r", *args, **kwargs):
    if not isinstance(file, str):
        raise PermissionError("open() only accepts a path string in the sandbox")
    if not is_allowed_path(file):
        raise PermissionError(
            f"Access to '{file}' is not allowed. "
            f"Allowed folders: {', '.join(ALLOWED_DIRECTORIES)}"
        )
    return real_open(file, mode, *args, **kwargs)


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

real_import = builtins.__import__


BLOCKED_BUILTINS = [
    "eval", "exec", "compile",      # run code from a string, which bypasses the inspection
    "input", "breakpoint", "help",  # would freeze, waiting for a human
    "exit", "quit",                 # would kill the sandbox
    "globals", "locals", "vars",    # expose the namespace dictionaries
]


def safe_getattr(obj, name, *default):
    if isinstance(name, str) and name.startswith('_'):
        raise AttributeError(f'Access to "{name}" is not allowed in a sandbox')
    return getattr(obj, name, *default)


def safe_setattr(obj, name, *default):
    if isinstance(name, str) and name.startswith("_"):
        raise AttributeError(f"Setting '{name}' is not allowed in a sandbox")
    return setattr(obj, name, *default)


def safe_delattr(obj, name, *default):
    if isinstance(name, str) and name.startswith('_'):
        raise AttributeError(f"Deletting '{name}' is not allowed in a sandbox")
    return delattr(obj, name, *default)

def safe_imoprt(

    name: str,
    globals = None,
    locals = None,
    fromlist  = (),
    level: int = 0,
):
    if level != 0:
        raise ImportError("Relative imports are not allowed in the sandbox")
    if not is_allowed(name):
        raise ImportError(f"Import of '{name}' is not allowed in the sandbox")
    return real_import(name, globals, locals, fromlist, level)

def is_allowed(name: str) -> bool:

    for rule in ALLOWED_IMPORTS:
        if rule.endswith('.*'):
            base = rule[:-2]
            
            if name.startswith(base + '.'):
                return True

        elif name == rule:
            return True
        
    return False

def build_safe_builtins() -> dict:
    safe = dict(vars(builtins))
    for name in BLOCKED_BUILTINS:
        safe.pop(name, None)
    safe["__import__"] = safe_imoprt
    safe["getattr"] = safe_getattr
    safe["setattr"] = safe_setattr
    safe["delattr"] = safe_delattr
    safe["open"] = safe_open
    return safe



def find_violations(code: str) -> list[str]:
    tree = ast.parse(code)

    problems = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr.startswith('_'):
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
                if alias.name.startswith('_'):
                    problems.append(
                        f"line {node.lineno}: importing '{alias.name}' is not allowed"
                    )

    return problems






class Sandbox:
    
    def __init__(self) -> None:
        self._answer: str | None = None
        self.namspace: dict = {
            "__builtins__": build_safe_builtins(),
            "final_answer": self._final_answer,
        }


    def _final_answer(self, value) -> None:
        self._answer = str(value)
        raise FinalAnswerSignal(self._answer)

    def run(self, code: str) -> ExecutionResult:
        self._answer = None
        try:
            problems = find_violations(code)
        except SyntaxError as e:
            return ExecutionResult(output=f"SyntaxError on line {e.lineno}: {e.msg}\n")

        if problems:
            return ExecutionResult(
                "Code rejected by the sandbox:\n" + "\n".join(problems) + "\n"
            )

        buffer = io.StringIO()
        
        with contextlib.redirect_stdout(buffer):
            try:
                exec(code, self.namspace)
            except FinalAnswerSignal:
                pass 
            except Exception:
                return ExecutionResult(
                    output=buffer.getvalue() + traceback.format_exc(),
                    final_answer=self._answer,
                )
        return ExecutionResult(output=buffer.getvalue(), final_answer=self._answer)



def main() -> None:
    sandbox = Sandbox()

    while True:
        try:
            code = input(">>> ")
        except EOFError:
            print()
            break
        if code.strip() == "exit":
            break
        result = sandbox.run(code)
        print(result.output, end="")
        if result.final_answer is not None:
            print(f"[final answer] {result.final_answer}")


if __name__ == "__main__":
    main()
