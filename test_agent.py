import json
import io
from contextlib import redirect_stdout
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from openai.types.chat import ChatCompletion

from call_function import available_functions, build_tools, call_function
from main import run_agent


def response(*names):
    calls = [
        {"id": str(i), "type": "function", "function": {"name": name, "arguments": "{}"}}
        for i, name in enumerate(names)
    ]
    return ChatCompletion(
        id="test", created=0, model="test", object="chat.completion",
        choices=[{
            "index": 0, "finish_reason": "tool_calls" if calls else "stop",
            "message": {"role": "assistant", "tool_calls": calls or None,
                        "content": None if calls else "ok"},
        }],
    )


class AgentTests(unittest.TestCase):
    def test_function_declarations(self):
        expected = {
            "get_files_info": ({"directory": "string"}, []),
            "get_file_content": ({"file_path": "string"}, ["file_path"]),
            "run_python_file": ({"file_path": "string", "args": "array"}, ["file_path"]),
            "write_file": ({"file_path": "string", "content": "string"}, ["file_path", "content"]),
        }
        self.assertCountEqual([tool["function"]["name"] for tool in available_functions], expected)
        for tool in available_functions:
            fn = tool["function"]
            with self.subTest(name=fn["name"]):
                types, required = expected[fn["name"]]
                self.assertEqual(tool["type"], "function")
                self.assertTrue(fn["description"].strip())
                params = fn["parameters"]
                self.assertEqual(params["type"], "object")
                self.assertCountEqual(params.get("required", []), required)
                props = params["properties"]
                self.assertEqual({key: spec["type"] for key, spec in props.items()}, types)
                for spec in props.values():
                    self.assertTrue(spec["description"].strip())
                if "args" in props:
                    self.assertEqual(props["args"]["items"]["type"], "string")

    def test_read_preview_retries_plain_text(self):
        client = Mock()
        create = client.chat.completions.create
        read = response("get_file_content")
        read.choices[0].message.tool_calls[0].function.arguments = '{"file_path":"main.py"}'
        create.side_effect = [response(), read]
        result = run_agent(client, "read the contents of main.py", preview=True)
        self.assertEqual(result, "get_file_content({'file_path': 'main.py'})")
        self.assertEqual(create.call_args.kwargs["tool_choice"], "required")

    @patch("main.call_function")
    def test_preview(self, execute):
        cases = [
            ("read the contents of main.py", "get_file_content", {"file_path": "main.py"}),
            ("write 'hello' to main.txt", "write_file", {"file_path": "main.txt", "content": "hello"}),
            ("run main.py", "run_python_file", {"file_path": "main.py"}),
            ("list the contents of the pkg directory", "get_files_info", {"directory": "pkg"}),
        ]
        for prompt, name, args in cases:
            with self.subTest(name=name):
                client = Mock()
                reply = response(name)
                reply.choices[0].message.tool_calls[0].function.arguments = json.dumps(args)
                create = client.chat.completions.create
                create.return_value = reply
                self.assertEqual(run_agent(client, prompt, preview=True), f"{name}({args})")
                schemas = create.call_args.kwargs["tools"]
                self.assertCountEqual(
                    [s["function"]["name"] for s in schemas], [case[1] for case in cases]
                )
        execute.assert_not_called()

    def test_listing_stdout(self):
        for verbose in (False, True):
            client = Mock()
            listing = response("get_files_info")
            listing.choices[0].message.tool_calls[0].function.arguments = '{"directory":"pkg"}'
            client.chat.completions.create.side_effect = [listing, response()]
            with redirect_stdout(io.StringIO()) as output:
                run_agent(client, "List pkg", verbose=verbose)
            self.assertIn("get_files_info", output.getvalue())
            if verbose:
                self.assertIn("get_files_info({'directory': 'pkg'})", output.getvalue())
                self.assertIn("-> ", output.getvalue())
            else:
                self.assertEqual(output.getvalue(), " - Calling function: get_files_info\n")

    def test_multiple_calls(self):
        client = Mock()
        create = client.chat.completions.create
        create.side_effect = [response("get_files_info", "write_file"), response()]
        self.assertEqual(run_agent(client, "list", build_tools()), "ok")
        messages = create.call_args.kwargs["messages"]
        self.assertEqual([m["tool_call_id"] for m in messages[-2:]], ["0", "1"])
        self.assertIn("main.py", messages[-2]["content"])
        self.assertIn("disabled", messages[-1]["content"])

    def test_default_history(self):
        client = Mock()
        create = client.chat.completions.create
        first = response("get_files_info", "get_file_content")
        first.choices[0].message.tool_calls[1].function.arguments = '{"file_path":"main.py"}'
        second = response("get_file_content")
        second.choices[0].message.tool_calls[0].id = "render"
        second.choices[0].message.tool_calls[0].function.arguments = '{"file_path":"pkg/render.py"}'
        create.side_effect = [first, second, response()]
        self.assertEqual(run_agent(client, "Explain rendering"), "ok")
        self.assertEqual(create.call_count, 3)
        requests = [call.kwargs["messages"] for call in create.call_args_list]
        self.assertEqual(list(map(len, requests)), [2, 5, 7])
        history = requests[-1]
        self.assertEqual(history[2], first.choices[0].message)
        self.assertEqual(history[5], second.choices[0].message)
        results = [history[i] for i in (3, 4, 6)]
        self.assertEqual([m["tool_call_id"] for m in results], ["0", "1", "render"])
        self.assertTrue(all(m["role"] == "tool" for m in results))
        self.assertIn("json.dumps", results[-1]["content"])

    def test_default_limit(self):
        client = Mock()
        create = client.chat.completions.create
        create.return_value = response("get_files_info")
        with redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, "20"):
            run_agent(client, "list")
        self.assertEqual(create.call_count, 20)

    def test_limit(self):
        client = Mock()
        client.chat.completions.create.return_value = response("get_files_info")
        with self.assertRaisesRegex(RuntimeError, "limite"):
            run_agent(client, "list", build_tools(), max_steps=2)
        self.assertEqual(client.chat.completions.create.call_count, 2)

    def test_invalid_arguments(self):
        for args in ("{", "[]", "{}", '{"file_path":42}',
                     '{"file_path":"x","working_directory":"/"}'):
            call = SimpleNamespace(id="abc", function=SimpleNamespace(
                name="get_file_content", arguments=args))
            self.assertTrue(call_function(call)["content"].startswith("Error:"))

    def test_unknown_function(self):
        call = response("unknown").choices[0].message.tool_calls[0]
        self.assertEqual(call_function(call), {
            "role": "tool", "tool_call_id": "0", "content": "Error: Unknown function: unknown",
        })

    def test_directory_override(self):
        call = response("get_file_content").choices[0].message.tool_calls[0]
        call.function.arguments = '{"file_path":"main.py","working_directory":"/"}'
        read = Mock(return_value="file text")
        with patch.dict("call_function.function_map", get_file_content=read):
            self.assertEqual(call_function(call)["content"], "file text")
        read.assert_called_once_with(working_directory="./calculator", file_path="main.py")

    @patch("main.call_function", return_value={"content": ""})
    def test_empty_result(self, dispatch):
        client = Mock()
        client.chat.completions.create.return_value = response("get_files_info")
        with self.assertRaisesRegex(RuntimeError, "vuoto"):
            run_agent(client, "List files")

    def test_tools(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            root.mkdir()
            (root / "link").symlink_to(tmp)
            tools = build_tools(True, True)
            for name, (fn, _) in tools.items():
                extra = ["text"] if name == "write_file" else []
                for path in ("../outside.py", "link/outside.py", "/tmp"):
                    self.assertIn("outside the permitted", fn(str(root), path, *extra))
            write = tools["write_file"][0]
            script = "print(2 + 3)"
            write(str(root), "sub/test.py", script)
            self.assertEqual(tools["get_file_content"][0](str(root), "sub/test.py"), script)
            self.assertEqual(tools["run_python_file"][0](str(root), "sub/test.py"), "STDOUT:\n5")
