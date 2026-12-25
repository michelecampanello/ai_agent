from functions.get_file_content import get_file_content


def main() -> None:
    lorem_result = get_file_content("calculator", "lorem.txt")
    print(f"lorem.txt length: {len(lorem_result)}")
    print(f"lorem.txt truncated: {'truncated' in lorem_result}")

    cases = [
        "main.py",
        "pkg/calculator.py",
        "/bin/cat",
        "pkg/does_not_exist.py",
    ]

    for file_path in cases:
        print(f"Result for '{file_path}':")
        print(get_file_content("calculator", file_path))


if __name__ == "__main__":
    main()
