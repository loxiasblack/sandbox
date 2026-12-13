import argparse
import sys

from pydantic import ValidationError

import multiprocessing

from agent_smith.utils import find_violations

from agent_smith.worker import worker

from agent_smith.config import (
    SandboxConfig,
    load_config
)


class Sandbox:
    def __init__(self, config : SandboxConfig | None = None) -> None:
        self.config = config if config else SandboxConfig()
        self.answer = None
        

        self._start_worker()

    def _start_worker(self) -> None:
        self.conn, child_conn = multiprocessing.Pipe()
        self.process = multiprocessing.Process(target=worker, args=(child_conn, self.config), daemon=True)
        self.process.start()

    def run(self, code: str) -> str:
        """ """
        self.answer = None
        try:
            problems = find_violations(code)
        except SyntaxError as e:
            return f"SyntaxError on line {e.lineno}: {e.msg}\n"
        if problems:
            return "Code rejected by the sandbox:\n" + "\n".join(problems) + "\n"
        try:
            self.conn.send(code)
            if self.conn.poll(self.config.max_execution_time_seconds):
                output, self.answer = self.conn.recv()
                return output
        except (BrokenPipeError, EOFError):
            self.process.join()
            self._start_worker()
            return "The sandbox process crashed and was restarted; all variables were lost.\n"
        self.process.kill()
        self.process.join()
        self._start_worker()
        return f"Execution timed out after {self.config.max_execution_time_seconds} s; the sandbox was restarted and all variables were lost.\n"
    
    def close(self) -> None:
        self.conn.send(None)
        self.process.join()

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
        except ValidationError as e:
            print(f"error: Invalid config file {args.config}':\n{e}", file=sys.stderr)
            sys.exit(2)

    
    sandbox = Sandbox(config)
    while True:
        try:
            code = input("Sandbox>>> ")
        except EOFError:
            print()
            sandbox.close()
            break
        if code.strip() == "exit":
            sandbox.close()
            break
        print(sandbox.run(code), end="")
        if sandbox.answer is not None:
            print(sandbox.answer)
