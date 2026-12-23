import fcntl
import sys
import os
import time
import tty
import termios

class _rawStdIn(object):
	def __init__(self, stream):
		self.stream = stream
		self.fd = self.stream.fileno()
	def __enter__(self):
		self.original_stty = termios.tcgetattr(self.stream)
		tty.setcbreak(self.stream)
	def __exit__(self, type, value, traceback):
		termios.tcsetattr(self.stream, termios.TCSANOW, self.original_stty)

class _nonblockingStdIn(object):
	def __init__(self, stream):
		self.stream = stream
		self.fd = self.stream.fileno()
	def __enter__(self):
		self.orig_fl = fcntl.fcntl(self.fd, fcntl.F_GETFL)
		fcntl.fcntl(self.fd, fcntl.F_SETFL, self.orig_fl | os.O_NONBLOCK)
	def __exit__(self, *args):
		fcntl.fcntl(self.fd, fcntl.F_SETFL, self.orig_fl)

def _decodeKeyCode(keycode:str) -> str:
	if keycode == "1B5B41":
		return "UP"
	elif keycode == "1B5B42":
		return "DOWN"
	elif keycode == "1B5B43":
		return "RIGHT"
	elif keycode == "1B5B44":
		return "LEFT"
	elif keycode == "1B":
		return "ESC"
	elif keycode == "0A":
		return "ENTER"
	elif keycode == "7F":
		return "BACKSPACE"
	elif keycode == "1B5B337E":
		return "DELETE"
	elif keycode == "1B5B48":
		return "HOME"
	elif keycode == "1B5B46":
		return "END"
	elif keycode == "1B5B327E":
		return "INSERT"
	elif keycode == "1B5B357E":
		return "PAGEUP"
	elif keycode == "1B5B367E":
		return "PAGEDOWN"
	elif keycode == "09":
		return "TAB"
	elif keycode == "1B5B5A":
		return "BACKTAB"
	elif keycode == "1B4F50":
		return "F1"
	elif keycode == "1B4F51":
		return "F2"
	elif keycode == "1B4F52":
		return "F3"
	elif keycode == "1B4F53":
		return "F4"
	elif keycode == "1B5B31357E":
		return "F5"
	elif keycode == "1B5B31377E":
		return "F6"
	elif keycode == "1B5B31387E":
		return "F7"
	elif keycode == "1B5B31397E":
		return "F8"
	elif keycode == "1B5B32307E":
		return "F9"
	elif keycode == "1B5B32317E":
		return "F10"
	#elif keycode == "1B5B32327E":
	#elif keycode == "1B5B32337E":
	#	return "F11"
	elif keycode == "1B5B32347E":
		return "F12"
	else:
		return bytes.fromhex(keycode).decode("UTF-8")

def waitAndGetNextKeyPressed(hexCode=False) -> str:
	if not sys.stdin.isatty():
		raise Exception("Cannot get an interactive tty terminal session")

	with _rawStdIn(sys.stdin):
		with _nonblockingStdIn(sys.stdin):
			while True:
				firstCode = sys.stdin.read(1)
				if firstCode:
					keyCodeHex = firstCode.encode("UTF-8").hex().upper()
					if keyCodeHex == "1B":
						nextCode = sys.stdin.read(1)
						while nextCode:
							keyCodeHex += nextCode.encode("UTF-8").hex().upper()
							nextCode = sys.stdin.read(1)
					return _decodeKeyCode(keyCodeHex) if not hexCode else keyCodeHex
				time.sleep(0.1)

def clearCurrentLine():
	# \033[<n>K Erases part of the line.
	#If n is 0 (or missing), clear from cursor to the end of the line.
	#If n is 1, clear from cursor to beginning of the line.
	#If n is 2, clear entire line. Cursor position does not change. 
	print("\033[2K", end="", flush=True)

def clearRestOfCurrentLine():
	# \033[<n>K Erases part of the line.
	#If n is 0 (or missing), clear from cursor to the end of the line.
	#If n is 1, clear from cursor to beginning of the line.
	#If n is 2, clear entire line. Cursor position does not change. 
	print("\033[K", end="", flush=True)

def moveCursorUp(numberOfLines:int):
	print("\033[" + str(numberOfLines) + "A", end="", flush=True)
