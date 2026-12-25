import json
from collections.abc import Callable

from functions.get_file_content import get_file_content, schema_get_file_content
from functions.get_files_info import get_files_info, schema_get_files_info
from functions.run_python_file import run_python_file, schema_run_python_file
from functions.write_file import write_file, schema_write_file


FUNCTIONS = [
    (get_files_info, schema_get_files_info),
    (get_file_content, schema_get_file_content),
    (run_python_file, schema_run_python_file),
    (write_file, schema_write_file),
]
available_functions = [schema for _, schema in FUNCTIONS]


def build_tools(allow_write=False, allow_run=False):
    return {
        fn.__name__: (fn, schema)
        for fn, schema in FUNCTIONS
        if (fn is not write_file or allow_write) and (fn is not run_python_file or allow_run)
    }


function_map: dict[str, Callable[..., str]] = {fn.__name__: fn for fn, _ in FUNCTIONS}


def call_function(tool_call, verbose: bool = False) -> dict:
    function_name = tool_call.function.name

    def message(content: str) -> dict:
        return {"role": "tool", "tool_call_id": tool_call.id, "content": content}

    try:
        function_args = json.loads(tool_call.function.arguments or "{}")
    except (ValueError, TypeError):
        return message("Error: invalid JSON arguments")

    if verbose:
        print(f" - Calling function: {function_name}({function_args})")
    else:
        print(f" - Calling function: {function_name}")

    if function_name not in function_map:
        return message(f"Error: Unknown function: {function_name}")
    if not isinstance(function_args, dict):
        return message("Error: expected a JSON object")

    function_args["working_directory"] = "./calculator"
    for key, value in function_args.items():
        if key == "args":
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                return message("Error: args must be a list of strings")
        elif not isinstance(value, str):
            return message(f"Error: {key} must be a string")
    try:
        result = function_map[function_name](**function_args)
    except TypeError as error:
        return message(f"Error: {error}")
    return message(result)
