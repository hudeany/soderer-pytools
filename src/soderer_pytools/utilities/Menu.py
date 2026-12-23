import sys
import logging

from soderer_pytools.utilities import Colors
from soderer_pytools.utilities import Utilities
from soderer_pytools.dialog import DialogUtilities
from soderer_pytools.utilities.UserException import UserException

class Menu:
	menuHeaderMethod = None
	menuHeaderText = None

	messages = []
	warnings = []
	errors = []

	def __init__(self, title, description = None, availabilityCheckFunction = None):
		self.title = title
		self.description = description
		self.parentMenu: Menu = None
		self.subMenus: list[Menu] = []
		self.currentMenuIndex = -1
		self.availabilityCheckFunction = availabilityCheckFunction
		self.action = None
		self.actionParameters = None
		self.executeCommand = None

	def __str__(self):
		return self.title + " Menu"

	def setMenuHeaderMethod(self, menuHeaderMethod):
		self.menuHeaderMethod = menuHeaderMethod
		return self

	def setMenuHeaderText(self, menuHeaderText):
		self.menuHeaderText = menuHeaderText
		return self

	def setParentMenu(self, parentMenu):
		self.parentMenu = parentMenu
		return self

	def addSubMenu(self, subMenu):
		subMenu.setParentMenu(self)
		subMenu.setMenuHeaderMethod(self.menuHeaderMethod)
		subMenu.setMenuHeaderText(self.menuHeaderText)
		self.subMenus.append(subMenu)
		return subMenu

	def setAction(self, action):
		self.action = action
		return self

	def setExecuteCommand(self, executeCommand):
		self.executeCommand = executeCommand
		return self

	def getMessages(self):
		return self.messages

	def getWarnings(self):
		return self.warnings

	def getErrors(self):
		return self.errors

	def show(self, startMenu = None):
		while startMenu is not None:
			intermediateStartMenu = startMenu
			while intermediateStartMenu is not None and intermediateStartMenu != self:
				if intermediateStartMenu in self.subMenus:
					break
				else:
					intermediateStartMenu = intermediateStartMenu.parentMenu
			if intermediateStartMenu is not None and intermediateStartMenu != self:
				intermediateStartMenu.show(startMenu)
				startMenu = None
			else:
				break

		while True:
			Utilities.clearTerminalScreen()

			if self.menuHeaderText is not None:
				print(self.menuHeaderText)
			elif self.menuHeaderMethod is not None:
				print(self.menuHeaderMethod())

			if len(Menu.messages) > 0:
				for message in Menu.messages:
					print(Colors.BLUE + message + Colors.RESET)
				print()
			if len(Menu.warnings) > 0:
				for warning in Menu.warnings:
					print(Colors.YELLOW + warning + Colors.RESET)
				print()
			if len(Menu.errors) > 0:
				for error in Menu.errors:
					print(Colors.RED + error + Colors.RESET)
				print()

			Menu.messages = []
			Menu.warnings = []
			Menu.errors = []

			print(Colors.BOLD + "Current menu: " + self.title + Colors.RESET + "\n")

			try:
				if self.action is not None:
					self.actionParameters = self.action(self.actionParameters)
					if self.actionParameters is None:
						return
				else:
					if self.parentMenu is None:
						defaultMenuTitle = "Quit"
					else:
						defaultMenuTitle = "Back to " + self.parentMenu.title
					print("Please choose (Esc or Blank => " + defaultMenuTitle + "):")
					subMenuIndex = 0
					availableSubMenus = []

					maximumSubmenuTitleLength = 0
					for subMenu in self.subMenus:
						maximumSubmenuTitleLength = max(maximumSubmenuTitleLength, len(subMenu.title))

					indexFormat = "{:" + str(len(str(len(self.subMenus)))) + "d}"

					subMenuTitles = [defaultMenuTitle]
					for subMenu in self.subMenus:
						if subMenu.availabilityCheckFunction is None or subMenu.availabilityCheckFunction():
							subMenuIndex += 1
							descriptionPart = ""
							if Utilities.isNotBlank(subMenu.description):
								descriptionPart = " " + Colors.GREEN + "(" + subMenu.description + ")" + Colors.RESET
							print("  " + indexFormat.format(subMenuIndex) + ". " + subMenu.title + ((maximumSubmenuTitleLength - len(subMenu.title))*" ") + descriptionPart)
							availableSubMenus.append(subMenu)
						else:
							print("   (" + subMenu.title + ") " + Colors.YELLOW + "not available" + Colors.RESET)
						subMenuTitles.append(subMenu.title)
					print("  " + indexFormat.format(0) + ". " + defaultMenuTitle)

					choice = DialogUtilities.flushStdInAndGetInput(" > ", subMenuTitles)
					choice = choice.strip()

					if choice == "":
						Menu.messages.append("Cancelled by user")
						return
					elif choice.lower() == "q" or choice.lower() == "quit" or choice.lower() == "exit":
						Utilities.clearTerminalScreen()
						sys.exit(0)
					elif not choice.isdigit():
						subMenuToShow = None
						for subMenu in availableSubMenus:
							if subMenu.title.lower() == choice.lower():
								subMenuToShow = subMenu
								break
						if subMenuToShow is None:
							Menu.errors.append("Invalid input: " + choice)
							continue
						else:
							subMenuToShow.show()
					else:
						choiceInt = int(choice)
						if choiceInt == 0:
							return
						elif 1 <= choiceInt and choiceInt <= len(availableSubMenus):
							availableSubMenus[choiceInt - 1].show()
						else:
							Menu.errors.append("Invalid input: " + str(choiceInt))
			except UserException as e:
				if self.parentMenu is not None:
					self.parentMenu.getWarnings().append(str(e))
				return
			except Exception as e:
				if Utilities.isDebugMode():
					logging.exception("Error")
				if self.parentMenu is not None:
					self.parentMenu.getErrors().append("Exception: " + str(e))
				else:
					logging.exception("Error")
				return

	def executeCommands(self, cmdCommands):
		if cmdCommands is None:
			print(Colors.RED + "Empty commands for menu '" + self.title + "'" + Colors.RESET)
			sys.exit(1)
		elif len(cmdCommands) > 0:
			if self.executeCommand is not None:
				self.executeCommand(cmdCommands)
			elif self.subMenus is None or len(self.subMenus) == 0:
				print(Colors.RED + "Cannot find submenu for command in menu '" + self.title + "': " + cmdCommands[0] + Colors.RESET)
				sys.exit(1)
			else:
				subMenuToExecute = None
				for subMenu in self.subMenus:
					if subMenu.title == cmdCommands[0]:
						subMenuToExecute = subMenu
						break
				if subMenuToExecute is None:
					print(Colors.RED + "Cannot find submenu for command in menu '" + self.title + "': " + cmdCommands[0] + Colors.RESET)
					sys.exit(1)
				else:
					subMenuToExecute.executeCommands(cmdCommands[1:])
		else:
			self.show()
