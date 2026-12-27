"""A to-do list in the terminal, saved to a JSON file.

    python todo_cli.py add "buy milk"
    python todo_cli.py list
    python todo_cli.py done 1
    python todo_cli.py remove 1

The list lives in todo.json in the current folder. Use --file to pick another one.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_FILE = "todo.json"


def is_valid(items: object) -> bool:
    """Check for a list of objects with a text "text" and a true/false "done"."""
    return isinstance(items, list) and all(
        isinstance(item, dict)
        and isinstance(item.get("text"), str)
        and isinstance(item.get("done"), bool)
        for item in items
    )


def load(path: Path) -> list[dict]:
    """Read the saved items. A missing file is an empty list, a damaged one a ValueError."""
    if not path.exists():
        return []
    message = f"{path} is not a valid to-do list"
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:  # invalid JSON, or bytes that are not UTF-8 text
        raise ValueError(message) from error
    if not is_valid(items):
        raise ValueError(message)
    return items


def save(path: Path, items: list[dict]) -> None:
    path.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def add(items: list[dict], text: str) -> None:
    text = text.strip()
    if not text:
        raise ValueError("a to-do item cannot be empty")
    items.append({"text": text, "done": False})


def find(items: list[dict], number: int) -> dict:
    """Return the item with this 1-based number, or raise ValueError."""
    if not 1 <= number <= len(items):
        raise ValueError(f"there is no item {number} (the list has {len(items)})")
    return items[number - 1]


def mark_done(items: list[dict], number: int) -> None:
    find(items, number)["done"] = True


def remove(items: list[dict], number: int) -> None:
    find(items, number)
    del items[number - 1]


def format_items(items: list[dict]) -> str:
    if not items:
        return "Nothing to do."
    return "\n".join(
        f"{number}. [{'x' if item['done'] else ' '}] {item['text']}"
        for number, item in enumerate(items, 1)
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A to-do list in a JSON file.")
    parser.add_argument("--file", default=DEFAULT_FILE, help="where the list is saved")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="show every item")
    commands.add_parser("clear", help="remove all finished items")
    commands.add_parser("add", help="add an item").add_argument("text")
    commands.add_parser("done", help="mark an item as done").add_argument("number", type=int)
    commands.add_parser("remove", help="delete an item").add_argument("number", type=int)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.file)
    try:
        items = load(path)
        if args.command == "add":
            add(items, args.text)
        elif args.command == "done":
            mark_done(items, args.number)
        elif args.command == "remove":
            remove(items, args.number)
        elif args.command == "clear":
             items = [item for item in items if not item["done"]]    
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.command != "list":
        save(path, items)
    print(format_items(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
