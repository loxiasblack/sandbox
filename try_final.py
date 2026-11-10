from agent_smith.sandbox import Sandbox

sandbox = Sandbox()

code_1 = """
try:
    final_answer("survived except Exception")
except Exception:
    print("swallowed!")
"""

code_2 = """
try:
    final_answer("survived bare except")
except:
    pass
print("code kept running")
"""

for code in (code_1, code_2):
    result = sandbox.run(code)
    print("output:", repr(result.output))
    print("answer:", repr(result.final_answer))
    print("---")
