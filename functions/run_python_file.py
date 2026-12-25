import os
import subprocess
import sys

from functions.paths import project_path

schema_run_python_file = {
    "type": "function",
    "function": {
        "name": "run_python_file",
        "description": "Execute a Python file with optional arguments and return its output and errors.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Python script path relative to the working directory."
                },
                "args": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    },
                    "description": "Optional command-line arguments in order, excluding the script name."
                }
            },
            "required": [
                "file_path"
            ]
        }
    }
}


def run_python_file(
    working_directory: str, file_path: str, args: list[str] | None = None
) -> str:
    try:
        target_file = project_path(working_directory, file_path)

        if not os.path.isfile(target_file):
            return f'Error: "{file_path}" does not exist or is not a regular file'

        if not target_file.endswith(".py"):
            return f'Error: "{file_path}" is not a Python file'

        command = [sys.executable, target_file]
        if args:
            command.extend(args)

        completed = subprocess.run(
            command,
            cwd=working_directory,
            stdin=subprocess.DEVNULL,
            env={k: os.environ[k] for k in ("PATH", "LANG", "SYSTEMROOT") if k in os.environ},
            errors="replace",
            capture_output=True,
            text=True,
            timeout=30,
        )

        parts: list[str] = []

        if completed.returncode != 0:
            parts.append(f"Process exited with code {completed.returncode}")

        stdout = completed.stdout or ""
        stderr = completed.stderr or ""

        if not stdout and not stderr:
            parts.append("No output produced")
        else:
            if stdout:
                parts.append(f"STDOUT:\n{stdout.rstrip()}")
            if stderr:
                parts.append(f"STDERR:\n{stderr.rstrip()}")

        return "\n".join(parts)
    except Exception as e:
        return f"Error: executing Python file: {e}"
