from functions.get_files_info import get_files_info


def _format_header(directory: str) -> str:
    if directory == ".":
        return "Result for current directory:"
    return f"Result for '{directory}' directory:"


def main() -> None:
    cases = [
        ("calculator", "."),
        ("calculator", "pkg"),
        ("calculator", "/bin"),
        ("calculator", "../"),
    ]

    for working_directory, directory in cases:
        header = _format_header(directory)
        output = get_files_info(working_directory, directory)
        print(header)
        if output.startswith("Error:"):
            print(f"    {output}")
        else:
            for line in output.splitlines():
                print(line.lstrip())


if __name__ == "__main__":
    main()
