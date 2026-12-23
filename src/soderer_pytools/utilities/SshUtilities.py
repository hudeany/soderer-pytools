import os
import sys
import paramiko
import base64
import hashlib
import logging

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

from soderer_pytools.utilities import Utilities
from soderer_pytools.dialog.QuestionTerminalDialog import QuestionTerminalDialog

# For SSH key names working in sshd config file "/etc/ssh/sshd_config" set parameter "PermitUserEnvironment" to "yes"
# Reload sshd config by command "sudo systemctl restart sshd"
# And enter a prefix to every ssh key in "~/.ssh/authorized_keys" like environment="SSH_KEY_NAME=myName@host"
USERNAME_ENVIRONMENT_VARIABLE_NAMES = ["SSH_KEY_NAME", "ORIGINAL_USER"]

REMOTE_USERNAME = None
SSH_KEY_FINGERPRINT = None

def getLocalSshKeyFilePaths():
	sshDirectoryPath = os.path.join(Utilities.getUserHome(), ".ssh")
	return [os.path.join(sshDirectoryPath, "id_rsa"), os.path.join(sshDirectoryPath, "id_ed25519")]

def getLocalSshKeys():
	"""
	Returns the keys of the local key files "id_rsa" and "id_ed25519" (in this order), if they are readable without a passphrase.
	"""
	localSshKeys = []
	for localSshKeyFilePath, keyClass in zip(getLocalSshKeyFilePaths(), [paramiko.RSAKey, paramiko.Ed25519Key]):
		if os.path.isfile(localSshKeyFilePath):
			try:
				localSshKeys.append(keyClass.from_private_key_file(localSshKeyFilePath))
			except Exception:
				# Encrypted/invalid local key files are ignored
				pass
	return localSshKeys

def getAvailableSshKeys():
	"""
	Returns all keys of the SSH agent and additionally the keys of the local key files.
	"""
	availableSshKeys = list(paramiko.Agent().get_keys())
	for localSshKey in getLocalSshKeys():
		if localSshKey.get_fingerprint() not in [key.get_fingerprint() for key in availableSshKeys]:
			availableSshKeys.append(localSshKey)
	return availableSshKeys

def getRemoteUserName():
	global USERNAME_ENVIRONMENT_VARIABLE_NAMES
	global REMOTE_USERNAME

	try:
		if REMOTE_USERNAME is not None:
			return REMOTE_USERNAME

		if USERNAME_ENVIRONMENT_VARIABLE_NAMES is not None:
			for variableName in USERNAME_ENVIRONMENT_VARIABLE_NAMES:
				if variableName in os.environ and Utilities.isNotBlank(os.environ[variableName]):
					remoteUserName = os.environ[variableName]
					remoteUserName = remoteUserName.split("@")[0]
					REMOTE_USERNAME = remoteUserName
					return REMOTE_USERNAME

		if REMOTE_USERNAME is None:
			fingerprint = getSshKeyFingerprint()
			if fingerprint is not None:
				REMOTE_USERNAME = fingerprint
				return REMOTE_USERNAME
			else:
				return None
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Error in getRemoteUserName")
			sys.exit(1)
		return None

def getSshKeyByFingerprint(sshKeyFingerprintMD5):
	"""
	Returns the key with the given MD5 fingerprint (bytes) from agent/local key candidates. Raises an exception if it is not available.
	"""
	availableSshKeys = getAvailableSshKeys()
	for key in availableSshKeys:
		if sshKeyFingerprintMD5 == key.get_fingerprint():
			return key
	if len(availableSshKeys) == 0:
		raise Exception("SSH key for encryption is not available. Load a key into ssh-agent, use the SSH connection command parameter '-A' or provide an unencrypted key file ('" + "' or '".join(getLocalSshKeyFilePaths()) + "'). Fingerprint MD5: " + sshKeyFingerprintMD5.hex())
	else:
		raise Exception("SSH key for encryption is not available. Fingerprint MD5: " + sshKeyFingerprintMD5.hex())

def getSshKeyFingerprint():
	# See also environment for forwarded ssh agent: ${SSH_AUTH_SOCK}
	global SSH_KEY_FINGERPRINT

	if SSH_KEY_FINGERPRINT is not None:
		return SSH_KEY_FINGERPRINT
	else:
		# Local key files are only a fallback and only the first one is used, so additional key files do not cause a selection dialog
		availableSshKeys = list(paramiko.Agent().get_keys())
		if len(availableSshKeys) == 0:
			availableSshKeys = getLocalSshKeys()[:1]
		if len(availableSshKeys) == 0:
			return None
		elif len(availableSshKeys) == 1:
			fingerprint = availableSshKeys[0].get_fingerprint().hex().replace(":", "").replace(" ", "").upper()
			SSH_KEY_FINGERPRINT = fingerprint
			return fingerprint
		else:
			keyItems = {}
			for key in availableSshKeys:
				keyItems[key.get_name() + " fingerprint MD5: " + key.get_fingerprint().hex()] = key

			selectedKeyName = QuestionTerminalDialog("Select available SSH key to encrypt credentials").setSelectableItems(keyItems.keys()).show()
			fingerprint = keyItems[selectedKeyName].get_fingerprint().hex().replace(":", "").replace(" ", "").upper()
			SSH_KEY_FINGERPRINT = fingerprint
			return fingerprint

def checkSshKeyUsableForEncryption(key, nonce):
	"""
	Raises an exception if the SSH key does not create the same signature for the same data every time.
	The password is derived from the signature, so data encrypted with such a key could never be decrypted again.
	This applies to FIDO2 keys (signature counter) and usually to ECDSA keys (random value in each signature).
	"""
	# FIDO2 keys are detected by name, because each signature needs a user interaction
	if key.get_name().startswith("sk-") or derivePasswordFromSshKey(key, nonce) != derivePasswordFromSshKey(key, nonce):
		raise Exception("SSH key of type '" + key.get_name() + "' cannot be used for encryption, because its signatures are not reproducible. Please use an Ed25519 or RSA key. Fingerprint MD5: " + key.get_fingerprint().hex())

def derivePasswordFromSshKey(key, nonce):
	if isinstance(key, paramiko.RSAKey):
		# The SSH agent signs with "ssh-rsa" (SHA-1) by default, but paramiko.RSAKey uses "rsa-sha2-512".
		# Create the same signature as the agent, so the same key always results in the same password.
		signature = paramiko.Message()
		signature.add_string("ssh-rsa")
		signature.add_string(key.key.sign(nonce, padding.PKCS1v15(), hashes.SHA1()))
	else:
		signature = key.sign_ssh_data(nonce)
	if hasattr(signature, "asbytes"):
		signatureBytes = signature.asbytes()
	elif isinstance(signature, (bytes, bytearray, memoryview)):
		signatureBytes = bytes(signature)
	else:
		signatureBytes = str(signature).encode("UTF-8")
	signatureMD5 = hashlib.md5(signatureBytes).digest()
	password = base64.b64encode(signatureMD5).decode( "UTF-8")
	return password
