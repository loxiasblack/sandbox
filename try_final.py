from agent_smith.sandbox import Sandbox

sandbox = Sandbox()

code = """
import math
try:
    pass
except (ValueError, math.Error):
    pass
"""


print("output: ", repr(sandbox.run(code)))
print("answer:", repr(sandbox.answer))