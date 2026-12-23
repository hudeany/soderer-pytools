import re

class Version:
	def __init__(self, majorVersion, minorVersion=None, microVersion=None, hotfixVersion=None):
		if majorVersion is None:
			raise Exception("Parameter majorVersion is None")
		elif not isinstance(majorVersion, int):
			raise Exception("Parameter majorVersion is not an int")
		if minorVersion is not None and not isinstance(minorVersion, int):
			raise Exception("Parameter minorVersion is not an int")
		if microVersion is not None and not isinstance(microVersion, int):
			raise Exception("Parameter microVersion is not an int")
		if hotfixVersion is not None and not isinstance(hotfixVersion, int):
			raise Exception("Parameter hotfixVersion is not an int")

		self._majorVersion = majorVersion
		self._minorVersion = minorVersion
		self._microVersion = microVersion
		self._hotfixVersion = hotfixVersion

	def __str__(self) -> str:
		versionText = str(self._majorVersion)
		if self._minorVersion is not None:
			versionText += "." + str(self._minorVersion)
		if self._microVersion is not None:
			versionText += "." + str(self._microVersion)
		if self._hotfixVersion is not None:
			versionText += "." + str(self._hotfixVersion)
		return versionText

	def __hash__(self):
		return self.__str__().__hash__()

	def __eq__(self, other):
		return Version.compareVersions(self, other) == 0

	def __ne__(self, other):
		return Version.compareVersions(self, other) != 0

	def __lt__(self, other):
		return Version.compareVersions(self, other) < 0

	def __le__(self, other):
		return Version.compareVersions(self, other) <= 0

	def __gt__(self, other):
		return Version.compareVersions(self, other) > 0

	def __ge__(self, other):
		return Version.compareVersions(self, other) >= 0

	def __repr__(self):
		return self.__str__()

	def getMajorVersion(self):
		return self._majorVersion
	def getMajorVersionNumber(self):
		return 0 if self._majorVersion is None else self._majorVersion
	def copyWithNewMajorVersion(self, majorVersion):
		if majorVersion is not None and not isinstance(majorVersion, int):
			raise Exception("Parameter for major version is not an int")
		else:
			return Version(majorVersion, self._minorVersion, self._microVersion, self._hotfixVersion)

	def getMinorVersion(self):
		return self._minorVersion
	def getMinorVersionNumber(self):
		return 0 if self._minorVersion is None else self._minorVersion
	def copyWithNewMinorVersion(self, minorVersion):
		if minorVersion is not None and not isinstance(minorVersion, int):
			raise Exception("Parameter for minor version is not an int")
		else:
			return Version(self._majorVersion, minorVersion, self._microVersion, self._hotfixVersion)

	def getMicroVersion(self):
		return self._microVersion
	def getMicroVersionNumber(self):
		return 0 if self._microVersion is None else self._microVersion
	def copyWithNewMicroVersion(self, microVersion):
		if microVersion is not None and not isinstance(microVersion, int):
			raise Exception("Parameter for micro version is not an int")
		else:
			return Version(self._majorVersion, self._minorVersion, microVersion, self._hotfixVersion)

	def getHotfixVersion(self):
		return self._hotfixVersion
	def getHotfixVersionNumber(self):
		return 0 if self._hotfixVersion is None else self._hotfixVersion
	def copyWithNewHotfixVersion(self, hotfixVersion):
		if hotfixVersion is not None and not isinstance(hotfixVersion, int):
			raise Exception("Parameter for hotfix version is not an int")
		else:
			return Version(self._majorVersion, self._minorVersion, self._microVersion, hotfixVersion)

	def compareTo(self, otherVersion):
		if otherVersion is None:
			raise Exception("Parameter otherVersion is None")
		elif not isinstance(otherVersion, Version):
			raise Exception("Parameter otherVersion is not a Version")
		else:
			return Version.compareVersions(self, otherVersion)

	def copyAndAddVersionValue(self, majorVersionAddValue=None, minorVersionAddValue=None, microVersionAddValue=None, hotfixVersionAddValue=None):
		if majorVersionAddValue is not None:
			if not isinstance(majorVersionAddValue, int):
				raise Exception("Parameter for majorAddValue is not an int")
			else:
				newMajorVersion = self.getMajorVersionNumber() + majorVersionAddValue
		else:
			newMajorVersion = self._majorVersion

		if minorVersionAddValue is not None:
			if not isinstance(minorVersionAddValue, int):
				raise Exception("Parameter for minorAddValue is not an int")
			else:
				newMinorVersion = self.getMinorVersionNumber() + minorVersionAddValue
		else:
			newMinorVersion = self._minorVersion

		if microVersionAddValue is not None:
			if not isinstance(microVersionAddValue, int):
				raise Exception("Parameter for microAddValue is not an int")
			else:
				newNicroVersion = self.getMicroVersionNumber() + microVersionAddValue
		else:
			newNicroVersion = self._microVersion

		if hotfixVersionAddValue is not None:
			if not isinstance(hotfixVersionAddValue, int):
				raise Exception("Parameter for hotfixAddValue is not an int")
			else:
				newHotfixVersion = self.getHotfixVersionNumber() + hotfixVersionAddValue
		else:
			newHotfixVersion = self._hotfixVersion

		return Version(newMajorVersion, newMinorVersion, newNicroVersion, newHotfixVersion)

	def copyAndSetVersionValue(self, majorVersionSetValue=None, minorVersionSetValue=None, microVersionSetValue=None, hotfixVersionSetValue=None):
		if majorVersionSetValue is not None:
			if not isinstance(majorVersionSetValue, int):
				raise Exception("Parameter for majorSetValue is not an int")
			else:
				newMajorVersion = majorVersionSetValue
		else:
			newMajorVersion = self._majorVersion

		if minorVersionSetValue is not None:
			if not isinstance(minorVersionSetValue, int):
				raise Exception("Parameter for minorSetValue is not an int")
			else:
				newMinorVersion = minorVersionSetValue
		else:
			newMinorVersion = self._minorVersion

		if microVersionSetValue is not None:
			if not isinstance(microVersionSetValue, int):
				raise Exception("Parameter for microSetValue is not an int")
			else:
				newNicroVersion = microVersionSetValue
		else:
			newNicroVersion = self._microVersion

		if hotfixVersionSetValue is not None:
			if not isinstance(hotfixVersionSetValue, int):
				raise Exception("Parameter for hotfixSetValue is not an int")
			else:
				newHotfixVersion = hotfixVersionSetValue
		else:
			newHotfixVersion = self._hotfixVersion

		return Version(newMajorVersion, newMinorVersion, newNicroVersion, newHotfixVersion)

	@staticmethod
	def compareVersions(version1, version2):
		"""
		Compare two version objects.
			returns -1 if version1 < version2 or version1 is None and version2 is not None
			returns 0 if version1 equals version2 or both version objects are None
			returns 1 if version1 > version2 or version2 is None and version1 is not None
		"""
		if version1 is None:
			if version2 is None:
				return 0
			else:
				return -1
		elif version2 is None:
			return 1
		elif not isinstance(version1, Version):
			raise Exception("Parameter version1 is not a Version")
		elif not isinstance(version2, Version):
			raise Exception("Parameter version2 is not a Version")
		else:
			version1Parts = [
				version1.getMajorVersionNumber(),
				version1.getMinorVersionNumber(),
				version1.getMicroVersionNumber(),
				version1.getHotfixVersionNumber()
			]

			version2Parts = [
				version2.getMajorVersionNumber(),
				version2.getMinorVersionNumber(),
				version2.getMicroVersionNumber(),
				version2.getHotfixVersionNumber()
			]

			for i in range(0, 4):
				if version1Parts[i] < version2Parts[i]:
					return -1
				elif version1Parts[i] > version2Parts[i]:
					return 1
			return 0

	@staticmethod
	def isVersionNumber(versionText):
		versionParts = versionText.split(".")
		if len(versionParts) > 4:
			return False
		for i in range(len(versionParts)):
			if not versionParts[i].isdigit():
				return False
		return True

	@staticmethod
	def parseVersionNumber(versionText):
		versionParts = versionText.split(".")
		if len(versionParts) > 4:
			raise Exception("Not a version: " + versionText)
		else:
			majorVersion = None
			minorVersion = None
			microVersion = None
			hotfixVersion = None
			for i in range(len(versionParts)):
				if not versionParts[i].isdigit():
					raise Exception("Not a version: " + versionText)
				elif i == 0:
					majorVersion = int(versionParts[i])
				elif i == 1:
					minorVersion = int(versionParts[i])
				elif i == 2:
					microVersion = int(versionParts[i])
				elif i == 3:
					hotfixVersion = int(versionParts[i])
			return Version(majorVersion, minorVersion, microVersion, hotfixVersion)

	@staticmethod
	def getFirstVersionStringFromText(text, minVersionPartsAmount=2):
		if not isinstance(minVersionPartsAmount, int):
			raise Exception("Parameter minVersionPartsAmount is not an int")
		elif minVersionPartsAmount < 1:
			raise Exception("Parameter minVersionPartsAmount must be at least 1, but was: " + str(minVersionPartsAmount))
		elif text is None:
			raise Exception("text is None")
		else:
			versionRegExpResult = re.findall("[0-9]+(?:\\.[0-9]+){" + str(minVersionPartsAmount - 1) + ",3}", text)
			if len(versionRegExpResult) > 0:
				return versionRegExpResult[0]
			else:
				return None

	@staticmethod
	def getFirstVersionFromText(text, minVersionPartsAmount=2):
		versionString = Version.getFirstVersionStringFromText(text, minVersionPartsAmount)
		if versionString is not None:
			return Version.parseVersionNumber(versionString)
		else:
			return None

	@staticmethod
	def getLatestVersionNumberText(versionTexts):
		"""
		Returns the text with the highest version number, or None if there is none.
		Texts, which are not exactly a version number (see isVersionNumber), are ignored.
		"""
		return max((versionText for versionText in versionTexts if Version.isVersionNumber(versionText)), key=Version.parseVersionNumber, default=None)

	@staticmethod
	def getLatestVersionFromTexts(texts, minVersionPartsAmount=2):
		"""
		Returns the highest version contained in any of the texts (see getFirstVersionFromText), or None if there is none.
		"""
		versions = [Version.getFirstVersionFromText(text, minVersionPartsAmount) for text in texts]
		return max((version for version in versions if version is not None), default=None)
