from src.agent_smith.config import SandboxConfig
from src.agent_smith.utils import (builtins_safe, FinalAnswerSignal)


def worker(conn, config: SandboxConfig):

    namespace = {"__builtins__": builtins_safe()}

    answer = None
    
    def final_answer(value: str):
        nonlocal answer 

        if answer is None:
            answer = value
        
        raise FinalAnswerSignal()
    
    while True:
        answer = None
        code = conn.recv()
        if code is None:
            break

        try:
            exec(code, namespace)
        except Exception as e:
            