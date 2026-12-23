import os
import logging
import tempfile

from ftplib import FTP

from soderer_pytools.utilities import Colors
from soderer_pytools.utilities import Utilities
from soderer_pytools.dialog import DialogUtilities
from soderer_pytools.dialog.QuestionTerminalDialog import QuestionTerminalDialog

# Set to True after any successful authenticated operation; applications read it to show the login state
credentialsVerified = False

def _setCredentialsVerified():
	global credentialsVerified
	credentialsVerified = True

def checkResult(successful, actionDescription):
	"""
	Raises an exception if the result of an FTP operation is not True, because the operations of this connector only return False on errors.
	This is no UserException on purpose, because those are treated as "skipped" and not as "failed".
	"""
	if not successful:
		raise Exception("FTP error: " + actionDescription + " failed")

class FtpCredentials:
	hostname = None
	port = None
	username = None
	password = None

	def __init__(self, hostname, port=None, username=None, password=None):
		self.hostname = hostname
		self.port = port
		self.username = username
		self.password = password

	def getHostname(self):
		return self.hostname
	def setHostname(self, value):
		self.hostname = value

	def getPort(self):
		return self.port
	def setPort(self, value):
		self.port = value

	def getHostnamePort(self):
		if self.port is None:
			return self.hostname
		else:
			return self.hostname + ":" + str(self.port)

	def getUsername(self):
		return self.username
	def setUsername(self, value):
		self.username = value

	def getUsernameHostnamePort(self):
		if self.port is None:
			return self.username + "@" + self.hostname
		else:
			return self.username + "@" + self.hostname + ":" + str(self.port)

	def getPassword(self):
		return self.password
	def setPassword(self, value):
		self.password = value

def checkCredentials(ftpCredentials):
	try:
		if ftpCredentials.getPort() is None:
			ftpConnection = FTP(ftpCredentials.getHostname(), timeout=10)
		else:
			ftpConnection = FTP(ftpCredentials.getHostname() + ":" + str(ftpCredentials.getPort()), timeout=10)

		ftpConnection.login(ftpCredentials.getUsername(), ftpCredentials.getPassword())
		ftpConnection.quit()
		return True
	except Exception:
		return False

def acquireCredentials(hostname, port=None):
	ftpCredentials = FtpCredentials(hostname)
	if port is not None:
		ftpCredentials.setPort(port)

	try:
		if ftpCredentials.getPort() is None:
			print("FTP hostname: " + ftpCredentials.getHostname())
		else:
			print("FTP hostname: " + ftpCredentials.getHostname() + ":" + str(ftpCredentials.getPort()))
		while True:
			username = QuestionTerminalDialog("Please enter FTP username").show().strip().lower()
			if username == "":
				return None
			else:
				ftpCredentials.setUsername(username)
				print("Please enter FTP password (Esc or Blank => Cancel):")
				password = DialogUtilities.flushStdInAndGetPassword(" > ")
				if password == "":
					return None
				else:
					ftpCredentials.setPassword(password)
					if checkCredentials(ftpCredentials):
						print()
						return ftpCredentials
					else:
						print(Colors.RED + "Invalid FTP credentials" + Colors.RESET)
	except Exception as e:
		if Utilities.isDebugMode():
			logging.exception("Error in FtpConnector.acquireCredentials")
		return None

def createFtpSession(ftpCredentials: FtpCredentials):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)
		_setCredentialsVerified()
		return ftpSession
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot create ftp session")
		return None

def uploadFile(ftpCredentials: FtpCredentials, localFilePath, ftpFilePath, ftpSessionToUse=None):
	try:
		if ftpSessionToUse is None:
			ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword())
		else:
			ftpSession = ftpSessionToUse
		with open(localFilePath, 'rb') as localFileHandle:
			ftpSession.storbinary("STOR " + ftpFilePath, localFileHandle)
		if ftpSessionToUse is None:
			ftpSession.quit()
			_setCredentialsVerified()
		return True
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute ftp file upload")
		return False

def uploadTextFileContent(ftpCredentials: FtpCredentials, textContent, ftpFilePath, encoding="UTF-8"):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)
		with tempfile.NamedTemporaryFile(delete=False) as contentTempFileHandle:
			contentTempFileHandle.write(textContent.encode(encoding))
			contentTempFileHandle.close()
			successful = uploadFile(ftpCredentials, contentTempFileHandle.name, ftpFilePath, ftpSession)
			os.remove(contentTempFileHandle.name)
		ftpSession.quit()
		_setCredentialsVerified()
		return successful
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute ftp file content upload")
		return False

def uploadChecksumFiles(ftpCredentials: FtpCredentials, data, ftpFilePath):
	"""
	Uploads the MD5, SHA-1, SHA-256 and SHA-512 checksum files for the given data (bytes) next to the remote file.
	Returns False if at least one upload failed.
	"""
	successful = True
	for algorithm, checksum in Utilities.getChecksums(data).items():
		if not uploadTextFileContent(ftpCredentials, checksum, ftpFilePath + "." + algorithm):
			successful = False
	return successful

def uploadFileWithChecksums(ftpCredentials: FtpCredentials, localFilePath, ftpFilePath):
	"""
	Uploads a file and its checksum files. Raises an exception if one of the uploads failed.
	"""
	checkResult(uploadFile(ftpCredentials, localFilePath, ftpFilePath), "Upload of " + ftpFilePath)
	checkResult(uploadChecksumFiles(ftpCredentials, Utilities.readBinaryFile(localFilePath), ftpFilePath), "Upload of checksum files for " + ftpFilePath)

def uploadTextWithChecksums(ftpCredentials: FtpCredentials, textContent, ftpFilePath):
	"""
	Uploads a UTF-8 text file and its checksum files. Raises an exception if one of the uploads failed.
	"""
	checkResult(uploadTextFileContent(ftpCredentials, textContent, ftpFilePath), "Upload of " + ftpFilePath)
	checkResult(uploadChecksumFiles(ftpCredentials, textContent.encode("UTF-8"), ftpFilePath), "Upload of checksum files for " + ftpFilePath)

def downloadFile(ftpCredentials: FtpCredentials, ftpFilePath, localFilePath):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword())
		with open(localFilePath, "wb") as localFileHandle:
			ftpSession.retrbinary("RETR " + ftpFilePath, localFileHandle.write)
		ftpSession.quit()
		_setCredentialsVerified()
		return True
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute ftp file download")
		return False

def getTextFileContent(ftpCredentials: FtpCredentials, ftpFilePath):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)
		lines = []
		ftpSession.retrlines("RETR " + ftpFilePath, lines.append)
		content = "\n".join(lines)
		content = content.encode().decode('utf-8-sig')
		ftpSession.quit()
		_setCredentialsVerified()
		return content
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute ftp text file download")
		return None

def getTextFileContentWithSession(ftpSession: FTP, ftpFilePath):
	try:
		lines = []
		ftpSession.retrlines("RETR " + ftpFilePath, lines.append)
		content = "\n".join(lines)
		content = content.encode().decode('utf-8-sig')
		return content
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute ftp text file download")
		return None

def getFiles(ftpCredentials: FtpCredentials, ftpFilePath):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)
		files=[]
		for item in ftpSession.mlsd(ftpFilePath):
			if item[1]['type'] != 'dir' and item[0] != "." and item[0] != "..":
				files.append(item[0])
		ftpSession.quit()
		_setCredentialsVerified()
		return files
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot list ftp files")
		return None

def getFolders(ftpCredentials: FtpCredentials, ftpFilePath):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)
		directories=[]
		for item in ftpSession.mlsd(ftpFilePath):
			if item[1]['type'] == 'dir':
				directories.append(item[0])
		ftpSession.quit()
		_setCredentialsVerified()
		return directories
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot list ftp folders")
		return None

def getFoldersWithSession(ftpSession: FTP, ftpFilePath):
	try:
		directories=[]
		for item in ftpSession.mlsd(ftpFilePath):
			if item[1]['type'] == 'dir':
				directories.append(item[0])
		return directories
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot list ftp folders")
		return None

def moveFile(ftpCredentials: FtpCredentials, ftpFilePathSource, ftpFilePathDestination):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)
		ftpSession.rename(ftpFilePathSource, ftpFilePathDestination)
		ftpSession.quit()
		_setCredentialsVerified()
		return True
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute ftp moveFile")
		return False

def existsFile(ftpCredentials: FtpCredentials, ftpFilePath):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)

		lastSeparatorIndex = ftpFilePath.rfind("/")
		if lastSeparatorIndex > -1:
			ftpFileParentFolderPath = ftpFilePath[0:lastSeparatorIndex]
			ftpFileName = ftpFilePath[lastSeparatorIndex + 1:]
		else:
			ftpFileParentFolderPath = None
			ftpFileName = ftpFilePath

		result = False
		if ftpFileParentFolderPath is not None:
			for item in ftpSession.mlsd(ftpFileParentFolderPath):
				if item[1]['type'] != 'dir' and item[0] == ftpFileName:
					result = True
					break
		else:
			for item in ftpSession.mlsd():
				if item[1]['type'] != 'dir' and item[0] == ftpFileName:
					result = True
					break
		ftpSession.quit()
		_setCredentialsVerified()
		return result
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute ftp existsFile: " + str(ftpCredentials.getHostnamePort()) + ":" + str(ftpFilePath))
		return None

def existsFolder(ftpCredentials: FtpCredentials, ftpFolderPath):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)
		try:
			ftpSession.cwd(ftpFolderPath)
			result = True
		except Exception:
			result = False
		ftpSession.quit()
		_setCredentialsVerified()
		return result
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute ftp existsFolder: " + str(ftpCredentials.getHostnamePort()) + ":" + str(ftpFolderPath))
		return None

def createFolder(ftpCredentials: FtpCredentials, ftpParentFolderPath, ftpFoldername):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)
		if ftpParentFolderPath is not None:
			ftpSession.cwd(ftpParentFolderPath)
		ftpSession.mkd(ftpFoldername)
		ftpSession.quit()
		_setCredentialsVerified()
		return True
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot create ftp folder: " + str(ftpCredentials.getHostnamePort()) + ":" + str(ftpParentFolderPath) + "/" + str(ftpFoldername))
		return False

def deleteFolderInternal(ftpSession: FTP, ftpFolderPath):
	for (name, properties) in ftpSession.mlsd(path=ftpFolderPath):
		if name in ['.', '..']:
			continue
		elif properties['type'] == 'file':
			ftpSession.delete(f"{ftpFolderPath}/{name}")
		elif properties['type'] == 'dir':
			deleteFolderInternal(ftpSession, f"{ftpFolderPath}/{name}")
	ftpSession.rmd(ftpFolderPath)
	_setCredentialsVerified()

def deleteFolder(ftpCredentials: FtpCredentials, ftpFolderPath):
	try:
		ftpSession = FTP(ftpCredentials.getHostnamePort(), ftpCredentials.getUsername(), ftpCredentials.getPassword(), timeout=10)
		deleteFolderInternal(ftpSession, ftpFolderPath)
		ftpSession.quit()
		_setCredentialsVerified()
		return True
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot delete ftp folder: " + str(ftpCredentials.getHostnamePort()) + ":" + str(ftpFolderPath))
		return False
