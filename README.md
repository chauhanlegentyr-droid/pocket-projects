# 02 · To-do list

> A to-do list in the terminal that remembers your items between runs.

## What you will learn

- `argparse` with sub-commands (`add`, `list`, `done`, `remove`, `clear`)
- Saving and loading JSON
- Returning an exit code instead of crashing on bad input

## Run it

```bash
python todo_cli.py add "buy milk"
python todo_cli.py add "call Asha"
python todo_cli.py done 1
python todo_cli.py list
1. [x] buy milk
2. [ ] call Asha