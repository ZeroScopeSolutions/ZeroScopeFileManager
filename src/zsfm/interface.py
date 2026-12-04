"""Curses user interface for ZSFM."""
from __future__ import annotations

import curses
import stat
from pathlib import Path

from .filesystem import (
    copy_path, delete_path, list_entries, move_path, preview_text,
    readable_size, rename_path,
)


class FileManager:
    def __init__(self, screen):
        self.screen = screen
        self.current_dir = Path.home()
        self.entries: list[Path] = []
        self.selected = 0
        self.scroll = 0
        self.show_hidden = False
        self.status = "Ready"
        self.running = True
        self.refresh()

    def refresh(self):
        self.current_dir = self.current_dir.expanduser()
        try:
            self.current_dir = self.current_dir.resolve()
        except OSError:
            pass
        self.entries = list_entries(self.current_dir, self.show_hidden)
        self.selected = min(self.selected, max(0, len(self.entries) - 1))
        self.scroll = 0

    def selected_path(self) -> Path | None:
        if not self.entries:
            return None
        return self.entries[self.selected]

    def draw(self):
        self.screen.erase()
        height, width = self.screen.getmaxyx()
        if height < 8 or width < 50:
            self.screen.addnstr(0, 0, "Please enlarge the terminal (minimum 50x8).", max(1, width - 1))
            self.screen.refresh()
            return

        title = " ZeroScope File Manager (ZSFM) "
        self.screen.addnstr(0, 0, title.center(width), width - 1, curses.A_REVERSE)
        self.screen.addnstr(1, 1, f"Path: {self.current_dir}", width - 2, curses.A_BOLD)
        self.screen.addnstr(2, 1, "NAME".ljust(max(10, width - 25)) + "SIZE".rjust(12) + "  PERMISSIONS", width - 2, curses.A_UNDERLINE)

        list_top = 3
        list_bottom = height - 3
        visible = max(1, list_bottom - list_top)
        if self.selected < self.scroll:
            self.scroll = self.selected
        elif self.selected >= self.scroll + visible:
            self.scroll = self.selected - visible + 1

        for row, index in enumerate(range(self.scroll, min(len(self.entries), self.scroll + visible)), start=list_top):
            path = self.entries[index]
            try:
                is_dir = path.is_dir()
                mode = stat.filemode(path.lstat().st_mode)
            except OSError:
                is_dir, mode = False, "??????????"
            name = path.name + ("/" if is_dir else "")
            size = readable_size(path)
            line = name[:max(8, width - 30)].ljust(max(8, width - 30))
            line += size.rjust(10) + "  " + mode
            attr = curses.A_REVERSE if index == self.selected else curses.A_NORMAL
            if is_dir:
                attr |= curses.A_BOLD
            self.screen.addnstr(row, 1, line, width - 2, attr)

        self.screen.addnstr(height - 2, 1, self.status, width - 2)
        help_line = "↑/↓ Select  →/Enter Open  ←/Backspace Parent  h Hidden  n New  e Edit  p Preview  c Copy  m Move  r Rename  d Delete  q Quit"
        self.screen.addnstr(height - 1, 0, help_line, width - 1, curses.A_REVERSE)
        self.screen.refresh()

    def prompt(self, message: str) -> str:
        height, width = self.screen.getmaxyx()
        self.screen.addnstr(height - 2, 1, " " * max(1, width - 2), max(1, width - 2))
        self.screen.addnstr(height - 2, 1, message, max(1, width - 3), curses.A_BOLD)
        curses.echo()
        curses.curs_set(1)
        self.screen.refresh()
        try:
            value = self.screen.getstr(height - 2, min(width - 2, len(message) + 1), max(1, width - len(message) - 4))
            return value.decode("utf-8", errors="replace").strip()
        finally:
            curses.noecho()
            curses.curs_set(0)

    def confirm(self, message: str) -> bool:
        return self.prompt(f"{message} [y/N]: ").lower() == "y"

    def open_selected(self):
        path = self.selected_path()
        if path is None:
            return
        try:
            if path.is_dir():
                self.current_dir = path
                self.selected = 0
                self.refresh()
            else:
                self.status = f"Selected file: {path.name} (press p to preview, e to edit)"
        except OSError as exc:
            self.status = f"Cannot open: {exc}"

    def parent(self):
        parent = self.current_dir.parent
        if parent != self.current_dir:
            old_name = self.current_dir.name
            self.current_dir = parent
            self.refresh()
            for i, entry in enumerate(self.entries):
                if entry.name == old_name:
                    self.selected = i
                    break

    def preview(self):
        path = self.selected_path()
        if path is None:
            return
        try:
            content = preview_text(path)
        except OSError as exc:
            content = f"Unable to preview: {exc}"
        self.show_viewer(f"Preview: {path.name}", content)

    def show_viewer(self, title: str, content: str):
        lines = content.splitlines() or ["(empty)"]
        offset = 0
        while True:
            self.screen.erase()
            height, width = self.screen.getmaxyx()
            self.screen.addnstr(0, 0, title[:width - 1], width - 1, curses.A_REVERSE)
            for row, line in enumerate(lines[offset:offset + height - 2], start=1):
                self.screen.addnstr(row, 0, line, width - 1)
            self.screen.addnstr(height - 1, 0, "↑/↓ Scroll  q/Esc Close", width - 1, curses.A_REVERSE)
            self.screen.refresh()
            key = self.screen.getch()
            if key in (ord("q"), 27, curses.KEY_LEFT, 10, 13):
                break
            if key == curses.KEY_DOWN and offset < max(0, len(lines) - (height - 2)):
                offset += 1
            elif key == curses.KEY_UP:
                offset = max(0, offset - 1)

    def create_file(self):
        """Create an empty file in the current directory."""
        name = self.prompt("New file name: ")
        if not name:
            self.status = "Create cancelled."
            return
        if name in {".", ".."} or "/" in name or "\0" in name:
            self.status = "Enter a valid filename without directory separators."
            return
        target = self.current_dir / name
        try:
            with target.open("x", encoding="utf-8"):
                pass
            self.refresh()
            for index, entry in enumerate(self.entries):
                if entry == target:
                    self.selected = index
                    break
            self.status = f"Created {name}."
        except FileExistsError:
            self.status = f"{name} already exists; nothing was overwritten."
        except OSError as exc:
            self.status = f"Create failed: {exc}"

    def edit_file(self):
        """Open a selected UTF-8 text file in the built-in line editor."""
        path = self.selected_path()
        if path is None:
            return
        try:
            if path.is_dir():
                self.status = "Select a file, not a directory."
                return
            original = path.read_bytes()
            if b"\0" in original:
                self.status = "Binary files cannot be edited in the built-in editor."
                return
            text = original.decode("utf-8")
        except UnicodeDecodeError:
            self.status = "This file is not valid UTF-8 text and cannot be edited."
            return
        except OSError as exc:
            self.status = f"Cannot read file: {exc}"
            return

        lines = text.splitlines()
        if not lines:
            lines = [""]
        elif text.endswith("\n"):
            lines.append("")

        saved = self.run_text_editor(path, lines)
        if saved is None:
            self.status = "Edit cancelled; original file unchanged."
            return

        updated_text = "\n".join(saved)
        try:
            if path.read_bytes() != original:
                if not self.confirm("File changed outside ZSFM. Overwrite with your edits?"):
                    self.status = "Save cancelled; external changes preserved."
                    return
            path.write_text(updated_text, encoding="utf-8", newline="")
            self.refresh()
            self.status = f"Saved {path.name}."
        except OSError as exc:
            self.status = f"Save failed: {exc}"

    def run_text_editor(self, path: Path, lines: list[str]):
        """Minimal curses line editor. Returns edited lines, or None to cancel."""
        cursor_y = cursor_x = view_y = view_x = 0
        changed = False
        while True:
            self.screen.erase()
            height, width = self.screen.getmaxyx()
            if height < 6 or width < 30:
                self.screen.addnstr(0, 0, "Enlarge terminal to at least 30x6.", max(1, width - 1))
                self.screen.refresh()
                self.screen.getch()
                return None

            self.screen.addnstr(0, 0, f" Editing: {path.name} ".ljust(width - 1), width - 1, curses.A_REVERSE)
            body_height = height - 2
            if cursor_y < view_y:
                view_y = cursor_y
            elif cursor_y >= view_y + body_height:
                view_y = cursor_y - body_height + 1
            if cursor_x < view_x:
                view_x = cursor_x
            elif cursor_x >= view_x + width - 2:
                view_x = cursor_x - width + 3

            for row in range(body_height):
                line_index = view_y + row
                if line_index < len(lines):
                    self.screen.addnstr(row + 1, 0, lines[line_index][view_x:], width - 1)

            marker = "Modified" if changed else "Unmodified"
            self.screen.addnstr(height - 1, 0, f"{marker} | Ctrl+S/F2 Save | Ctrl+Q Cancel | Arrows Move | Enter New Line", width - 1, curses.A_REVERSE)
            self.screen.move(cursor_y - view_y + 1, min(max(0, cursor_x - view_x), width - 2))
            self.screen.refresh()

            key = self.screen.getch()
            if key in (19, curses.KEY_F(2)):
                return lines
            if key == 17:
                if changed and not self.confirm("Discard unsaved edits?"):
                    continue
                return None
            if key == curses.KEY_UP:
                cursor_y = max(0, cursor_y - 1)
                cursor_x = min(cursor_x, len(lines[cursor_y]))
            elif key == curses.KEY_DOWN:
                cursor_y = min(len(lines) - 1, cursor_y + 1)
                cursor_x = min(cursor_x, len(lines[cursor_y]))
            elif key == curses.KEY_LEFT:
                if cursor_x > 0:
                    cursor_x -= 1
                elif cursor_y > 0:
                    cursor_y -= 1
                    cursor_x = len(lines[cursor_y])
            elif key == curses.KEY_RIGHT:
                if cursor_x < len(lines[cursor_y]):
                    cursor_x += 1
                elif cursor_y < len(lines) - 1:
                    cursor_y += 1
                    cursor_x = 0
            elif key == curses.KEY_HOME:
                cursor_x = 0
            elif key == curses.KEY_END:
                cursor_x = len(lines[cursor_y])
            elif key in (curses.KEY_BACKSPACE, 127, 8):
                if cursor_x > 0:
                    lines[cursor_y] = lines[cursor_y][:cursor_x - 1] + lines[cursor_y][cursor_x:]
                    cursor_x -= 1
                    changed = True
                elif cursor_y > 0:
                    previous_length = len(lines[cursor_y - 1])
                    lines[cursor_y - 1] += lines.pop(cursor_y)
                    cursor_y -= 1
                    cursor_x = previous_length
                    changed = True
            elif key == curses.KEY_DC:
                if cursor_x < len(lines[cursor_y]):
                    lines[cursor_y] = lines[cursor_y][:cursor_x] + lines[cursor_y][cursor_x + 1:]
                    changed = True
                elif cursor_y < len(lines) - 1:
                    lines[cursor_y] += lines.pop(cursor_y + 1)
                    changed = True
            elif key in (10, 13, curses.KEY_ENTER):
                remainder = lines[cursor_y][cursor_x:]
                lines[cursor_y] = lines[cursor_y][:cursor_x]
                lines.insert(cursor_y + 1, remainder)
                cursor_y += 1
                cursor_x = 0
                changed = True
            elif 32 <= key <= 126:
                lines[cursor_y] = lines[cursor_y][:cursor_x] + chr(key) + lines[cursor_y][cursor_x:]
                cursor_x += 1
                changed = True

    def copy_or_move(self, operation: str):
        path = self.selected_path()
        if path is None:
            return
        destination_text = self.prompt(f"{operation.title()} {path.name} to (full destination path): ")
        if not destination_text:
            self.status = "Cancelled."
            return
        destination = Path(destination_text).expanduser()
        try:
            if operation == "copy":
                copy_path(path, destination)
            else:
                move_path(path, destination)
                self.refresh()
            self.status = f"{operation.title()} completed."
        except (OSError, ValueError) as exc:
            self.status = f"{operation.title()} failed: {exc}"

    def handle_key(self, key: int):
        if key == curses.KEY_UP:
            self.selected = max(0, self.selected - 1)
        elif key == curses.KEY_DOWN:
            self.selected = min(max(0, len(self.entries) - 1), self.selected + 1)
        elif key in (curses.KEY_RIGHT, 10, 13, curses.KEY_ENTER):
            self.open_selected()
        elif key in (curses.KEY_LEFT, curses.KEY_BACKSPACE, 127, 8):
            self.parent()
        elif key == ord("q"):
            self.running = False
        elif key == ord("h"):
            self.show_hidden = not self.show_hidden
            self.refresh()
            self.status = f"Hidden files {'shown' if self.show_hidden else 'hidden'}."
        elif key == ord("p"):
            self.preview()
        elif key == ord("n"):
            self.create_file()
        elif key == ord("e"):
            self.edit_file()
        elif key == ord("c"):
            self.copy_or_move("copy")
        elif key == ord("m"):
            self.copy_or_move("move")
        elif key == ord("r"):
            path = self.selected_path()
            if path:
                new_name = self.prompt(f"Rename {path.name} to: ")
                if new_name:
                    try:
                        rename_path(path, new_name)
                        self.refresh()
                        self.status = "Rename completed."
                    except (OSError, ValueError) as exc:
                        self.status = f"Rename failed: {exc}"
        elif key == ord("d"):
            path = self.selected_path()
            if path and self.confirm(f"Delete {path.name}? This cannot be undone"):
                try:
                    delete_path(path)
                    self.refresh()
                    self.status = "Deleted."
                except OSError as exc:
                    self.status = f"Delete failed: {exc}"

    def run(self):
        curses.curs_set(0)
        self.screen.keypad(True)
        while self.running:
            self.draw()
            self.handle_key(self.screen.getch())


def main(screen):
    FileManager(screen).run()
