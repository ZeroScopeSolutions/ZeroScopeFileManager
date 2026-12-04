"""Application entry point."""
import curses
import sys

try:
    import termios
except ImportError:  # pragma: no cover - non-POSIX fallback
    termios = None

from .interface import main as run_interface


def main():
    # Ctrl+S is commonly intercepted by terminal software flow control
    # (XOFF). Disable IXON so curses can receive Ctrl+S as a keypress.
    fd = None
    original_attrs = None
    if termios is not None and sys.stdin.isatty():
        try:
            fd = sys.stdin.fileno()
            original_attrs = termios.tcgetattr(fd)
            app_attrs = original_attrs.copy()
            app_attrs[0] &= ~termios.IXON
            termios.tcsetattr(fd, termios.TCSANOW, app_attrs)
        except (OSError, termios.error):
            fd = None
            original_attrs = None

    try:
        curses.wrapper(run_interface)
    except KeyboardInterrupt:
        pass
    finally:
        if fd is not None and original_attrs is not None:
            try:
                termios.tcsetattr(fd, termios.TCSANOW, original_attrs)
            except (OSError, termios.error):
                pass


if __name__ == "__main__":
    main()
