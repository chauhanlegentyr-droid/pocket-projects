import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import todo_cli


class ItemsTest(unittest.TestCase):
    def test_add_appends_an_open_item(self) -> None:
        items: list[dict] = []
        todo_cli.add(items, "  buy milk ")
        self.assertEqual(items, [{"text": "buy milk", "done": False}])

    def test_add_rejects_empty_text(self) -> None:
        for text in ("", "   "):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    todo_cli.add([], text)

    def test_mark_done_and_remove_use_one_based_numbers(self) -> None:
        items = [{"text": "a", "done": False}, {"text": "b", "done": False}]
        todo_cli.mark_done(items, 2)
        self.assertEqual([item["done"] for item in items], [False, True])
        todo_cli.remove(items, 1)
        self.assertEqual(items, [{"text": "b", "done": True}])

    def test_numbers_outside_the_list_are_rejected(self) -> None:
        items = [{"text": "a", "done": False}]
        for number in (0, -1, 2):
            with self.subTest(number=number):
                with self.assertRaises(ValueError):
                    todo_cli.mark_done(items, number)
                with self.assertRaises(ValueError):
                    todo_cli.remove(items, number)
        self.assertEqual(len(items), 1)

    def test_format_items(self) -> None:
        self.assertEqual(todo_cli.format_items([]), "Nothing to do.")
        items = [{"text": "a", "done": True}, {"text": "b", "done": False}]
        self.assertEqual(todo_cli.format_items(items), "1. [x] a\n2. [ ] b")


class CommandLineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / "todo.json"

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = todo_cli.main(["--file", str(self.file), *args])
        return code, out.getvalue(), err.getvalue()

    def test_the_list_is_saved_between_runs(self) -> None:
        self.assertEqual(self.run_cli("add", "buy milk")[0], 0)
        self.assertEqual(self.run_cli("add", "call Asha")[0], 0)
        self.run_cli("done", "1")
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "1. [x] buy milk\n2. [ ] call Asha")

    def test_non_ascii_text_is_stored_as_written(self) -> None:
        self.run_cli("add", "दूध लाना")
        self.assertIn("दूध लाना", self.file.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8"))[0]["text"], "दूध लाना")

    def test_a_bad_number_is_an_error_and_changes_nothing(self) -> None:
        self.run_cli("add", "only item")
        before = self.file.read_text(encoding="utf-8")
        code, _, err = self.run_cli("done", "5")
        self.assertEqual(code, 2)
        self.assertIn("there is no item 5", err)
        self.assertEqual(self.file.read_text(encoding="utf-8"), before)

    def test_list_does_not_create_the_file(self) -> None:
        code, out, _ = self.run_cli("list")
        self.assertEqual((code, out.strip()), (0, "Nothing to do."))
        self.assertFalse(self.file.exists())

    def check_damaged_file(self, content: bytes) -> None:
        """Every command must report the damaged file and leave it as it was."""
        for args in (["list"], ["add", "x"], ["done", "1"], ["remove", "1"]):
            with self.subTest(content=content, args=args):
                self.file.write_bytes(content)
                code, out, err = self.run_cli(*args)
                self.assertEqual((code, out), (2, ""))
                self.assertEqual(err, f"error: {self.file} is not a valid to-do list\n")
                self.assertEqual(self.file.read_bytes(), content)

    def test_invalid_json_is_an_error_and_changes_nothing(self) -> None:
        for content in (b"{oops", b"", b"\xff\xfe"):
            self.check_damaged_file(content)

    def test_wrong_shape_is_an_error_and_changes_nothing(self) -> None:
        for content in (
            b'{"a": 1}',
            b"null",
            b'["buy milk"]',
            b'[{"text": "a"}]',
            b'[{"done": false}]',
            b'[{"text": 1, "done": false}]',
            b'[{"text": "a", "done": "no"}]',
            b'[{"text": "a", "done": false}, 5]',
        ):
            self.check_damaged_file(content)

    def test_clear_nothing_done(self) -> None:
        self.run_cli("add", "a")
        before = self.file.read_text(encoding="utf-8")
        code, out, _ = self.run_cli("clear")
        self.assertEqual((code, out.strip()), (0, "1. [ ] a"))
        self.assertEqual(self.file.read_text(encoding="utf-8"), before)

    def test_clear_all_done(self) -> None:
        self.run_cli("add", "a")
        self.run_cli("done", "1")
        code, out, _ = self.run_cli("clear")
        self.assertEqual((code, out.strip()), (0, "Nothing to do."))
        self.assertTrue(self.file.exists())
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8")), [])

    def test_clear_some_done(self) -> None:
        self.run_cli("add", "buy milk")
        self.run_cli("done", "1")
        self.run_cli("add", "call Asha")
        code, out, _ = self.run_cli("clear")
        self.assertEqual((code, out.strip()), (0, "1. [ ] call Asha"))
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8")), [{"text": "call Asha", "done": False}])


if __name__ == "__main__":
    unittest.main()