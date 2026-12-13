from pydantic import BaseModel, Field
from typing import List

class SandboxConfig(BaseModel):
    """Sandbox configuration for student solutions.
    Uses allowlist approach: only imports in authorized_imports are allowed.
    Everything else is blocked by default.
    """
    authorized_imports: List[str] = Field(default_factory=lambda: [
    "math", "math.*",
    "collections", "collections.*",
    "itertools", "re", "json",
    "typing", "typing.*",
    "functools", "operator",
    "heapq", "bisect", "copy",
    "string", "random",
    "datetime", "datetime.*",
    "array", "cmath",
    "urllib", "urllib.*",
    ])
    allowed_directories: List[str] = Field(default_factory=lambda: [
    "/testbed", "/tmp/agent"
    ])
    max_execution_time_seconds: int = 30
    max_memory_mb: int = 512


def load_config(path: str) -> SandboxConfig:

    with open(path, "r") as f:
        data = f.read()

    return SandboxConfig.model_validate_json(data)