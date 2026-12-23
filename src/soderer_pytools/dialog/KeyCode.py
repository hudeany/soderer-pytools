# Platform independent access to single key presses and terminal cursor control.
# Raises ImportError, if neither implementation is available, so callers can fall back to plain input().
import platform

if platform.system() == "Windows":
	from soderer_pytools.utilities import Utilities
	# Cursor movement and line clearing use ANSI escape sequences
	Utilities.enableAnsiTerminal()
	from soderer_pytools.dialog.KeyCodeWindows import waitAndGetNextKeyPressed, clearCurrentLine, clearRestOfCurrentLine, moveCursorUp
else:
	from soderer_pytools.dialog.KeyCodeUnix import waitAndGetNextKeyPressed, clearCurrentLine, clearRestOfCurrentLine, moveCursorUp
