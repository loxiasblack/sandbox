from agent_smith.config import SandboxConfig
from agent_smith.utils import (builtins_safe, FinalAnswerSignal)

import io
import contextlib
import traceback

import resource

def worker(conn, config: SandboxConfig):
    limit = config.max_memory_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    namespace = {"__builtins__": builtins_safe(config)}

    answer = None
    
    def final_answer(value: str):
        nonlocal answer 

        if answer is None:
            answer = value
        
        raise FinalAnswerSignal()
    
    while True:
        buffer = io.StringIO()
        answer = None
        namespace['final_answer'] = final_answer
        code = conn.recv()
        if code is None:
            break

        try:
            with contextlib.redirect_stdout(buffer):
                exec(code, namespace)
        except FinalAnswerSignal:
            pass
        except Exception as e:
            buffer.write(traceback.format_exc())
        
        conn.send((buffer.getvalue(), answer))