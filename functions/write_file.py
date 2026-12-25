import os

from functions.paths import project_path

schema_write_file = {
    "type": "function",
    "function": {
        "name": "write_file",
        "description": "Create or overwrite a UTF-8 text file, creating missing parent directories.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "File path relative to the working directory."
                },
                "content": {
                    "type": "string",
                    "description": "Complete text to write to the file."
                }
            },
            "required": [
                "file_path",
                "content"
            ]
        }
    }
}


def write_file(working_directory: str, file_path: str, content: str) -> str:
    try:
        target_file = project_path(working_directory, file_path)

        if os.path.isdir(target_file):
            return f'Error: Cannot write to "{file_path}" as it is a directory'

        parent_dir = os.path.dirname(target_file)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)

        with open(target_file, "w", encoding="utf-8") as f:
            f.write(content)

        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    except Exception as e:
        return f"Error: {e}"
