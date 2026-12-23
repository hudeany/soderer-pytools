import time
from soderer_pytools.utilities import Utilities
from soderer_pytools.utilities import Colors
from soderer_pytools.utilities.UserException import UserException
from typing import Callable

class QuestionTerminalDialog:
	def __init__(self, questionText:str, promptText:str=" > "):
		self._questionText = questionText
		self._promptText = promptText
		self._selectableItems = None
		self._defaultItem = None
		self._graphicSelection = False
		self._additionalItemCheckMethod = None
		self._errorTextForInvalidItems = "Invalid item"

	def setSelectableItems(self, selectableItems:list[str]):
		if selectableItems is not None:
			self._selectableItems = list(selectableItems)
			self._additionalItemCheckMethod = self._alwaysFalse
		return self

	def setDefaultItem(self, defaultItem:str):
		self._defaultItem = defaultItem
		return self

	def setGraphicSelection(self, graphicSelection:bool):
		if graphicSelection is None:
			raise Exception("Invalid graphicSelection value: None")
		else:
			self._graphicSelection = graphicSelection
			return self

	def setAdditionalItemCheckMethod(self, additionalItemCheckMethod:Callable):
		self._additionalItemCheckMethod = additionalItemCheckMethod
		return self

	def setAdditionalItemsAllowed(self, additionalItemsAllowed:bool):
		if additionalItemsAllowed:
			self._additionalItemCheckMethod = self._alwaysTrue
		else:
			self._additionalItemCheckMethod = None
		return self

	def setErrorTextForInvalidItems(self, errorText:str):
		self._errorTextForInvalidItems = errorText
		return self

	def _alwaysTrue(self, value):
		return True

	def _alwaysFalse(self, value):
		return False

	def show(self) -> str:
		try:
			from soderer_pytools.dialog import KeyCode

			selectedIndex = None
			repaintSelectableItems = False
			cursorPosition = 0
			inputString = ""
			if self._selectableItems is not None and self._defaultItem in self._selectableItems:
				inputString = self._defaultItem
				selectedIndex = self._selectableItems.index(inputString)
				cursorPosition = len(inputString)
				repaintSelectableItems = True

			if self._defaultItem is not None:
				print(self._questionText + " (Blank => \"" + str(self._defaultItem) + "\", Esc or \"Cancel\" => Cancel):")
			else:
				print(self._questionText + " (Esc or Blank => Cancel):")

			if self._selectableItems is not None:
				indexFormat = "{:" + str(len(str(len(self._selectableItems)))) + "d}"
				for index, selectableItem in enumerate(self._selectableItems):
					print("  " + indexFormat.format(index + 1) + ". " + selectableItem)
			print(self._promptText + inputString, end="", flush=True)

			while True:
				if self._graphicSelection:
					if repaintSelectableItems:
						print("\r", end="", flush=True)
						KeyCode.moveCursorUp(len(self._selectableItems))
						for index, selectableItem in enumerate(self._selectableItems):
							selectedColor = ""
							selectedColorReset = ""
							if selectedIndex is not None and index == selectedIndex:
								selectedColor = Colors.BACKGROUND_WHITE + Colors.BLACK
								selectedColorReset = Colors.DEFAULT + Colors.BACKGROUND_DEFAULT
							print("  " + indexFormat.format(index + 1) + ". " + selectedColor + selectableItem + selectedColorReset)
						repaintSelectableItems = False
						print(self._promptText + inputString, end="", flush=True)
						print("\b" * (len(inputString) - cursorPosition), end="", flush=True)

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
					if self._selectableItems is not None:
						repaintSelectableItems = True
						selectedIndex = None
						if inputString == "":
							selectedIndex = len(self._selectableItems) - 1
						else:
							for index, item in enumerate(self._selectableItems):
								if str(item).strip().lower() == inputString.strip().lower():
									if index == 0:
										selectedIndex = len(self._selectableItems) - 1
									else:
										selectedIndex = index - 1
									break
						if selectedIndex is not None:
							print("\b" * cursorPosition, end="", flush=True)
							print(" " * len(inputString), end="", flush=True)
							print("\b" * len(inputString), end="", flush=True)
							inputString = self._selectableItems[selectedIndex]
							print(inputString, end="", flush=True)
							cursorPosition = len(inputString)
				elif keyPressed == "DOWN":
					if self._selectableItems is not None:
						repaintSelectableItems = True
						selectedIndex = None
						if inputString == "":
							selectedIndex = 0
						else:
							for index, item in enumerate(self._selectableItems):
								if str(item).strip().lower() == inputString.strip().lower():
									if index == len(self._selectableItems) - 1:
										selectedIndex = 0
									else:
										selectedIndex = index + 1
									break
						if selectedIndex is not None:
							print("\b" * cursorPosition, end="", flush=True)
							print(" " * len(inputString), end="", flush=True)
							print("\b" * len(inputString), end="", flush=True)
							inputString = self._selectableItems[selectedIndex]
							print(inputString, end="", flush=True)
							cursorPosition = len(inputString)
				elif keyPressed == "TAB":
					if self._selectableItems is not None:
						repaintSelectableItems = True
						selectedStringPart = None
						if inputString == "":
							selectedStringPart = str(self._selectableItems[0])
						else:
							itemCandidates = []
							for index, item in enumerate(self._selectableItems):
								if str(item).strip().lower().startswith(inputString.strip().lower()):
									itemCandidates.append(str(item))
							if len(itemCandidates) > 0:
								if len(itemCandidates) == 1:
									selectedStringPart = itemCandidates[0]
								else:
									selectedStringPart = Utilities.getLongestCommonPrefix(itemCandidates)
									selectedIndex = None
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
						if selectedIndex is not None:
							repaintSelectableItems = True
							selectedIndex = None
				elif keyPressed == "DELETE":
					if cursorPosition < len(inputString):
						inputString = inputString[0:cursorPosition] + inputString[cursorPosition + 1:]
						print(inputString[cursorPosition:] + " " + ("\b" * (len(inputString[cursorPosition:]) + 1)), end="", flush=True)
						if selectedIndex is not None:
							repaintSelectableItems = True
							selectedIndex = None
				elif keyPressed == "HOME":
					print("\b" * cursorPosition, end="", flush=True)
					cursorPosition = 0
				elif keyPressed == "END":
					if cursorPosition < len(inputString):
						print(inputString[cursorPosition:], end="", flush=True)
						cursorPosition = len(inputString)
				elif keyPressed == "ESC":
					print()
					print(" " * len(self._promptText) + Colors.RED + "Cancelled by user" + Colors.RESET, end="", flush=True)
					KeyCode.clearRestOfCurrentLine()
					print()
					raise UserException("Cancelled by user")
				elif keyPressed == "ENTER":
					returnItem = self._checkForValidItem(inputString)
					if returnItem is None:
						# Invalid item
						print()
						KeyCode.clearCurrentLine()
						print(" " * len(self._promptText) + Colors.RED + self._errorTextForInvalidItems + ": " + inputString + Colors.RESET, end="", flush=True)
						KeyCode.clearRestOfCurrentLine()
						print("\r", end="", flush=True)
						KeyCode.moveCursorUp(1)
						print(self._promptText, end="", flush=True)
						cursorPosition = 0
					elif returnItem == "":
						print()
						print(" " * len(self._promptText) + Colors.RED + "Cancelled by user" + Colors.RESET, end="", flush=True)
						KeyCode.clearRestOfCurrentLine()
						print()
						raise UserException("Cancelled by user")
					else:
						if self._selectableItems is None:
							print("\r" + self._promptText + returnItem, end="", flush=True)
						print()
						KeyCode.clearRestOfCurrentLine()
						print()
						return returnItem
				elif len(keyPressed) == 1:
					inputString = inputString[0:cursorPosition] + keyPressed + inputString[cursorPosition:]
					print(inputString[cursorPosition:] + ("\b" * len(inputString[cursorPosition:])), end="", flush=True)
					print(keyPressed, end="", flush=True)
					cursorPosition += 1
					if selectedIndex is not None:
						repaintSelectableItems = True
						selectedIndex = None

				if self._selectableItems is not None and inputString in self._selectableItems:
					selectedIndex = self._selectableItems.index(inputString)
					repaintSelectableItems = True
		except ImportError as e:
			if self._defaultItem is not None:
				print(self._questionText + " (Blank => \"" + str(self._defaultItem) + "\", \"Cancel\" => Cancel):")
			else:
				print(self._questionText + " (Blank => Cancel):")

			time.sleep(0.25)

			try:
				import sys, termios
				termios.tcflush(sys.stdin, termios.TCIOFLUSH)
			except ImportError as e:
				import msvcrt
				while msvcrt.kbhit():
					msvcrt.getch()

			if self._selectableItems is not None:
					indexFormat = "{:" + str(len(str(len(self._selectableItems)))) + "d}"
					for index, selectableItem in enumerate(self._selectableItems):
						print("  " + indexFormat.format(index + 1) + ". " + selectableItem)

			while True:
				inputString = input(self._promptText)
				returnItem = self._checkForValidItem(inputString)
				if returnItem is None:
					# Invalid item
					print(" " * len(self._promptText) + Colors.RED + self._errorTextForInvalidItems + ": " + inputString + Colors.RESET)
					print()
				elif returnItem == "":
					print(" " * len(self._promptText) + Colors.RED + "Cancelled by user" + Colors.RESET)
					raise UserException("Cancelled by user")
				else:
					print()
					print()
					return returnItem

	def _checkForValidItem(self, inputString):
		if self._selectableItems is None:
			if "cancel" == inputString.strip().lower():
				# Cancelled
				return ""
			elif Utilities.isNotBlank(inputString):
				if self._additionalItemCheckMethod is not None:
					if self._additionalItemCheckMethod(inputString):
						return inputString
					else:
						# Invalid item
						return None
				else:
					return inputString
			elif self._defaultItem is not None:
				return self._defaultItem
			else:
				# Cancelled
				return ""
		else:
			if Utilities.isNotBlank(inputString):
				if inputString in self._selectableItems:
					return inputString
				elif inputString.isdigit():
					selectableItemIndex = int(inputString) - 1
					if 0 <= selectableItemIndex and selectableItemIndex < len(self._selectableItems):
						returnValue = self._selectableItems[selectableItemIndex]
						print(" (" + returnValue + ")", end="", flush=True)
						return returnValue
					else:
						# Invalid item
						return None
				elif self._additionalItemCheckMethod is not None:
					if self._additionalItemCheckMethod(inputString):
						return inputString
					else:
						# Invalid item
						return None
				elif "cancel" == inputString.strip().lower():
					# Cancelled
					return ""
				else:
					# Invalid item
					return None
			elif self._defaultItem is not None:
				return self._defaultItem
			else:
				# Cancelled
				return ""
