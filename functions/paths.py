from pathlib import Path


def project_path(working_directory: str, relative: str) -> str:
    root = Path(working_directory).resolve(strict=True)
    target = (root / relative).resolve()
    if Path(relative).is_absolute() or not target.is_relative_to(root):
        raise ValueError(f'"{relative}" is outside the permitted working directory')
    return str(target)
