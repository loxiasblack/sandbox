from agent_smith.sandbox import Sandbox

sandbox = Sandbox()

code = """
try:
    final_answer("x")
except Exception:
    pass
final_answer("y")
"""


print("output: ", repr(sandbox.run(code)))
print("answer:", repr(sandbox.answer))