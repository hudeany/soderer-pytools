import os
import base64

from pathlib import Path

from soderer_pytools.utilities import CryptoUtilities
from soderer_pytools.utilities import SshUtilities
from soderer_pytools.utilities import Utilities

class CredentialsStore:
	"""
	Stores the credentials of an application in the user home, encrypted by a SSH key of the SSH agent.
	The file is "~/.<applicationName>/<applicationName>[.<SSH username>].credentials", so each application has its own credentials.
	"""
	def __init__(self, applicationName):
		if Utilities.isBlank(applicationName):
			raise ValueError("Missing application name for credentials store")
		self._applicationName = applicationName

	def getCredentialsFilePath(self):
		# Environment variable "USER" does not exist on Windows, so the user home is determined platform independently
		preferencesDirectory = os.path.join(Utilities.getUserHome(), "." + self._applicationName)
		remoteUserName = SshUtilities.getRemoteUserName()
		if remoteUserName is None:
			return os.path.join(preferencesDirectory, self._applicationName + ".credentials")
		else:
			return os.path.join(preferencesDirectory, self._applicationName + "." + remoteUserName + ".credentials")

	def credentialsFileExists(self):
		return os.path.isfile(self.getCredentialsFilePath())

	def storeCredentials(self, credentialsMap, sshKeyFingerprintMD5String):
		jsonString = Utilities.getJsonString(credentialsMap)
		nonce = os.urandom(16)

		sshKeyFingerprintMD5 = bytes.fromhex(sshKeyFingerprintMD5String)
		sshKeyForEncryption = SshUtilities.getSshKeyByFingerprint(sshKeyFingerprintMD5)

		SshUtilities.checkSshKeyUsableForEncryption(sshKeyForEncryption, nonce)
		password = SshUtilities.derivePasswordFromSshKey(sshKeyForEncryption, nonce)

		encryptedData = CryptoUtilities.encrypt(password, jsonString)

		encryptedBase64String = base64.b64encode(sshKeyForEncryption.get_fingerprint() + nonce + encryptedData).decode("UTF-8")
		encryptedBase64String = Utilities.addLinebreaksToText(encryptedBase64String, 80)

		preferencesDirectory = Path(self.getCredentialsFilePath()).parent.absolute()
		if not os.path.isdir(preferencesDirectory):
			os.makedirs(preferencesDirectory)

		with open(self.getCredentialsFilePath(), "w", encoding="UTF-8") as credentialsFileHandle:
			credentialsFileHandle.write("SSH key fingerprint MD5: " + sshKeyFingerprintMD5.hex() + "\n")
			credentialsFileHandle.write("===== data base64 start =====" + "\n")
			credentialsFileHandle.write(encryptedBase64String + "\n")
			credentialsFileHandle.write("===== data base64 end =====" + "\n")

	def loadCredentials(self):
		encryptedData = None
		if os.path.isfile(self.getCredentialsFilePath()):
			with open(self.getCredentialsFilePath(), "r", encoding="UTF-8") as credentialsFileHandle:
				encryptedDataBase64LineCollection = None
				for line in credentialsFileHandle.readlines():
					line = line.strip()
					if line == "===== data base64 start =====":
						encryptedDataBase64LineCollection = ""
					elif line == "===== data base64 end =====":
						encryptedData = base64.b64decode(encryptedDataBase64LineCollection.encode("UTF-8"))
						encryptedDataBase64LineCollection = None
					elif encryptedDataBase64LineCollection is not None:
						encryptedDataBase64LineCollection = encryptedDataBase64LineCollection + "\n" + line

		if encryptedData is not None:
			sshKeyFingerprintMD5 = encryptedData[0:16]
			nonce = encryptedData[16:32]
			encryptedData = encryptedData[32:]

			sshKeyForEncryption = SshUtilities.getSshKeyByFingerprint(sshKeyFingerprintMD5)
			password = SshUtilities.derivePasswordFromSshKey(sshKeyForEncryption, nonce)

			try:
				jsonStringDecrypted = CryptoUtilities.decrypt(password, encryptedData)
			except Exception:
				raise Exception("Cannot decrypt credentials data: " + self.getCredentialsFilePath())

			credentialsMap = Utilities.decodeJsonString(jsonStringDecrypted)
			return credentialsMap
		else:
			return {}
