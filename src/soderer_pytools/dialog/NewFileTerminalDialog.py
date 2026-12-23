import os
from soderer_pytools.utilities import Utilities
from soderer_pytools.utilities import Colors
from soderer_pytools.dialog.QuestionTerminalDialog import QuestionTerminalDialog

class NewFileTerminalDialog:
	def __init__(self, questionText:str, promptText:str=" > "):
		self._questionText = questionText
		self._promptText = promptText
		self._directory = Utilities.getUserHome()
		self._proposedFilename = None
		self._showSubDirectories = False
		self._showHidden = False

	def setDirectory(self, directory:str):
		if Utilities.isNotBlank(directory) and os.path.exists(directory) and os.path.isdir(directory):
			self._directory = directory
		else:
			raise Exception("Invalid base directory: " + str(directory))
		return self

	def setProposedFilename(self, proposedFilename:str):
		if Utilities.isNotBlank(proposedFilename) and not os.path.exists(os.path.join(self._directory, proposedFilename)):
			self._proposedFilename = proposedFilename
		else:
			raise Exception("Invalid proposed filename: " + str(os.path.join(self._directory, proposedFilename)))
		return self

	def setShowSubDirectories(self, showSubDirectories:bool):
		if showSubDirectories is None:
			raise Exception("Invalid value for ShowSubDirectories: " + str(showSubDirectories))
		else:
			self._showSubDirectories = showSubDirectories
		return self

	def setHidden(self, showHidden:bool):
		if showHidden is None:
			raise Exception("Invalid value for ShowHidden: " + str(showHidden))
		else:
			self._showHidden = showHidden
		return self

	def show(self):
		while True:
			directoryNames = []
			fileNames = []
			names = os.listdir(self._directory)
			names.sort()
			for name in names:
				if not name.startswith(".") or self._showHidden:
					if os.path.isdir(os.path.join(self._directory, name)):
						directoryNames.append(name + "/")
					elif os.path.isfile(os.path.join(self._directory, name)):
						fileNames.append(name)

			hasParentDir = os.path.isdir(os.path.join(self._directory, os.pardir)) and not os.path.abspath(os.path.join(self._directory, os.pardir)) == self._directory
			additionalDirs = [".."] if hasParentDir else []

			subDirs = []
			if self._showSubDirectories:
				for directoryName in directoryNames:
					subDirs.append(directoryName)

			selectedItem = QuestionTerminalDialog(self._questionText + " (Current dir: " + str(self._directory) + ")", self._promptText) \
				.setSelectableItems(additionalDirs + subDirs + fileNames) \
				.setDefaultItem(self._proposedFilename) \
				.setAdditionalItemCheckMethod(self._notIsFile) \
				.setErrorTextForInvalidItems("Invalid file path") \
				.setGraphicSelection(True) \
				.show()
			if ".." == selectedItem or "../" == selectedItem or "..\\" == selectedItem:
				self._directory = os.path.abspath(os.path.join(self._directory, os.pardir))
			elif selectedItem in directoryNames:
				self._directory = os.path.join(self._directory, selectedItem)
			elif selectedItem not in fileNames and not os.path.isfile(os.path.join(self._directory, selectedItem)):
				return os.path.join(self._directory, selectedItem)
			else:
				print(" " * len(self._promptText) + Colors.RED + "File already exists" + ": " + selectedItem + Colors.RESET, end="", flush=True)

	def _notIsFile(self, filePath):
		return not os.path.isfile(os.path.join(self._directory, filePath))
