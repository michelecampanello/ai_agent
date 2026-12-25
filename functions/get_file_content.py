import os

from config import MAX_CHARS
from functions.paths import project_path

schema_get_file_content = {
    "type": "function",
    "function": {
        "name": "get_file_content",
        "description": "Read the contents of a UTF-8 text file, up to the configured character limit.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "File path relative to the working directory."
                }
            },
            "required": [
                "file_path"
            ]
        }
    }
}


def get_file_content(working_directory: str, file_path: str) -> str:
    try:
        target_file = project_path(working_directory, file_path)

        if not os.path.isfile(target_file):
            return f'Error: File not found or is not a regular file: "{file_path}"'

        with open(target_file, "r", encoding="utf-8") as f:
            content = f.read(MAX_CHARS)
            if f.read(1):
                content += (
                    f'[...File "{file_path}" truncated at {MAX_CHARS} characters]'
                )

        return content
    except Exception as e:
        return f"Error: {e}"
