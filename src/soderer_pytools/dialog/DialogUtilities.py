import time

from soderer_pytools.utilities import Utilities
from soderer_pytools.utilities.UserException import UserException

def flushStdInAndGetInput(promptText, selectableItems=None):
	try:
		from soderer_pytools.dialog import KeyCode

		print(promptText, end="", flush=True)
		inputString = ""
		cursorPosition = 0
		while True:
			keyPressed = KeyCode.waitAndGetNextKeyPressed()
			if keyPressed == "LEFT":
				if cursorPosition > 0:
					print("\b", end="", flush=True)
					cursorPosition -= 1
			elif keyPressed == "RIGHT":
				if cursorPosition < len(inputString):
					print(inputString[cursorPosition], end="", flush=True)
					cursorPosition += 1
			elif keyPressed == "UP":
				if selectableItems is not None:
					selectedIndex = None
					if inputString == "":
						selectedIndex = len(selectableItems) - 1
					else:
						for index, item in enumerate(selectableItems):
							if str(item).strip().lower() == inputString.strip().lower():
								if index == 0:
									selectedIndex = len(selectableItems) - 1
								else:
									selectedIndex = index - 1
								break
					if selectedIndex is not None:
						print("\b" * cursorPosition, end="", flush=True)
						print(" " * len(inputString), end="", flush=True)
						print("\b" * len(inputString), end="", flush=True)
						inputString = selectableItems[selectedIndex]
						print(inputString, end="", flush=True)
						cursorPosition = len(inputString)
			elif keyPressed == "DOWN":
				if selectableItems is not None:
					selectedIndex = None
					if inputString == "":
						selectedIndex = 0
					else:
						for index, item in enumerate(selectableItems):
							if str(item).strip().lower() == inputString.strip().lower():
								if index == len(selectableItems) - 1:
									selectedIndex = 0
								else:
									selectedIndex = index + 1
								break
					if selectedIndex is not None:
						print("\b" * cursorPosition, end="", flush=True)
						print(" " * len(inputString), end="", flush=True)
						print("\b" * len(inputString), end="", flush=True)
						inputString = selectableItems[selectedIndex]
						print(inputString, end="", flush=True)
						cursorPosition = len(inputString)
			elif keyPressed == "TAB":
				if selectableItems is not None:
					selectedStringPart = None
					if inputString == "":
						selectedStringPart = str(selectableItems[0])
					else:
						itemCandidates = []
						for index, item in enumerate(selectableItems):
							if str(item).strip().lower().startswith(inputString.strip().lower()):
								itemCandidates.append(str(item))
						if len(itemCandidates) > 0:
							if len(itemCandidates) == 1:
								selectedStringPart = itemCandidates[0]
							else:
								selectedStringPart = Utilities.getLongestCommonPrefix(itemCandidates)
					if selectedStringPart is not None:
						print("\b" * cursorPosition, end="", flush=True)
						print(" " * len(inputString), end="", flush=True)
						print("\b" * len(inputString), end="", flush=True)
						inputString = selectedStringPart
						print(inputString, end="", flush=True)
						cursorPosition = len(inputString)
			elif keyPressed == "BACKSPACE":
				if cursorPosition > 0:
					inputString = inputString[0:cursorPosition - 1] + inputString[cursorPosition:]
					print("\b" + inputString[cursorPosition - 1:] + " " + ("\b" * (len(inputString[cursorPosition - 1:]) + 1)), end="", flush=True)
					cursorPosition -= 1
			elif keyPressed == "DELETE":
				if cursorPosition < len(inputString):
					inputString = inputString[0:cursorPosition] + inputString[cursorPosition + 1:]
					print(inputString[cursorPosition:] + " " + ("\b" * (len(inputString[cursorPosition:]) + 1)), end="", flush=True)
			elif keyPressed == "HOME":
				print("\b" * cursorPosition, end="", flush=True)
				cursorPosition = 0
			elif keyPressed == "END":
				if cursorPosition < len(inputString):
					print(inputString[cursorPosition:], end="", flush=True)
					cursorPosition = len(inputString)
			elif keyPressed == "ESC":
				raise UserException("Cancelled by user")
			elif keyPressed == "ENTER":
				print()
				return inputString
			elif len(keyPressed) == 1:
				if cursorPosition < len(inputString):
					inputString = inputString[0:cursorPosition] + keyPressed + inputString[cursorPosition:]
					print(inputString[cursorPosition:] + ("\b" * len(inputString[cursorPosition:])), end="", flush=True)
				else:
					inputString += keyPressed
				print(keyPressed, end="", flush=True)
				cursorPosition += 1
	except ImportError as e:
		time.sleep(0.25)
		try:
			import sys, termios
			termios.tcflush(sys.stdin, termios.TCIOFLUSH)
			return input(promptText)
		except ImportError as e:
			import msvcrt
			while msvcrt.kbhit():
				msvcrt.getch()
			return input(promptText)

def flushStdInAndGetPassword(promptText, replacementChar="*"):
	try:
		from soderer_pytools.dialog import KeyCode

		print(promptText, end="", flush=True)
		inputString = ""
		cursorPosition = 0
		while True:
			keyPressed = KeyCode.waitAndGetNextKeyPressed()
			if keyPressed == "LEFT":
				if cursorPosition > 0:
					print("\b", end="", flush=True)
					cursorPosition -= 1
			elif keyPressed == "RIGHT":
				if cursorPosition < len(inputString):
					if replacementChar is not None:
						print(replacementChar * len(inputString[cursorPosition]), end="", flush=True)
					cursorPosition += 1
			elif keyPressed == "BACKSPACE":
				if cursorPosition > 0:
					inputString = inputString[0:cursorPosition - 1] + inputString[cursorPosition:]
					if replacementChar is not None:
						print("\b" + replacementChar * len(inputString[cursorPosition - 1:]) + " " + ("\b" * (len(inputString[cursorPosition - 1:]) + 1)), end="", flush=True)
					cursorPosition -= 1
			elif keyPressed == "DELETE":
				if cursorPosition < len(inputString):
					inputString = inputString[0:cursorPosition] + inputString[cursorPosition + 1:]
					if replacementChar is not None:
						print(replacementChar * len(inputString[cursorPosition:]) + " " + ("\b" * (len(inputString[cursorPosition:]) + 1)), end="", flush=True)
			elif keyPressed == "HOME":
				print("\b" * cursorPosition, end="", flush=True)
				cursorPosition = 0
			elif keyPressed == "END":
				if cursorPosition < len(inputString):
					print(replacementChar * len(inputString[cursorPosition:]), end="", flush=True)
					cursorPosition = len(inputString)
			elif keyPressed == "ESC":
				raise UserException("Cancelled by user")
			elif keyPressed == "ENTER":
				print()
				return inputString
			elif len(keyPressed) == 1:
				if cursorPosition < len(inputString):
					inputString = inputString[0:cursorPosition] + keyPressed + inputString[cursorPosition:]
					if replacementChar is not None:
						print(replacementChar * len(inputString[cursorPosition:]) + ("\b" * len(inputString[cursorPosition:])), end="", flush=True)
				else:
					inputString += keyPressed
				if replacementChar is not None:
					print(replacementChar, end="", flush=True)
				cursorPosition += 1
	except ImportError as e:
		time.sleep(0.25)
		try:
			import sys, termios
			from getpass import getpass
			termios.tcflush(sys.stdin, termios.TCIOFLUSH)
			return getpass(promptText)
		except ImportError as e:
			import msvcrt
			from getpass import getpass
			while msvcrt.kbhit():
				msvcrt.getch()
			return getpass(promptText)
