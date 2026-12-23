from soderer_pytools.utilities import Utilities
from soderer_pytools.utilities import Colors
from soderer_pytools.utilities import SpecialCharacters
from soderer_pytools.utilities.UserException import UserException

class MultiOptionTerminalDialog:
	def __init__(self, questionText:str, options:list[str], promptText:str=" > "):
		self._questionText = questionText
		self._options = list(options)
		self._promptText = promptText
		self._useSelectionText = "Use current selection"
		self._options.append(self._useSelectionText)
		self._selectedOptions = []
		self._graphicSelection = False
		self._errorTextForInvalidItems = "Invalid item"

	def setGraphicSelection(self, graphicSelection:bool):
		if graphicSelection is None:
			raise Exception("Invalid graphicSelection value: None")
		else:
			self._graphicSelection = graphicSelection
			return self

	def show(self) -> str:
		try:
			from soderer_pytools.dialog import KeyCode

			selectedIndex = None
			cursorPosition = 0
			inputString = ""
			cursorPosition = len(inputString)
			repaintSelectableItems = True

			print(self._questionText + " (Blank => Use current selection, Esc or \"Cancel\" => Cancel):")
			indexFormat = "{:" + str(len(str(len(self._options)))) + "d}"
			for index, selectableItem in enumerate(self._options):
				if self._useSelectionText == selectableItem:
					print("  " + indexFormat.format(index + 1) + ". " + selectableItem)
				else:
					print("  " + indexFormat.format(index + 1) + ". " + (SpecialCharacters.CHECKBOX_CHECKED if selectableItem in self._selectedOptions else SpecialCharacters.CHECKBOX_UNCHECKED) + " " + selectableItem)
			print(self._promptText + inputString, end="", flush=True)

			while True:
				if self._graphicSelection:
					if repaintSelectableItems:
						print("\r", end="", flush=True)
						KeyCode.moveCursorUp(len(self._options))
						for index, selectableItem in enumerate(self._options):
							selectedColor = ""
							selectedColorReset = ""
							if selectedIndex is not None and index == selectedIndex:
								selectedColor = Colors.BACKGROUND_WHITE + Colors.BLACK
								selectedColorReset = Colors.DEFAULT + Colors.BACKGROUND_DEFAULT
							if self._useSelectionText == selectableItem:
								print("  " + indexFormat.format(index + 1) + ". " + selectedColor + selectableItem + selectedColorReset)
							else:
								print("  " + indexFormat.format(index + 1) + ". " + (SpecialCharacters.CHECKBOX_CHECKED if selectableItem in self._selectedOptions else SpecialCharacters.CHECKBOX_UNCHECKED) + " " + selectedColor + selectableItem + selectedColorReset)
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
					if self._options is not None:
						repaintSelectableItems = True
						selectedIndex = None
						if inputString == "":
							selectedIndex = len(self._options) - 1
						else:
							for index, item in enumerate(self._options):
								if str(item).strip().lower() == inputString.strip().lower():
									if index == 0:
										selectedIndex = len(self._options) - 1
									else:
										selectedIndex = index - 1
									break
						if selectedIndex is not None:
							print("\b" * cursorPosition, end="", flush=True)
							print(" " * len(inputString), end="", flush=True)
							print("\b" * len(inputString), end="", flush=True)
							inputString = self._options[selectedIndex]
							print(inputString, end="", flush=True)
							cursorPosition = len(inputString)
				elif keyPressed == "DOWN":
					if self._options is not None:
						repaintSelectableItems = True
						selectedIndex = None
						if inputString == "":
							selectedIndex = 0
						else:
							for index, item in enumerate(self._options):
								if str(item).strip().lower() == inputString.strip().lower():
									if index == len(self._options) - 1:
										selectedIndex = 0
									else:
										selectedIndex = index + 1
									break
						if selectedIndex is not None:
							print("\b" * cursorPosition, end="", flush=True)
							print(" " * len(inputString), end="", flush=True)
							print("\b" * len(inputString), end="", flush=True)
							inputString = self._options[selectedIndex]
							print(inputString, end="", flush=True)
							cursorPosition = len(inputString)
				elif keyPressed == "TAB":
					if self._options is not None:
						repaintSelectableItems = True
						selectedStringPart = None
						if inputString == "":
							selectedStringPart = str(self._options[0])
						else:
							itemCandidates = []
							for index, item in enumerate(self._options):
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
					if Utilities.isBlank(inputString) or inputString == self._useSelectionText:
						print()
						print()
						return self._selectedOptions
					elif inputString in self._options:
						if inputString not in self._selectedOptions:
							self._selectedOptions.append(inputString)
						else:
							self._selectedOptions.remove(inputString)
						repaintSelectableItems = True
					elif inputString.strip().isdigit() and len(self._options) >= int(inputString.strip()):
						self._selectedOptions.append(self._options[int(inputString.strip()) - 1])
						inputString = ""
						cursorPosition = 0
						repaintSelectableItems = True
					else:
						# Invalid item
						print()
						KeyCode.clearCurrentLine()
						print(" " * len(self._promptText) + Colors.RED + self._errorTextForInvalidItems + ": " + inputString + Colors.RESET, end="", flush=True)
						KeyCode.clearRestOfCurrentLine()
						print("\r", end="", flush=True)
						KeyCode.moveCursorUp(1)
						print(self._promptText, end="", flush=True)
						cursorPosition = 0
				elif len(keyPressed) == 1:
					inputString = inputString[0:cursorPosition] + keyPressed + inputString[cursorPosition:]
					print(inputString[cursorPosition:] + ("\b" * len(inputString[cursorPosition:])), end="", flush=True)
					print(keyPressed, end="", flush=True)
					cursorPosition += 1
					if selectedIndex is not None:
						repaintSelectableItems = True
						selectedIndex = None

				if self._options is not None and inputString in self._options:
					selectedIndex = self._options.index(inputString)
					repaintSelectableItems = True
		except ImportError as e:
			print(self._questionText)
			for option in self._options:
				if Utilities.showDefaultNoQuestionDialog("Activate option '" + option + "'?"):
					self._selectedOptions.append(option)
			print()
			return self._selectedOptions
