import os
import re
from soderer_pytools.utilities import Utilities
from soderer_pytools.dialog.QuestionTerminalDialog import QuestionTerminalDialog

class ExistingFileTerminalDialog:
	def __init__(self, questionText:str, promptText:str=" > "):
		self._questionText = questionText
		self._promptText = promptText
		self._directory = Utilities.getUserHome()
		self._filenameFilterPatternString = None
		self._showSubDirectories = False
		self._showHidden = False
		self._defaultFileName = None

	def setDirectory(self, directory:str):
		if Utilities.isNotBlank(directory) and os.path.exists(directory) and os.path.isdir(directory):
			self._directory = directory
		else:
			raise Exception("Invalid base directory: " + str(directory))
		return self

	def setDefaultFileName(self, defaultFileName:str):
		if Utilities.isNotBlank(defaultFileName) and os.path.exists(os.path.join(self._directory, defaultFileName)):
			self._defaultFileName = defaultFileName
		else:
			raise Exception("Invalid default file path: " + str(defaultFileName))
		return self

	def setFilenameFilterPatternString(self, filenameFilterPatternString:str):
		self._filenameFilterPatternString = filenameFilterPatternString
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
		if self._filenameFilterPatternString is not None:
			filenameFilterPattern = re.compile(self._filenameFilterPatternString.replace(".", "\\.").replace("*", ".*").replace("?", "."))
		else:
			filenameFilterPattern = None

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
						if filenameFilterPattern is None or filenameFilterPattern.match(name):
							fileNames.append(name)

			hasParentDir = os.path.isdir(os.path.join(self._directory, os.pardir)) and not os.path.abspath(os.path.join(self._directory, os.pardir)) == self._directory
			additionalDirs = [".."] if hasParentDir else []

			subDirs = []
			if self._showSubDirectories:
				for directoryName in directoryNames:
					subDirs.append(directoryName)

			selectedItem = QuestionTerminalDialog(self._questionText + " (Current dir: " + str(self._directory) + ")", self._promptText) \
				.setSelectableItems(additionalDirs + subDirs + fileNames) \
				.setDefaultItem(self._defaultFileName) \
				.setAdditionalItemCheckMethod(os.path.isfile) \
				.setErrorTextForInvalidItems("Invalid file path") \
				.setGraphicSelection(True) \
				.show()
			if ".." == selectedItem or "../" == selectedItem or "..\\" == selectedItem:
				self._directory = os.path.abspath(os.path.join(self._directory, os.pardir))
			elif selectedItem in fileNames:
				return os.path.join(self._directory, selectedItem)
			elif os.path.isfile(os.path.join(self._directory, selectedItem)):
				return selectedItem
			elif os.path.isdir(os.path.join(self._directory, selectedItem)):
				self._directory = os.path.join(self._directory, selectedItem)
			else:
				self._directory = os.path.join(self._directory, selectedItem)
