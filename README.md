# ZeroScope File Manager (ZSFM)

A keyboard-driven terminal file manager for Linux, written in Python.

**Current version: 0.1.0**

## Features

- Navigate directories with the arrow keys.
- Open directories with Right Arrow or Enter; go to the parent with Left Arrow or Backspace.
- Browse using the permissions of the current Linux user.
- Toggle hidden files with `h`.
- Create an empty file in the current directory with `n`.
- Edit UTF-8 text files with `e`; save with `Ctrl+S` or `F2`, cancel with `Ctrl+Q`.
- Preview text files with `p`.
- Copy with `c`, move with `m`, rename with `r`.
- Delete with `d` after explicit confirmation.
- No root privileges required.

## Requirements

- Linux terminal with ncurses support
- Python 3.10 or newer

On minimal Debian/Ubuntu installations, install the matching `python3-curses` package if Python's curses module is missing.

## Installation

```bash
git clone https://github.com/ZeroScopeSolutions/ZeroScopeFileManager.git
cd ZeroScopeFileManager
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
zsfm
```

## Keyboard controls

| Key | Action |
|---|---|
| Up / Down | Move selection |
| Right Arrow / Enter | Open selected directory |
| Left Arrow / Backspace | Parent directory |
| `h` | Toggle hidden files |
| `n` | Create an empty file in current directory |
| `e` | Edit selected UTF-8 text file |
| `Ctrl+S` or `F2` | Save edits |
| `Ctrl+Q` | Cancel editing |
| `p` | Preview selected text file |
| `c` | Copy selected item (enter destination path) |
| `m` | Move selected item (enter destination path) |
| `r` | Rename selected item |
| `d` | Delete selected item (confirmation required) |
| `q` | Quit |

## Editor notes

The built-in editor supports UTF-8 text files and printable ASCII keystrokes, basic cursor movement, line breaks, Backspace, and Delete. Binary files and invalid UTF-8 files are rejected.

ZSFM disables terminal XON/XOFF flow control while running so `Ctrl+S` reaches the editor rather than pausing terminal output. The original terminal setting is restored on exit. `F2` is an alternative save shortcut. Before saving, ZSFM checks whether the file changed externally and asks before overwriting.

## Safety notes

- ZSFM does not elevate privileges. It can only access locations permitted to your Linux user.
- Avoid running it with `sudo`.
- Delete permanently removes the selected item. Check the selected name and confirm carefully.
- Copy and move refuse to overwrite an existing destination.
- File previews are bounded to 12 KB.

## Tests

```bash
python -m pip install -e ".[dev]"
pytest -q
```

## Project structure

```text
src/zsfm/
  __init__.py
  main.py
  interface.py
  filesystem.py
tests/
  test_filesystem.py
```

## Roadmap

- Dual-pane browsing
- Search
- Directory creation
- Improved copy/move destination picker
- File information dialog
- Configurable key bindings
- Debian package
