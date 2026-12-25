from functions.run_python_file import run_python_file


def main() -> None:
    cases = [
        ("calculator", "main.py", None),
        ("calculator", "main.py", ["3 + 5"]),
        ("calculator", "tests.py", None),
        ("calculator", "../main.py", None),
        ("calculator", "nonexistent.py", None),
        ("calculator", "lorem.txt", None),
    ]

    for working_directory, file_path, args in cases:
        label = f"{file_path} {args}" if args else file_path
        print(f"=== {label} ===")
        print(run_python_file(working_directory, file_path, args))


if __name__ == "__main__":
    main()
