import io
import contextlib
import traceback


from agent_smith.utils import (
    builtins_safe,
    find_violations,
    FinalAnswerSignal
)

    


class Sandbox:
    def __init__(self) -> None:
        self.answer = None
        
        self.namespace: dict = {
            "__builtins__": builtins_safe(),
            "final_answer": self.final_answer,
        }

    def final_answer(self, value: str) -> None:
        if self.answer is None:
            self.answer = value
        raise FinalAnswerSignal("Nothing for now!")

    def run(self, code: str) -> str:
        """ """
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
    sandbox = Sandbox()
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
            sandbox.answer = None
