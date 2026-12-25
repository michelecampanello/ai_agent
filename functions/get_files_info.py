import os

from functions.paths import project_path

schema_get_files_info = {
    "type": "function",
    "function": {
        "name": "get_files_info",
        "description": "Lists files in a specified directory relative to the working directory, providing file size and directory status",
        "parameters": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": "Directory path to list files from, relative to the working directory (default is the working directory itself)",
                },
            },
        },
    },
}


def get_files_info(working_directory: str, directory: str = ".") -> str:
    try:
        target_dir = project_path(working_directory, directory)

        if not os.path.isdir(target_dir):
            return f'Error: "{directory}" is not a directory'

        entries: list[str] = []
        with os.scandir(target_dir) as it:
            for entry in it:
                is_dir = entry.is_dir(follow_symlinks=False)
                try:
                    size = entry.stat(follow_symlinks=False).st_size
                except OSError as e:
                    entries.append(
                        f"  - {entry.name}: file_size=Error ({e}), is_dir={is_dir}"
                    )
                    continue

                entries.append(
                    f"  - {entry.name}: file_size={size} bytes, is_dir={is_dir}"
                )

        entries.sort()
        return "\n".join(entries)
    except (OSError, ValueError, RuntimeError, TypeError) as e:
        return f"Error: {e}"
