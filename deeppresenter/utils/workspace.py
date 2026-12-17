import os
from pathlib import Path


def workspace_path(path: str) -> Path:
    root = Path(os.environ["WORKSPACE"]).resolve(strict=True)
    target = (root / path).resolve()
    if not target.is_relative_to(root):
        raise ValueError("Path outside the active workspace")
    return target
