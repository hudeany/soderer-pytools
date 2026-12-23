import sys
import re
import os
import ssl
import datetime
import smtplib
import subprocess
import importlib
import hashlib
import logging
import urllib.request, urllib.error, urllib.parse
import base64
import json
import uuid
import socket
import ipaddress
import http.client
import platform
import tempfile
import time
import shutil
import glob
import stat
import getpass

from soderer_pytools.utilities import Colors
from soderer_pytools.utilities import SpecialCharacters

from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import COMMASPACE, formatdate

debugMode = False

def setDebugMode(value):
	global debugMode

	debugMode = value
	return debugMode

def isDebugMode():
	global debugMode

	return debugMode

def isWindows():
	return platform.system() == "Windows"

_ansiTerminalEnabled = False

def enableAnsiTerminal():
	"""
	Enables processing of ANSI escape sequences (colors, cursor movement) in the Windows console.
	Windows Terminal supports them by default, but the classic console host (cmd.exe, PowerShell window) needs this flag.
	On other systems nothing needs to be done.
	"""
	global _ansiTerminalEnabled

	if _ansiTerminalEnabled or not isWindows():
		return
	_ansiTerminalEnabled = True
	try:
		import ctypes
		from ctypes import wintypes

		kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
		ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
		for standardHandleId in (-11, -12): # STD_OUTPUT_HANDLE, STD_ERROR_HANDLE
			handle = kernel32.GetStdHandle(standardHandleId)
			mode = wintypes.DWORD()
			if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
				kernel32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING)
	except Exception:
		# Fallback: an empty "os.system" call also enables VT processing in the classic Windows console
		os.system("")

	# Emojis and box drawing characters must not crash output, when stdout is redirected to a non UTF-8 target
	for stream in (sys.stdout, sys.stderr):
		try:
			stream.reconfigure(errors="replace")
		except Exception:
			pass

def findExecutable(executableName, homeDirectory=None):
	"""
	Returns the full path of an executable or None if not found.
	With homeDirectory the executable is searched in "<homeDirectory>/bin" only, otherwise in PATH.
	On Windows the file extensions of PATHEXT (".exe", ".bat", ".cmd", ...) are respected,
	so "ant" finds "ant.bat" and "mvn" finds "mvn.cmd".
	"""
	if homeDirectory is None or homeDirectory == "":
		return shutil.which(executableName)
	else:
		return shutil.which(executableName, path=os.path.join(homeDirectory, "bin"))

def runAndGetOutput(command, timeoutInSeconds=60):
	"""
	Runs a command (list of arguments, no shell) and returns its combined stdout and stderr output as text, or None on error.
	"""
	try:
		result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=timeoutInSeconds)
		return result.stdout.decode("UTF-8", errors="replace").strip()
	except Exception:
		if isDebugMode():
			logging.exception("Cannot execute command: " + str(command))
		return None

def removeDirectory(directoryPath):
	"""
	Removes a directory recursively.
	On Windows git object files are read-only, which lets shutil.rmtree fail without resetting the file permissions first.
	"""
	def resetPermissionsAndRetry(function, path, excinfo):
		os.chmod(path, stat.S_IWRITE)
		function(path)

	if sys.version_info >= (3, 12):
		shutil.rmtree(directoryPath, onexc=resetPermissionsAndRetry)
	else:
		shutil.rmtree(directoryPath, onerror=resetPermissionsAndRetry)

def getPythonVersion():
	return str(sys.version_info.major) + "." + str(sys.version_info.minor) + "." + str(sys.version_info.micro)

def clearTerminalScreen():
	global debugMode

	if not debugMode:
		# Reset Terminal, so that back scrolling does not work
		print("\033c", end="", flush=True)
		os.system("cls" if isWindows() else "clear")

def downloadVersionInfo(versionInfoUrl):
	global debugMode

	versionInfo = {}
	if versionInfoUrl is not None:
		if debugMode:
			print("VersionInfoUrl: " + versionInfoUrl)

		with tempfile.TemporaryFile() as temporaryFileHandle:
			downloadPageResponse = None
			try:
				downloadPageResponse = openUrlConnection(versionInfoUrl)
				chunk_size = 8192
				while True:
					chunk = downloadPageResponse.read(chunk_size)

					if not chunk:
						break

					temporaryFileHandle.write(chunk)
			except Exception:
				errorText = "Download of version info failed"
				if debugMode:
					logging.exception(errorText + "\nUrl: " + str(versionInfoUrl))
					raise
				else:
					raise Exception(errorText)
			finally:
				if downloadPageResponse is not None:
					downloadPageResponse.close()

				temporaryFileHandle.seek(0)
				for line in temporaryFileHandle.read().decode("UTF-8").splitlines():
					line = line.strip()
					if line and not line.startswith("#") and ":" in line:
						indexOfNameSeparator = line.index(":")
						name = line[0:indexOfNameSeparator].strip()
						if " " in line[indexOfNameSeparator + 1:].strip():
							versionNumber = line[indexOfNameSeparator + 1:].strip().split(" ")[0]
							downloadLink = line[indexOfNameSeparator + 1:].strip().split(" ")[1]
						else:
							versionNumber = line[indexOfNameSeparator + 1:].strip()
							downloadLink = None
						versionInfo[name] = [versionNumber, downloadLink]
	return versionInfo

def openUrlConnection(url, timeout=5):
	return urllib.request.urlopen(url, timeout = timeout, context = ssl.create_default_context())

def executeHttpRequest(method, url, username=None, password=None, headers=None, parameters=None, timeout=5, outputFilePath=None):
	if username is not None:
		if headers is None:
			headers = {}
		base64Authstring = base64.b64encode(bytes(username + ":" + password, "UTF-8")).decode( "UTF-8")
		headers["Authorization"] = "Basic %s" % base64Authstring
	if parameters is not None:
		if method is None or "GET" == method:
			url = url + "?" + urllib.parse.urlencode(parameters)
			if headers is None:
				request = urllib.request.Request(url)
			else:
				request = urllib.request.Request(url, headers = headers)
		else:
			requestBodyData = urllib.parse.urlencode(parameters).encode( "UTF-8")
			if headers is None:
				request = urllib.request.Request(url, data = requestBodyData)
			else:
				request = urllib.request.Request(url, data = requestBodyData, headers = headers)
	else:
		if headers is None:
			request = urllib.request.Request(url)
		else:
			request = urllib.request.Request(url, headers = headers)
	if method is not None:
		request.method = method
	try:
		with urllib.request.urlopen(request, timeout = timeout, context = ssl.create_default_context()) as response:
			returnValues = {}
			if outputFilePath is not None and response.code == 200:
				with open(outputFilePath, "wb") as outputFileHandle:
					content = response.read()
					outputFileHandle.write(content)
				returnValues["responsebody"] = outputFilePath
			else:
				responseBody = response.read()
				if responseBody is not None:
					returnValues["responsebody"] = responseBody.decode( "UTF-8")
			returnValues["httpcode"] = response.code
			return returnValues
	except urllib.error.HTTPError as e:
		returnValues = {}
		returnValues["httpcode"] = e.code
		return returnValues

def uploadFile(url, username, password, localFilePath, headers=None, timeout=5):
	if username is not None:
		if headers is None:
			headers = {}
		base64Authstring = base64.b64encode(bytes(username + ":" + password, "UTF-8")).decode( "UTF-8")
		headers["Authorization"] = "Basic %s" % base64Authstring
	with open(localFilePath, 'rb') as fileHandle:
		request = urllib.request.Request(url, fileHandle, headers = headers)
		request.method = "POST"
		return urllib.request.urlopen(request, timeout = timeout, context = ssl.create_default_context())

def uploadFileByCurl(url, username, password, localFilePath):
	try:
		returnValue = os.system("curl -u " + username + ":" + password + " -T \"" + localFilePath + "\" " + url)
		return returnValue == 0
	except Exception:
		if isDebugMode():
			logging.exception("Cannot upload file '" + localFilePath + "' to url '" + url + "'")
		return False

def getDomainFromUrl(url):
	return urllib.parse.urlparse(url).netloc

def isBlank(text):
	return text is None or len(text.strip()) == 0

def isNotBlank(text):
	return not isBlank(text)

def readTextFile(filePath):
	with open(filePath, "r", encoding="UTF-8") as fileHandle:
		return fileHandle.read()

def readBinaryFile(filePath):
	with open(filePath, "rb") as fileHandle:
		return fileHandle.read()

# Checksum files expected next to each file in a Maven repository (algorithm name = file extension)
MAVEN_CHECKSUM_ALGORITHMS = ("md5", "sha1", "sha256", "sha512")

def getChecksums(data, algorithms=MAVEN_CHECKSUM_ALGORITHMS):
	"""
	Returns a dict: algorithm name -> hex digest of the given bytes.
	"""
	return {algorithm: hashlib.new(algorithm, data).hexdigest() for algorithm in algorithms}

def createChecksumFiles(filePath, targetDirectory, algorithms=MAVEN_CHECKSUM_ALGORITHMS):
	"""
	Creates '<filename>.<algorithm>' checksum files (Maven style: hex digest only) for the given file in the target directory and returns their paths.
	"""
	checksumFilePaths = []
	for algorithm, checksum in getChecksums(readBinaryFile(filePath), algorithms).items():
		checksumFilePath = os.path.join(targetDirectory, os.path.basename(filePath) + "." + algorithm)
		with open(checksumFilePath, "w", encoding="ascii", newline="") as checksumFile:
			checksumFile.write(checksum)
		checksumFilePaths.append(checksumFilePath)
	return checksumFilePaths

def addLinebreaksToText(text, maximumLineLength):
	return "\n".join([text[i:i + maximumLineLength] for i in range(0, len(text), maximumLineLength)])

def printError(message):
	sys.stderr.write(message)

def sslIsAvailable():
	try:
		import ssl
		return True
	except Exception:
		return False

def isModuleAvailable(moduleName):
	"""
	Returns True if the Python module can be imported. Installed but broken modules count as not available.
	"""
	try:
		importlib.import_module(moduleName)
		return True
	except Exception:
		return False

def createLink(referencedPath, linkPath, userName = None, groupName = None):
	os.symlink(referencedPath, linkPath)
	if groupName is not None or (userName is not None and userName != os.environ["USER"]):
		if groupName is not None:
			os.system("chown -h " + userName + ":" + groupName + " " + linkPath)
		else:
			os.system("chown -h " + userName + " " + linkPath)

def createDirectory(directoryPath, userName = None, groupName = None):
	os.mkdir(directoryPath)
	if groupName is not None or (userName is not None and userName != os.environ["USER"]):
		if groupName is not None:
			os.system("chown " + userName + ":" + groupName + " " + directoryPath)
		else:
			os.system("chown " + userName + " " + directoryPath)

def createDirectories(directoryPath, userName = None, groupName = None):
	os.makedirs(directoryPath)
	if groupName is not None or (userName is not None and userName != os.environ["USER"]):
		if groupName is not None:
			os.system("chown -R " + userName + ":" + groupName + " " + directoryPath)
		else:
			os.system("chown -R " + userName + " " + directoryPath)

def	createTextFile(textFilePath, textContent, textFileEncoding="UTF-8"):
	with open(textFilePath, "w", encoding=textFileEncoding) as textFileHandle:
		textFileHandle.write(textContent)

def	replaceInTextFile(textFilePath, textToReplace, textReplacement, textFileEncoding="UTF-8"):
	with open(textFilePath, "r", encoding=textFileEncoding) as textFileHandle:
		textContent = textFileHandle.read()
	textContent = textContent.replace(textToReplace, textReplacement)
	with open(textFilePath, "w", encoding=textFileEncoding) as textFileHandle:
		textFileHandle.write(textContent)

def printAlignedTable(headers, rows):
	# data must be cached for oracle, which allows iterating on rows only once
	dataRows = []
	for row in rows:
		dataRows.append(row)

	columnSizes = []
	for header in headers:
		columnSizes.append(len(header))
	for row in dataRows:
		for i in range(0, min(len(row), len(columnSizes))):
			columnSizes[i] = max(columnSizes[i], len(str(row[i])))
	headerLine = ""
	for i in range(0, len(columnSizes)):
		spacing = (" " * (columnSizes[i] - len(str(headers[i])) + 1))
		headerLine = headerLine + headers[i] + spacing
	print(headerLine)
	for row in dataRows:
		dataLine = ""
		for i in range(0, len(columnSizes)):
			spacing = (" " * (columnSizes[i] - len(str(row[i])) + 1))
			dataLine = dataLine + str(row[i]) + spacing
		print(dataLine)

def printTextInBox(text, boxChar=None):
	print(getTextInBox(text, boxChar))

def getTextInBox(textOrTextArray, boxChar=None, doubleOutterBorder=False):
	if boxChar is None:
		if doubleOutterBorder:
			cornerTopLeft = "╔"
			cornerTopRight = "╗"
			cornerBottomLeft = "╚"
			cornerBottomRight = "╝"
			frameLineHorizontal = "═"
			frameLineVertical = "║"
			frameLineHorizontalInside = "─"
			frameLineVerticalInside = "│"
			frameSplitLeft = "╟"
			frameSplitRight = "╢"
		else:
			cornerTopLeft = "┌"
			cornerTopRight = "┐"
			cornerBottomLeft = "└"
			cornerBottomRight = "┘"
			frameLineHorizontal = "─"
			frameLineVertical = "│"
			frameLineHorizontalInside = "─"
			frameLineVerticalInside = "│"
			frameSplitLeft = "├"
			frameSplitRight = "┤"
	else:
		cornerTopLeft = boxChar
		cornerTopRight = boxChar
		cornerBottomLeft = boxChar
		cornerBottomRight = boxChar
		frameLineHorizontal = boxChar
		frameLineVertical = boxChar
		frameLineHorizontalInside = boxChar
		frameLineVerticalInside = boxChar
		frameSplitLeft = boxChar
		frameSplitRight = boxChar

	if isinstance(textOrTextArray, str):
		maxTextSize = 0
		for line in textOrTextArray.splitlines():
			maxTextSize = max(maxTextSize, getTextDisplaySize(line.strip()))
		returnText = cornerTopLeft + frameLineHorizontal * (getTextDisplaySize(textOrTextArray) + 2) + cornerTopRight +"\n"
		for line in textOrTextArray.splitlines():
			textSize = getTextDisplaySize(line.strip())
			returnText += frameLineVertical + " " + line.strip() + (" " * (maxTextSize - textSize)) + " " + frameLineVertical +"\n"
		returnText += cornerBottomLeft + frameLineHorizontal * (getTextDisplaySize(textOrTextArray) + 2) + cornerBottomRight
		return returnText
	else:
		maxTextSize = 0
		for text in textOrTextArray:
			for line in text.splitlines():
				maxTextSize = max(maxTextSize, getTextDisplaySize(line.strip()))

		returnText = cornerTopLeft + frameLineHorizontal * (maxTextSize + 2) + cornerTopRight +"\n"
		for index, text in enumerate(textOrTextArray):
			if index > 0:
				returnText += frameSplitLeft + (frameLineHorizontalInside * (maxTextSize + 2)) + frameSplitRight +"\n"
			for line in text.splitlines():
				textSize = getTextDisplaySize(line.strip())
				returnText += frameLineVertical + " " + line.strip() + (" " * (maxTextSize - textSize)) + " " + frameLineVertical +"\n"
		returnText += cornerBottomLeft + frameLineHorizontal * (maxTextSize + 2) + cornerBottomRight
		return returnText

# Matches all ANSI CSI escape sequences, including combined attributes like "\033[1;32m"
ANSI_ESCAPE_PATTERN = re.compile("\\033\\[[0-9;?]*[A-Za-z]")

# Matches ANSI SGR sequences (colors and font attributes), including combined attributes like "\033[1;32m"
FONT_CONTROL_PATTERN = re.compile("\\033\\[[0-9;]*m")

def containsFontControlCharacter(text):
	return FONT_CONTROL_PATTERN.search(text) is not None

def removeAnsiEscapeSequences(text):
	if text is None:
		return None
	return ANSI_ESCAPE_PATTERN.sub("", text)

def getTextDisplaySize(text):
	"""
	Returns the number of terminal columns the text occupies.
	ANSI escape sequences are ignored, combining and zero-width characters count as 0,
	East Asian wide/fullwidth characters and emoji presentation sequences count as 2.
	On Windows the characters of SpecialCharacters.TWO_SIZE_SPECIAL_CHARACTERS also count as 2.
	Pure Python implementation, so no external process is started per call.
	"""
	if text is None:
		return 0

	import unicodedata

	visibleText = removeAnsiEscapeSequences(text)
	isWindows = platform.system() == "Windows"
	width = 0
	previousCharacterWidth = 0
	for character in visibleText:
		codePoint = ord(character)
		if codePoint == 0xFE0F:
			# Emoji variation selector: the preceding character is rendered as 2 columns wide emoji
			if previousCharacterWidth == 1:
				width += 1
				previousCharacterWidth = 2
			continue
		if codePoint in (0xFE0E, 0x200B, 0x200D):
			# Text variation selector, zero width space and zero width joiner take no space
			continue
		if unicodedata.combining(character) or unicodedata.category(character) in ("Mn", "Me", "Cf", "Cc"):
			continue
		if unicodedata.east_asian_width(character) in ("W", "F") or (isWindows and character in SpecialCharacters.TWO_SIZE_SPECIAL_CHARACTERS):
			previousCharacterWidth = 2
		else:
			previousCharacterWidth = 1
		width += previousCharacterWidth
	return width

def _getJavaVersionOutput(javaHome=None):
	javaExecutable = findExecutable("java", javaHome)
	if javaExecutable is None:
		return None
	else:
		return runAndGetOutput([javaExecutable, "-version"])

def checkJavaAvailable(javaHome):
	if javaHome is None or javaHome == "":
		return False
	else:
		output = _getJavaVersionOutput(javaHome)
		return output is not None and re.search('version "[^"]+"', output) is not None

def getJavaVersion(javaHome=None):
	output = _getJavaVersionOutput(javaHome)
	if output is None:
		return None
	else:
		match = re.search('version "([0-9]+(\\.[0-9]+)*)', output)
		return match.group(1) if match is not None else None

def getJavaVendor(javaHome=None):
	output = _getJavaVersionOutput(javaHome)
	if output is None:
		return None
	elif "openjdk" in output.lower():
		return "OpenJDK"
	else:
		return "Oracle"

def getJavaDistributor(javaHome=None):
	"""
	Returns the vendor of the Java build, e.g. "Ubuntu" or "Eclipse Adoptium", or None if it cannot be detected.
	"""
	javaExecutable = findExecutable("java", javaHome)
	if javaExecutable is None:
		return None
	else:
		output = runAndGetOutput([javaExecutable, "-XshowSettings:properties", "-version"])
		if output is None:
			return None
		else:
			match = re.search(r"^\s*java\.vendor\s*=\s*(\S.*?)\s*$", output, re.MULTILINE)
			return match.group(1) if match is not None else None

def getJavaVersionText(javaHome=None):
	"""
	Returns the Java version including its vendor, e.g. "25.0.5.1 (OpenJDK, Ubuntu)", or "No JAVA" if not available.
	"""
	javaVersionNumber = getJavaVersion(javaHome)
	if javaVersionNumber is None:
		return "No JAVA"

	details = [detail for detail in (getJavaVendor(javaHome), getJavaDistributor(javaHome)) if isNotBlank(detail)]
	# Avoid redundant texts like "Oracle, Oracle Corporation"
	if len(details) == 2 and details[0].lower() in details[1].lower():
		details.pop()
	return javaVersionNumber + (" (" + ", ".join(details) + ")" if details else "")

def getAntVersion(antHome=None):
	antExecutable = findExecutable("ant", antHome)
	if antExecutable is None:
		return None
	else:
		# Example output: "Apache Ant(TM) version 1.10.15 compiled on August 25 2024"
		output = runAndGetOutput([antExecutable, "-version"])
		if output is None:
			return None
		else:
			match = re.search("version ([0-9]+(\\.[0-9]+)+)", output)
			return match.group(1) if match is not None else None

def getMavenVersion(mvnHome=None):
	mvnExecutable = findExecutable("mvn", mvnHome)
	if mvnExecutable is None:
		return None
	else:
		# Example output: "Apache Maven 3.9.9 (8e8579a9e76f7d015ee5ec7bfcdc97d260186937)"
		output = runAndGetOutput([mvnExecutable, "-v"])
		if output is None:
			return None
		else:
			match = re.search("Apache Maven ([0-9]+(\\.[0-9]+)+)", output)
			return match.group(1) if match is not None else None

def getGitVersion():
	gitExecutable = findExecutable("git")
	if gitExecutable is None:
		return None
	else:
		# Example output: "git version 2.51.0"
		output = runAndGetOutput([gitExecutable, "--version"])
		if output is None:
			return None
		else:
			match = re.search("git version ([0-9]+(\\.[0-9]+)+)", output)
			return match.group(1) if match is not None else None

def checkTomcatAvailable(javaHome, catalinaHome):
	return catalinaHome is not None and catalinaHome != "" and os.path.isfile(catalinaHome + "/lib/catalina.jar")

def getTomcatVersion(javaHome, catalinaHome):
	if catalinaHome is None:
		return None
	elif not os.path.isdir(catalinaHome):
		return None
	elif not os.path.isfile(catalinaHome + "/lib/catalina.jar"):
		return None
	elif not checkJavaAvailable(javaHome):
		raise Exception("Java path is invalid for check of Tomcat version: " + str(javaHome))
	else:
		try:
			process = subprocess.Popen([javaHome + "/bin/java", "-cp", catalinaHome + "/lib/catalina.jar", "org.apache.catalina.util.ServerInfo"], stdout=subprocess.PIPE)
			processOutput, processError = process.communicate()
			if processOutput is not None:
				processOutput = processOutput.decode("UTF-8").strip()

			if processError is None and processOutput is not None:
				versionLineStartIndex = processOutput.index("Server number:")
				version = processOutput[versionLineStartIndex + 14:processOutput.index("\n", versionLineStartIndex + 14)].strip()
				return version
			else:
				return None
		except Exception:
			if isDebugMode():
				logging.exception("Cannot read TomcatVersion")
			return None

def getTomcatNativeVersion(tomcatNativePath):
	if tomcatNativePath is None:
		return None
	elif not os.path.isdir(tomcatNativePath):
		return None
	elif not os.path.isfile(tomcatNativePath + "/include/tcn_version.h"):
		if os.path.isfile(tomcatNativePath + "/lib/libtcnative-1.so"):
			nativeLibFileName = os.readlink(tomcatNativePath + "/lib/libtcnative-1.so")
			nativeLibVersion = nativeLibFileName.replace("libtcnative-1.so.0", "1")
			return nativeLibVersion
		else:
			return None
	else:
		try:
			majorVersion = None
			minorVersion = 0
			patchVersion = 0
			devVersion = 0

			with open(tomcatNativePath + "/include/tcn_version.h", "r", encoding="UTF-8") as versionFileHandle:
				for line in versionFileHandle:
					if line and line.startswith("#define TCN_MAJOR_VERSION"):
						majorVersion = line.strip()[25:].strip()
					elif line and line.startswith("#define TCN_MINOR_VERSION"):
						minorVersion = line.strip()[25:].strip()
					elif line and line.startswith("#define TCN_PATCH_VERSION"):
						patchVersion = line.strip()[25:].strip()
					elif line and line.startswith("#define TCN_IS_DEV_VERSION"):
						devVersion = line.strip()[26:].strip()

			if majorVersion is None:
				return None
			else:
				return majorVersion + "." + minorVersion + "." + patchVersion
		except Exception:
			if isDebugMode():
				logging.exception("Cannot read TomcatNativeVersion")
			return None

# Read the text value of a xml node
def getXmlNodeText(xmlNode):
	text = []
	for node in xmlNode.childNodes:
		if node.nodeType == node.TEXT_NODE:
			text.append(node.data)
	return "".join(text)

# Read a properties file (no comments read)
def readPropertiesFile(propertiesFilePath):
	properties = {}
	if os.path.isfile(propertiesFilePath):
		with open(propertiesFilePath, "r", encoding="UTF-8") as propertiesFileHandle:
			for line in propertiesFileHandle:
				line = line.strip()
				if line and not line.startswith("#") and "=" in line:
					name, value = line.split("=", 1)
					if value == "":
						properties[name.strip()] = None
					else:
						properties[name.strip()] = value.strip()
	return properties

# Write a properties file
# Any comments within the existing file should be preserved
def updatePropertiesFile(filePath, changedProperties, makePropertiesBashUseable = False):
	if os.path.isfile(filePath):
		with open(filePath, "r", encoding="UTF-8") as propertiesFileHandle:
			propertiesData = propertiesFileHandle.read()
	else:
		propertiesData = ""

	for key in changedProperties:
		propertiesNewData = ""
		foundKey = False
		for line in propertiesData.splitlines():
			if line and not line.startswith("#") and "=" in line:
				currentKey, value = line.split("=", 1)
				currentKey = currentKey.strip()
				value = value.strip()
				if currentKey == key:
					foundKey = True
					line = key + ("=" if makePropertiesBashUseable else " = ") + ("" if changedProperties[key] is None else str(changedProperties[key]))
			propertiesNewData = propertiesNewData + line + "\n"
		if not foundKey:
			propertiesNewData = propertiesNewData + key + ("=" if makePropertiesBashUseable else " = ") + ("" if changedProperties[key] is None else str(changedProperties[key])) + "\n"
		propertiesData = propertiesNewData

	with open(filePath, "w", encoding="UTF-8") as propertiesFileHandle:
		propertiesFileHandle.write(propertiesData)

def removeEntryFromPropertiesFile(filePath, removeKey, makePropertiesBashUseable = False):
	if os.path.isfile(filePath):
		with open(filePath, "r", encoding="UTF-8") as propertiesFileHandle:
			propertiesData = propertiesFileHandle.read()

		propertiesNewData = ""
		foundKey = False
		for line in propertiesData.splitlines():
			if line and not line.startswith("#") and "=" in line:
				currentKey, value = line.split("=", 1)
				currentKey = currentKey.strip()
				value = value.strip()
				if currentKey != removeKey:
					propertiesNewData = propertiesNewData + line + "\n"
			else:
				propertiesNewData = propertiesNewData + line + "\n"
		propertiesData = propertiesNewData

		with open(filePath, "w", encoding="UTF-8") as propertiesFileHandle:
			propertiesFileHandle.write(propertiesData)

# Read an environment properties file (like setenv.sh, no comments read, contains export commands)
def readEnvironmentPropertiesFile(propertiesFilePath):
	properties = {}
	if os.path.isfile(propertiesFilePath):
		with open(propertiesFilePath, "r", encoding="UTF-8") as propertiesFileHandle:
			for line in propertiesFileHandle:
				line = line.strip()
				if line and not line.startswith("#") and line.lower().startswith("export ") and "=" in line:
					line = line[7:].strip()
					name, value = line.split("=", 1)
					name = name.strip()
					value = value.strip()
					if value.startswith("\"") and value.endswith("\""):
						value = value[1:-1]
					if value == "":
						value = None
					properties[name] = value
	return properties

# Write an environment properties file (like setenv.sh, contains export commands)
# The optional additionalLines are appended unchanged, e.g. ["source $HOME/scripts/config.sh"]
def updateEnvironmentPropertiesFile(filePath, username, properties, additionalLines=None):
	propertiesData = ""

	for key in properties:
		if properties[key] is None:
			propertiesData = propertiesData + "export " + key + "=\n"
		else:
			propertiesData = propertiesData + "export " + key + "=\"" + str(properties[key]) + "\"\n"

	for additionalLine in additionalLines or []:
		propertiesData = propertiesData + additionalLine + "\n"

	with open(filePath, "w", encoding="UTF-8") as propertiesFileHandle:
		propertiesFileHandle.write(propertiesData)

	if username is not None and username != os.environ["USER"]:
		os.system("chown " + username + " " + filePath)
	os.system("chmod u+x " + filePath)

def encodeCSVLine(*values):
	returnString = ""
	csvSeparator = ";"
	csvTextDelimiter = "\""
	csvLineBreak = "\n"
	for value in values:
		valueString = str(value)
		if csvSeparator in valueString or csvTextDelimiter in valueString or csvLineBreak in valueString:
			valueString = csvTextDelimiter + valueString.replace(csvTextDelimiter, csvTextDelimiter + csvTextDelimiter) + csvTextDelimiter
		if len(returnString) > 0:
			returnString = returnString + csvSeparator
		returnString = returnString + valueString
	returnString = returnString + csvLineBreak
	return returnString

def walkSorted(directory):
	try:
		names = os.listdir(directory)
	except Exception:
		return
	names.sort()
	links = []
	dirs = []
	files = []

	for name in names:
		if os.path.islink(os.path.join(directory, name)):
			links.append(name)
		elif os.path.isdir(os.path.join(directory, name)):
			dirs.append(name)
		else:
			files.append(name)

	yield directory, links, dirs, files
	for dirName in dirs:
		for subDirectoryYield in walkSorted(os.path.join(directory, dirName)):
			yield subDirectoryYield

def zipFile(zipFilePath, filePathToAddToZipFile, password=""):
	if isNotBlank(password):
		bashCommand = "zip -P \"" + password + "\" \"" + zipFilePath + "\" \"" + filePathToAddToZipFile + "\" 1>/dev/null"
	else:
		bashCommand = "zip \"" + zipFilePath + "\" \"" + filePathToAddToZipFile + "\" 1>/dev/null"
	os.system(bashCommand)

def unzipFile(zipFilePath, directoryPathToExtractTo):
	if zipFilePath is None or zipFilePath.strip() == "":
		raise ValueError("Invalid empty parameter zipFilePath")
	elif directoryPathToExtractTo is None or directoryPathToExtractTo.strip() == "":
		raise ValueError("Invalid empty parameter directoryPathToExtractTo")
	elif directoryPathToExtractTo.endswith("/"):
		directoryPathToExtractTo = directoryPathToExtractTo[:-1]
	bashCommand = "unzip \"" + zipFilePath + "\" -d \"" + directoryPathToExtractTo + "/\" 1>/dev/null"
	os.system(bashCommand)

def unTarGzFile(tarGzFilePath, filePathToExtractTo, userName = None, groupName = None):
	if filePathToExtractTo.endswith("/"):
		filePathToExtractTo = filePathToExtractTo[:-1]

	if groupName is None and (userName is None or userName == os.environ["USER"]):
		bashCommand = "cd " + filePathToExtractTo + " && tar xfz \"" + tarGzFilePath + "\" -C \"" + filePathToExtractTo + "/\""
		os.system(bashCommand)
	else:
		with tempfile.TemporaryDirectory(prefix="soderer_pytools_") as tempdir:
			bashCommand = "tar xfz \"" + tarGzFilePath + "\" -C \"" + tempdir + "/\""
			os.system(bashCommand)

			if groupName is not None:
				# Without a username only the group is changed
				os.system("chown -R " + (userName or "") + ":" + groupName + " " + tempdir)
			else:
				os.system("chown -R " + userName + " " + tempdir)

			# Copy each entry separately to include hidden files, but not the permissions and owner of the temporary directory itself
			for entryName in os.listdir(tempdir):
				subprocess.run(["cp", "-rp", os.path.join(tempdir, entryName), filePathToExtractTo + "/"], check=True)

def unTarGzFileAsRoot(tarGzFilePath, filePathToExtractTo):
	if filePathToExtractTo.endswith("/"):
		filePathToExtractTo = filePathToExtractTo[:-1]

	bashCommand = "cd " + filePathToExtractTo + " && sudo tar xapf \"" + tarGzFilePath + "\" -C \"" + filePathToExtractTo + "/\""
	os.system(bashCommand)

def getSendmailVersion():
	try:
		try:
			sendmailPath = subprocess.check_output("which sendmail 2>/dev/null", shell=True).decode("UTF-8").strip()
		except Exception:
			sendmailPath = None
		if sendmailPath is None or sendmailPath == "":
			return None
		else:
			try:
				rpmPath = subprocess.check_output("which rpm 2>/dev/null", shell=True).decode("UTF-8").strip()
			except Exception:
				rpmPath = None

			if rpmPath is None or rpmPath == "":
				logging.exception("Cannot detect SendmailVersion: rpm is missing")
				return None
			else:
				allSendmailVersions = subprocess.check_output("rpm -qa | grep -i sendmail 2>/dev/null", shell=True).decode("UTF-8")
				versionMatch = re.search("sendmail-(\\d+\\.\\d+\\.\\d+)-.*", allSendmailVersions)
				if versionMatch:
					return versionMatch.group(1)
				else:
					return None
	except Exception:
		if isDebugMode():
			logging.exception("Cannot detect SendmailVersion")
		return None

def getPostfixVersion():
	try:
		try:
			postfixPath = subprocess.check_output("which postconf 2>/dev/null", shell=True).decode("UTF-8").strip()
		except Exception:
			postfixPath = None
		if postfixPath is None or postfixPath == "":
			return None
		else:
			postfixVersion = subprocess.check_output("postconf -d mail_version 2>/dev/null", shell=True).decode("UTF-8")
			versionMatch = re.search(".*(\\d+\\.\\d+\\.\\d+).*", postfixVersion)
			if versionMatch:
				return versionMatch.group(1)
			else:
				return None
	except Exception:
		if isDebugMode():
			logging.exception("Cannot detect PostfixVersion")
		return None

def hasRootPermissions():
	try:
		if isWindows():
			import ctypes
			return ctypes.windll.shell32.IsUserAnAdmin() != 0
		else:
			return os.getuid() == 0
	except Exception:
		return False

def isWritable(path):
	if os.path.isfile(path):
		with open(path, "a") as filehandle:
			return filehandle.writable()
	elif os.path.isdir(path):
		return os.access(path, os.W_OK)
	else:
		return False

def checkDownloadFileIsAvailable(fileUrl):
	downloadPageResponse = None
	try:
		downloadPageResponse = openUrlConnection(fileUrl)
		return True
	except urllib.error.HTTPError as e:
		if isDebugMode():
			logging.exception("Error")
		if e.code == 404:
			# File not found
			return False
		else:
			return False
	except Exception:
		if isDebugMode():
			logging.exception("Error")
		return False
	finally:
		if downloadPageResponse is not None:
			downloadPageResponse.close()

def removeContentFromFile(filePath, startSign, endSign=None):
	if os.path.isfile(filePath):
		if isBlank(startSign):
			raise Exception("Empty startSign")
		fileData = None
		startSignFound = False
		with open(filePath, "r", encoding="UTF-8") as fileHandle:
			fileData = fileHandle.read()
		startIndex = fileData.index(startSign)
		while startIndex > -1:
			startSignFound = True
			endIndex = -1
			if endSign is not None:
				endIndex = fileData.index(endSign, startIndex)
			if endIndex > -1:
				fileData = fileData[0:startIndex] + fileData[endIndex + len(endSign):]
			else:
				fileData = fileData[0:startIndex]
			startIndex = fileData.index(startSign)
		if startSignFound:
			with open(filePath, "w", encoding="UTF-8") as fileHandle:
				fileHandle.write(fileData)
		return startSignFound
	else:
		raise Exception("No such file: " + filePath)

def getMainVersionFromVersion(version):
	if version is None:
		return None
	else:
		versionParts = version.split(".")
		if len(versionParts) >= 2:
			return versionParts[0] + "." + versionParts[1]
		else:
			return version

def intersect(setsToIntersect):
	result = setsToIntersect[0]
	for i in range(1, len(setsToIntersect)):
		result = list(set(result) & set(setsToIntersect[i]))
	result.sort()
	return result

def removePrefix(inputString, prefix):
	if inputString is None:
		return None
	elif prefix and inputString.startswith(prefix):
		return inputString[len(prefix):]
	else:
		return inputString

def removeSuffix(inputString, suffix):
	if inputString is None:
		return None
	elif suffix and inputString.endswith(suffix):
		return inputString[:-len(suffix)]
	else:
		return inputString

def urlencodeFilePath(filePath):
	# Keeps '/' unchanged
	urlencodedFilePath = urllib.parse.quote(filePath)
	return urlencodedFilePath

def ping(hostname, timeoutInSeconds=5):
	if isWindows():
		command = ["ping", "-n", "1", "-w", str(timeoutInSeconds * 1000), hostname]
	else:
		command = ["ping", "-c", "1", "-W", str(timeoutInSeconds), hostname]
	try:
		return subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
	except Exception:
		return False

def pingPort(hostname, port, socketTimeoutInSeconds=5):
	try:
		socketConnection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
		socketConnection.settimeout(socketTimeoutInSeconds)
		socketConnection.connect((hostname, port))
		return True
	except socket.error as err:
		return False

def getJsonString(objectToSerialize):
	class SetEncoder(json.JSONEncoder):
		def default(self, obj):
			if isinstance(obj, set):
				return list(obj)
			else:
				return json.JSONEncoder.default(self, obj)

	jsonString = json.dumps(objectToSerialize, cls=SetEncoder)
	return jsonString

def decodeJsonString(jsonString):
	return json.loads(jsonString)

def getUuidString():
	return str(uuid.uuid4())

def sendEmail(senderAddress, recipientAddress, subject, body):
	import smtplib

	try:
		message = "From: " + senderAddress + "\n"\
			+ "To: " + recipientAddress + "\n"\
			+ "Subject: " + subject + "\n"\
			+ "\n"\
			+ body + "\n"
		smtpObj = smtplib.SMTP('localhost')
		smtpObj.sendmail(senderAddress, recipientAddress, message)
		print("Successfully sent email")
	except Exception:
		pass

def pause():
	print("Press ENTER to continue")
	input(" > ").strip()

def getHostname():
	# return os.uname()[1]  is not available on Windows
	return platform.node()
	
def getCpuTemperature():
	"""
	Returns the highest temperature of all available sensors or "n/a" if there is none.
	Uses the same sensor selection as the Ubuntu login message (landscape-sysinfo).
	"""
	for sensorFilePattern in ("/sys/class/hwmon/*/temp*_input", "/sys/class/thermal/*/temp"):
		temperatures = []
		for sensorFilePath in glob.glob(sensorFilePattern):
			try:
				with open(sensorFilePath, "r", encoding="UTF-8") as sensorFileHandle:
					temperatures.append(int(sensorFileHandle.read().strip()) / 1000.0)
			except (ValueError, OSError):
				# Some sensors exist, but cannot be read (e.g. disabled devices)
				pass
		if len(temperatures) > 0:
			return "{:.1f} °C".format(max(temperatures))
	return "n/a"

def getCpuTimes():
	"""
	Returns a list of cumulated CPU times, where index 3 + 4 are the idle times and the sum is the total time, or None if not available.
	"""
	if isWindows():
		try:
			import ctypes
			from ctypes import wintypes

			idleTime = wintypes.FILETIME()
			kernelTime = wintypes.FILETIME()
			userTime = wintypes.FILETIME()
			if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idleTime), ctypes.byref(kernelTime), ctypes.byref(userTime)):
				return None

			def toInt(fileTime):
				return (fileTime.dwHighDateTime << 32) | fileTime.dwLowDateTime

			idle = toInt(idleTime)
			# Kernel time includes the idle time
			busy = toInt(kernelTime) + toInt(userTime) - idle
			# Same layout as Linux /proc/stat: user nice system idle iowait
			return [busy, 0, 0, idle, 0]
		except Exception:
			return None
	else:
		try:
			with open("/proc/stat", "r", encoding="UTF-8") as procStatFileHandle:
				for line in procStatFileHandle:
					if line.startswith("cpu "):
						# Fields: user nice system idle iowait irq softirq steal guest guest_nice
						return [int(part) for part in line.split()[1:]]
		except Exception:
			pass
		return None

def getCpuUsage(intervalInSeconds=0.5):
	firstTimes = getCpuTimes()
	if firstTimes is None:
		return -1.0

	time.sleep(intervalInSeconds)

	secondTimes = getCpuTimes()
	if secondTimes is None:
		return -1.0

	firstIdle = firstTimes[3] + firstTimes[4]
	secondIdle = secondTimes[3] + secondTimes[4]

	totalDelta = sum(secondTimes) - sum(firstTimes)
	idleDelta = secondIdle - firstIdle

	if totalDelta <= 0:
		return 0.0
	else:
		return (1 - (idleDelta / totalDelta)) * 100

def getColoredPercentageText(percentage, warningLimit, criticalLimit):
	"""
	Returns the percentage as text, e.g. "42.0 %", colored green, yellow (warning) or red (critical).
	If criticalLimit is lower than warningLimit, low values are critical (e.g. free diskspace), otherwise high values (e.g. CPU usage).
	"""
	if criticalLimit < warningLimit:
		isCritical = percentage < criticalLimit
		isWarning = percentage < warningLimit
	else:
		isCritical = percentage > criticalLimit
		isWarning = percentage > warningLimit

	if isCritical:
		color = Colors.RED
	elif isWarning:
		color = Colors.YELLOW
	else:
		color = Colors.GREEN
	return color + "{:.1f} %".format(percentage) + Colors.RESET

def getLocalIpv4Address():
	try:
		with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udpSocket:
			# No data is sent by connecting a UDP socket, it only selects the outgoing network interface
			udpSocket.connect(("192.0.2.1", 1))
			return udpSocket.getsockname()[0]
	except Exception:
		try:
			return socket.gethostbyname(getHostname())
		except Exception:
			return "n/a"

def getLocalIpv6Address():
	try:
		with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as udpSocket:
			# No data is sent by connecting a UDP socket, it only selects the outgoing network interface
			udpSocket.connect(("2001:db8::1", 1))
			return udpSocket.getsockname()[0]
	except Exception:
		try:
			result = socket.getaddrinfo(getHostname().split('.')[0], 1, socket.AF_INET6)
			return result[0][4][0]
		except Exception:
			return "n/a"

def getExternalIpv4Address(serviceUrl, timeoutInSeconds=2):
	"""
	Returns the public IPv4 address, which is visible in the internet, or "n/a" if not available.
	Because of NAT this address is not known by the local system, so an external service must be asked for it.
	The service must answer with the plain address text. Redirects are not followed.
	"""
	connection = None
	try:
		url = urllib.parse.urlsplit(serviceUrl)
		connectionClass = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
		# The IPv4 source address enforces an IPv4 connection, even if the server is also reachable by IPv6
		connection = connectionClass(url.hostname, url.port, timeout=timeoutInSeconds, source_address=("0.0.0.0", 0))
		connection.request("GET", url.path or "/")
		response = connection.getresponse()
		if response.status != 200:
			raise Exception("Unexpected HTTP status " + str(response.status) + " of " + serviceUrl)
		return str(ipaddress.IPv4Address(response.read(100).decode("UTF-8").strip()))
	except Exception:
		if isDebugMode():
			logging.exception("Cannot detect external IPv4 address")
		return "n/a"
	finally:
		if connection is not None:
			connection.close()

def _getOutgoingIpv6Address(targetAddress, expectedNetwork):
	"""
	Returns the local IPv6 address the operating system selects for connections to targetAddress,
	or None if there is no such address or it is not part of expectedNetwork.
	"""
	try:
		with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as udpSocket:
			# No data is sent by connecting a UDP socket, it only selects the outgoing network interface
			udpSocket.connect((targetAddress, 1))
			address = udpSocket.getsockname()[0]
		return address if ipaddress.ip_address(address) in ipaddress.ip_network(expectedNetwork) else None
	except Exception:
		return None

def getGlobalIpv6Address():
	"""
	Returns the global unicast address (GUA, 2000::/3), which is routed in the internet, or "n/a" if not available.
	"""
	return _getOutgoingIpv6Address("2001:db8::1", "2000::/3") or "n/a"

def getUniqueLocalIpv6Address():
	"""
	Returns the unique local address (ULA, fc00::/7), which is only valid in the local network, or "n/a" if not available.
	"""
	# For an ULA target the operating system prefers an ULA as source address (RFC 6724)
	return _getOutgoingIpv6Address("fd00::1", "fc00::/7") or "n/a"

def isRebootRequired():
	"""
	Returns True if a system restart is needed to complete installed updates (Debian and Ubuntu only).
	"""
	return os.path.isfile("/var/run/reboot-required")

def getUptimeText():
	"""
	Returns the time since the last system start, e.g. "12 days, 03:45", or "n/a" if not available (e.g. on Windows).
	"""
	try:
		with open("/proc/uptime", "r", encoding="UTF-8") as uptimeFileHandle:
			minutes = int(float(uptimeFileHandle.read().split()[0])) // 60
		days = minutes // (24 * 60)
		timeText = "{:02d}:{:02d}".format(minutes // 60 % 24, minutes % 60)
		return (str(days) + (" day, " if days == 1 else " days, ") if days > 0 else "") + timeText
	except Exception:
		return "n/a"

def getLocalTimeText():
	"""
	Returns the current local date and time including the time zone, e.g. "22.12.2026 17:35:10 (CET, UTC+01:00)".
	"""
	now = datetime.datetime.now().astimezone()
	offset = now.strftime("%z")
	return now.strftime("%d.%m.%Y %H:%M:%S") + " (" + str(now.tzname()) + ", UTC" + offset[:3] + ":" + offset[3:5] + ")"

def _getCommandOutput(command, timeoutInSeconds=5):
	"""
	Returns the stdout output of a command (list of arguments, no shell) as text, or None on error or non-zero exit code.
	"""
	try:
		result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=timeoutInSeconds, check=True)
		return result.stdout.decode("UTF-8", errors="replace")
	except Exception:
		if isDebugMode():
			logging.exception("Cannot execute command: " + str(command))
		return None

def _getLoggedInUsersByLoginctl():
	loginctlExecutable = findExecutable("loginctl")
	if loginctlExecutable is None:
		return None
	sessionList = _getCommandOutput([loginctlExecutable, "list-sessions", "--no-legend", "--no-pager"])
	if sessionList is None:
		return None
	usernames = []
	for line in sessionList.splitlines():
		if isBlank(line):
			continue
		# A session may have been closed in the meantime, then there is no output
		sessionData = _getCommandOutput([loginctlExecutable, "show-session", line.split()[0], "--property=Name", "--property=Class", "--property=State"])
		properties = dict(entry.split("=", 1) for entry in (sessionData or "").splitlines() if "=" in entry)
		# Ignore background services, login screens and sessions, which are already logged out
		if properties.get("Class", "").startswith("user") and properties.get("State") != "closing" and isNotBlank(properties.get("Name")):
			usernames.append(properties["Name"])
	return usernames

def _getLoggedInUsersByWho():
	whoExecutable = findExecutable("who")
	output = None if whoExecutable is None else _getCommandOutput([whoExecutable])
	return None if output is None else [line.split()[0] for line in output.splitlines() if isNotBlank(line)]

def getLoggedInUsers():
	"""
	Returns the usernames of all current login sessions, or None if not available (e.g. on Windows).
	A user with multiple sessions is included multiple times.
	"""
	if isWindows():
		return None
	# "who" depends on the file /run/utmp, which is not maintained on all systems, so systemd-logind is asked first
	usernames = _getLoggedInUsersByLoginctl()
	return usernames if usernames else _getLoggedInUsersByWho()

def getCurrentUsername():
	try:
		return os.getlogin()
	except Exception:
		# os.getlogin() fails without a controlling terminal (e.g. cron, some IDEs)
		return getpass.getuser()

def getUserHome(username=None):
	if username is None or username == "" or username == getCurrentUsername():
		return os.path.expanduser("~")
	else:
		return os.path.expanduser("~" + username)

def getOperatingSystemVersion():
	if os.path.isfile("/etc/os-release"):
		osProperties = readPropertiesFile("/etc/os-release")
		return osProperties["NAME"].strip("\"") + " " + osProperties["VERSION"].strip("\"")
	else:
		return platform.system() + " " + platform.release() + " " + platform.version()

def getLongestCommonPrefix(strings):
	if strings is None:
		return None
	elif len(strings) == 0:
		return ""
	else:
		common = next((strings[0][:i] for i, (p, *r) in enumerate(zip(*strings)) if any(p != c for c in r)), min(strings, key=len))
		return common

def toHexString(byteArray, separator=""):
	if byteArray is None:
		return None
	else:
		return separator.join([format(i,'02x') for i in byteArray])

def isNumeric(text:str):
	return text.isnumeric()

def showYesNoQuestionDialog(questionText, promtText:str=" > ", defaultYes:bool=False):
	if defaultYes:
		print(questionText + " (Y/n) (Blank => Yes)")
		choice = input(promtText).strip().lower()
		return not (choice.startswith("n"))
	else:
		print(questionText + " (N/y) (Blank => No)")
		choice = input(promtText).strip().lower()
		return choice.startswith("y") or choice.startswith("j")

def showDefaultNoQuestionDialog(questionText, promtText:str=" > "):
	return showYesNoQuestionDialog(questionText, promtText, False)

def showDefaultYesQuestionDialog(questionText, promtText:str=" > "):
	return showYesNoQuestionDialog(questionText, promtText, True)

def escapeForShell(text):
	if text is None:
		return None
	return text.replace("$", "\\$").replace("\"", "\\\"").replace("\n", "\\n").replace("`", "\\`")

def isAsciiString(text:str):
	return text.isascii()

def _getWindowsMemoryStatus():
	import ctypes
	from ctypes import wintypes

	class MEMORYSTATUSEX(ctypes.Structure):
		_fields_ = [
			("dwLength", wintypes.DWORD),
			("dwMemoryLoad", wintypes.DWORD),
			("ullTotalPhys", ctypes.c_ulonglong),
			("ullAvailPhys", ctypes.c_ulonglong),
			("ullTotalPageFile", ctypes.c_ulonglong),
			("ullAvailPageFile", ctypes.c_ulonglong),
			("ullTotalVirtual", ctypes.c_ulonglong),
			("ullAvailVirtual", ctypes.c_ulonglong),
			("ullAvailExtendedVirtual", ctypes.c_ulonglong),
		]

	memoryStatus = MEMORYSTATUSEX()
	memoryStatus.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
	if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memoryStatus)):
		return None
	return memoryStatus

def _getLinuxMemoryValue(keyName):
	"""
	Returns a value of /proc/meminfo in bytes or 0 if not available
	"""
	try:
		with open("/proc/meminfo", "r", encoding="UTF-8") as memInfoFileHandle:
			for line in memInfoFileHandle:
				if line.startswith(keyName + ":"):
					parts = line[len(keyName) + 1:].strip().lower().split()
					size = int(parts[0])
					if len(parts) > 1:
						# The unit "kB" in /proc/meminfo means KiB
						if parts[1] == "kb":
							size = size * 1024
						elif parts[1] == "mb":
							size = size * 1024 * 1024
						elif parts[1] == "gb":
							size = size * 1024 * 1024 * 1024
					return size
	except Exception:
		pass
	return 0

def memorySize():
	if isWindows():
		try:
			memoryStatus = _getWindowsMemoryStatus()
			return memoryStatus.ullTotalPhys if memoryStatus is not None else 0
		except Exception:
			return 0
	else:
		return _getLinuxMemoryValue("MemTotal")

def memoryFree():
	if isWindows():
		try:
			memoryStatus = _getWindowsMemoryStatus()
			return memoryStatus.ullAvailPhys if memoryStatus is not None else 0
		except Exception:
			return 0
	else:
		return _getLinuxMemoryValue("MemFree")

def memoryAvailable():
	if isWindows():
		# Windows does not distinguish free and available physical memory
		return memoryFree()
	else:
		return _getLinuxMemoryValue("MemAvailable")
