import io
import contextlib
import traceback
import argparse
import json
import sys
from pydantic import ValidationError

from agent_smith.utils import (
    builtins_safe,
    find_violations,
    FinalAnswerSignal
)

    
from agent_smith.config import (
    SandboxConfig,
    load_config
)

class Sandbox:
    def __init__(self, config : SandboxConfig | None = None) -> None:
        self.config = config if config else SandboxConfig()
        self.answer = None
        
        self.namespace: dict = {
            "__builtins__": builtins_safe(self.config),
            "final_answer": self.final_answer,
        }

    def final_answer(self, value: str) -> None:
        if self.answer is None:
            self.answer = value
        raise FinalAnswerSignal("Nothing for now!")

    def run(self, code: str) -> str:
        """ """
        self.answer = None
        self.namespace["final_answer"] = self.final_answer
        try:
            problems = find_violations(code)
        except SyntaxError as e:
            return f"SyntaxError on line {e.lineno}: {e.msg}\n"
        if problems:
            return "Code rejected by the sandbox:\n" + "\n".join(problems) + "\n"

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            try:
                exec(code, self.namespace)
            except FinalAnswerSignal:
                pass
            except Exception:
                return buffer.getvalue() + traceback.format_exc()
        return buffer.getvalue()


def main() -> None:

    parser = argparse.ArgumentParser(description="Sandbox REPL")
    parser.add_argument("config", nargs="?", help="path to a JSON config file")
    args = parser.parse_args()
    
    if args.config is None:
        config = SandboxConfig()
    else:
        try:
            config = load_config(args.config)
        except FileNotFoundError:
            print("error: file not found", file=sys.stderr)
            sys.exit(2)
        except OSError:
            print("error: file can't be read",file=sys.stderr)
            sys.exit(2)
        except json.JSONDecodeError:
            print("error: Invalid json file", file=sys.stderr)
            sys.exit(2)
        except ValidationError:
            print(f"error: Invalid config file {args.config}':\n{e}", file=sys.stderr)
            sys.exit(2)

    
    sandbox = Sandbox(config)
    while True:
        try:
            code = input("Sandbox>>> ")
        except EOFError:
            print()
            break
        if code.strip() == "exit":
            break
        print(sandbox.run(code), end="")
        if sandbox.answer is not None:
            print(sandbox.answer)
