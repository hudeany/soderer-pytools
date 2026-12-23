import sys
import ctypes
from ctypes import wintypes

# Reads single key presses from the Windows console via ReadConsoleInputW.
# msvcrt.getwch() is not used, because it returns special keys as two codes ("\xe0" + "H" for UP),
# which cannot be distinguished reliably from the character "à" followed by "H".

_STD_INPUT_HANDLE = -10
_KEY_EVENT = 0x0001
_WAIT_OBJECT_0 = 0x00000000
_ENABLE_VIRTUAL_TERMINAL_INPUT = 0x0200
_SHIFT_PRESSED = 0x0010

# Windows virtual key codes of special keys
_VIRTUAL_KEYS = {
	0x08: "BACKSPACE",
	0x0D: "ENTER",
	0x1B: "ESC",
	0x21: "PAGEUP",
	0x22: "PAGEDOWN",
	0x23: "END",
	0x24: "HOME",
	0x25: "LEFT",
	0x26: "UP",
	0x27: "RIGHT",
	0x28: "DOWN",
	0x2D: "INSERT",
	0x2E: "DELETE",
	0x70: "F1",
	0x71: "F2",
	0x72: "F3",
	0x73: "F4",
	0x74: "F5",
	0x75: "F6",
	0x76: "F7",
	0x77: "F8",
	0x78: "F9",
	0x79: "F10",
	0x7A: "F11",
	0x7B: "F12",
}
_VK_TAB = 0x09

class _KEY_EVENT_RECORD(ctypes.Structure):
	_fields_ = [
		("bKeyDown", wintypes.BOOL),
		("wRepeatCount", wintypes.WORD),
		("wVirtualKeyCode", wintypes.WORD),
		("wVirtualScanCode", wintypes.WORD),
		("UnicodeChar", wintypes.WCHAR),
		("dwControlKeyState", wintypes.DWORD),
	]

class _EVENT_UNION(ctypes.Union):
	_fields_ = [
		("KeyEvent", _KEY_EVENT_RECORD),
		# Largest event record (MOUSE_EVENT_RECORD) has 16 bytes
		("_padding", ctypes.c_byte * 16),
	]

class _INPUT_RECORD(ctypes.Structure):
	_fields_ = [
		("EventType", wintypes.WORD),
		("Event", _EVENT_UNION),
	]

def decodeKeyEvent(virtualKeyCode:int, unicodeChar:str, controlKeyState:int):
	"""
	Returns the key name ("UP", "ENTER", ...) or the typed character for a key down event,
	or None for events without a result (e.g. pressing Shift alone or a dead key).
	"""
	if unicodeChar == "\x03":
		# Ctrl+C, if the console does not deliver it as signal
		raise KeyboardInterrupt()
	elif virtualKeyCode == _VK_TAB:
		return "BACKTAB" if controlKeyState & _SHIFT_PRESSED else "TAB"
	elif virtualKeyCode in _VIRTUAL_KEYS:
		return _VIRTUAL_KEYS[virtualKeyCode]
	elif unicodeChar is not None and unicodeChar != "\x00":
		return unicodeChar
	else:
		return None

def waitAndGetNextKeyPressed(hexCode=False) -> str:
	if not sys.stdin.isatty():
		raise Exception("Cannot get an interactive tty terminal session")

	kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
	inputHandle = kernel32.GetStdHandle(_STD_INPUT_HANDLE)

	# With "virtual terminal input" mode (may be left active by other programs) special keys would arrive as escape sequences
	originalMode = wintypes.DWORD()
	modeChanged = False
	if kernel32.GetConsoleMode(inputHandle, ctypes.byref(originalMode)) and originalMode.value & _ENABLE_VIRTUAL_TERMINAL_INPUT:
		kernel32.SetConsoleMode(inputHandle, originalMode.value & ~_ENABLE_VIRTUAL_TERMINAL_INPUT)
		modeChanged = True

	try:
		inputRecord = _INPUT_RECORD()
		numberOfEventsRead = wintypes.DWORD()
		while True:
			# Wait with timeout, so Python can handle Ctrl+C (KeyboardInterrupt) in between
			if kernel32.WaitForSingleObject(inputHandle, 100) != _WAIT_OBJECT_0:
				continue
			if not kernel32.ReadConsoleInputW(inputHandle, ctypes.byref(inputRecord), 1, ctypes.byref(numberOfEventsRead)):
				raise ctypes.WinError(ctypes.get_last_error())
			if numberOfEventsRead.value == 0 or inputRecord.EventType != _KEY_EVENT:
				continue

			keyEvent = inputRecord.Event.KeyEvent
			if not keyEvent.bKeyDown:
				continue

			keyPressed = decodeKeyEvent(keyEvent.wVirtualKeyCode, keyEvent.UnicodeChar, keyEvent.dwControlKeyState)
			if keyPressed is not None:
				if hexCode:
					return "{:04X}".format(keyEvent.wVirtualKeyCode) + ":" + keyPressed.encode("UTF-8").hex().upper()
				else:
					return keyPressed
	finally:
		if modeChanged:
			kernel32.SetConsoleMode(inputHandle, originalMode.value)

def clearCurrentLine():
	print("\033[2K", end="", flush=True)

def clearRestOfCurrentLine():
	print("\033[K", end="", flush=True)

def moveCursorUp(numberOfLines:int):
	print("\033[" + str(numberOfLines) + "A", end="", flush=True)
