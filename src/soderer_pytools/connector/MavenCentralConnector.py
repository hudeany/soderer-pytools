import base64
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from xml.etree import ElementTree

from soderer_pytools.utilities.UserException import UserException
from soderer_pytools.utilities import Colors
from soderer_pytools.utilities import Utilities
from soderer_pytools.dialog import DialogUtilities
from soderer_pytools.dialog.QuestionTerminalDialog import QuestionTerminalDialog

CENTRAL_PUBLISHER_API_URL = "https://central.sonatype.com/api/v1/publisher"

# POM elements required by Maven Central validation
REQUIRED_POM_ELEMENTS = [
	"groupId",
	"artifactId",
	"version",
	"name",
	"description",
	"url",
	"licenses/license/name",
	"licenses/license/url",
	"developers/developer/name",
	"scm/url"
]

FINAL_DEPLOYMENT_STATES = ["VALIDATED", "PUBLISHING", "PUBLISHED", "FAILED"]

def validatePom(pomContent):
	"""Checks that all elements required by Maven Central are present and not empty."""
	root = ElementTree.fromstring(pomContent)

	# The POM usually has a default namespace, which ElementTree puts into every tag name
	namespace = ""
	if root.tag.startswith("{"):
		namespace = root.tag[:root.tag.index("}") + 1]

	missingElements = []
	for elementPath in REQUIRED_POM_ELEMENTS:
		element = root.find("/".join(namespace + part for part in elementPath.split("/")))
		if element is None or element.text is None or element.text.strip() == "":
			missingElements.append(elementPath)

	if len(missingElements) > 0:
		raise UserException("POM is missing elements required by Maven Central: " + ", ".join(missingElements))

def createGpgEnvironment(gpgExecutable = "gpg"):
	"""Environment for gpg, so pinentry can ask for the passphrase on the current terminal (also via SSH)."""
	environment = os.environ.copy()
	try:
		if sys.stdin.isatty():
			environment["GPG_TTY"] = os.ttyname(sys.stdin.fileno())
			# Tell an already running gpg-agent to use this terminal for pinentry
			gpgConnectAgent = os.path.join(os.path.dirname(gpgExecutable), "gpg-connect-agent") if os.path.dirname(gpgExecutable) != "" else "gpg-connect-agent"
			subprocess.run([gpgConnectAgent, "updatestartuptty", "/bye"], env = environment, capture_output = True)
	except Exception:
		# Without a terminal gpg may still work with a cached passphrase or a graphical pinentry
		pass
	return environment

class GpgSigner:
	"""
	Creates detached ASCII-armored GPG signatures. Use as context manager.
	With privateKeyFile the key is imported into a temporary GPG home directory, which is deleted afterwards,
	so the user's keyring and gpg-agent are not touched. Without it the user's keyring and gpg-agent are used.
	"""
	def __init__(self, gpgExecutable = "gpg", privateKeyFile = None, passphrase = None, keyId = None):
		self.gpgExecutable = gpgExecutable
		self.privateKeyFile = os.path.expanduser(privateKeyFile) if privateKeyFile else None
		self.passphrase = passphrase if passphrase else None
		self.keyId = keyId if keyId else None
		self.homeDirectory = None
		self.environment = None

	def __enter__(self):
		if self.privateKeyFile is None:
			self.environment = createGpgEnvironment(self.gpgExecutable)
		else:
			if not os.path.isfile(self.privateKeyFile):
				raise UserException("GPG private key file not found: " + self.privateKeyFile)
			self.environment = os.environ.copy()
			self.homeDirectory = tempfile.mkdtemp(prefix = "gpg-")
			os.chmod(self.homeDirectory, 0o700)

			result = self._runGpg(["--import", self.privateKeyFile])
			if result.returncode != 0:
				self.__exit__(None, None, None)
				raise UserException("GPG key import failed: " + result.stderr.decode("UTF-8", errors = "replace").strip())

			if self.keyId is None:
				self.keyId = self._getFirstSecretKeyFingerprint()
				if self.keyId is None:
					self.__exit__(None, None, None)
					raise UserException("GPG private key file contains no secret key: " + self.privateKeyFile)
		return self

	def __exit__(self, exceptionType, exceptionValue, traceback):
		if self.homeDirectory is not None:
			# Stop the gpg-agent started for the temporary home directory before deleting it
			try:
				gpgconf = os.path.join(os.path.dirname(self.gpgExecutable), "gpgconf") if os.path.dirname(self.gpgExecutable) != "" else "gpgconf"
				subprocess.run([gpgconf, "--homedir", self.homeDirectory, "--kill", "gpg-agent"], capture_output = True)
			except Exception:
				pass
			shutil.rmtree(self.homeDirectory, ignore_errors = True)
			self.homeDirectory = None
		return False

	def sign(self, data):
		arguments = ["--yes", "--armor", "--detach-sign", "--output", "-"]
		if self.keyId is not None:
			arguments += ["--local-user", self.keyId]

		result = self._runGpg(arguments, data)
		if result.returncode != 0:
			raise UserException("GPG signing failed: " + result.stderr.decode("UTF-8", errors = "replace").strip())
		return result.stdout

	def _getFirstSecretKeyFingerprint(self):
		result = self._runGpg(["--list-secret-keys", "--with-colons"])
		secretKeyFound = False
		for line in result.stdout.decode("UTF-8", errors = "replace").splitlines():
			fields = line.split(":")
			if fields[0] == "sec":
				secretKeyFound = True
			elif fields[0] == "fpr" and secretKeyFound and len(fields) > 9:
				return fields[9]
		return None

	def _runGpg(self, arguments, inputData = None):
		command = [self.gpgExecutable]
		if self.homeDirectory is not None:
			command += ["--homedir", self.homeDirectory, "--batch"]

		passphraseReadFd = None
		passphraseFilePath = None
		passFds = ()
		if self.passphrase is not None:
			if os.name == "nt":
				# Windows cannot pass additional file descriptors to a child process ("pass_fds" is not supported).
				# Use a short-lived file only readable by the current user instead, so the passphrase does not show up in the process list.
				passphraseFileHandle, passphraseFilePath = tempfile.mkstemp(prefix = "gpg-passphrase-", dir = self.homeDirectory)
				with os.fdopen(passphraseFileHandle, "wb") as passphraseFile:
					passphraseFile.write(self.passphrase.encode("UTF-8"))
				command += ["--pinentry-mode", "loopback", "--passphrase-file", passphraseFilePath]
			else:
				# Passphrase via pipe, so it does not show up in the process list
				passphraseReadFd, passphraseWriteFd = os.pipe()
				os.write(passphraseWriteFd, (self.passphrase + "\n").encode("UTF-8"))
				os.close(passphraseWriteFd)
				command += ["--pinentry-mode", "loopback", "--passphrase-fd", str(passphraseReadFd)]
				passFds = (passphraseReadFd,)

		command += arguments
		try:
			return subprocess.run(command, input = inputData, capture_output = True, env = self.environment, pass_fds = passFds)
		except FileNotFoundError:
			raise UserException("GPG executable not found: " + self.gpgExecutable)
		finally:
			if passphraseReadFd is not None:
				os.close(passphraseReadFd)
			if passphraseFilePath is not None:
				try:
					os.remove(passphraseFilePath)
				except OSError:
					pass

def createBundle(groupId, artifactId, version, jarFile, sourceJarFile, javadocJarFile, pomContent, gpgSigner):
	"""Creates the bundle zip in Maven directory layout, including checksums and signatures. Returns the zip as bytes."""
	basePath = groupId.replace(".", "/") + "/" + artifactId + "/" + version + "/"
	baseName = artifactId + "-" + version

	# File names inside the bundle must follow artifactId-version[-classifier], independent of local file names
	artifacts = {
		baseName + ".jar": Utilities.readBinaryFile(jarFile),
		baseName + "-sources.jar": Utilities.readBinaryFile(sourceJarFile),
		baseName + "-javadoc.jar": Utilities.readBinaryFile(javadocJarFile),
		baseName + ".pom": pomContent.encode("UTF-8")
	}

	buffer = io.BytesIO()
	with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as bundleZip:
		for fileName, data in artifacts.items():
			bundleZip.writestr(basePath + fileName, data)
			for algorithm, checksum in Utilities.getChecksums(data).items():
				bundleZip.writestr(basePath + fileName + "." + algorithm, checksum)
			bundleZip.writestr(basePath + fileName + ".asc", gpgSigner.sign(data))
	return buffer.getvalue()

def createAuthorizationHeader(username, password):
	# Central Portal expects the user token as "Bearer base64(username:password)"
	return "Bearer " + base64.b64encode((username + ":" + password).encode("UTF-8")).decode("ASCII")

def sendRequest(request):
	try:
		with urllib.request.urlopen(request, timeout = 300) as response:
			return response.read().decode("UTF-8")
	except urllib.error.HTTPError as e:
		errorBody = e.read().decode("UTF-8", errors = "replace")
		raise UserException("Maven Central request failed (HTTP " + str(e.code) + "): " + errorBody)
	except urllib.error.URLError as e:
		raise UserException("Maven Central not reachable: " + str(e.reason))

def uploadBundle(username, password, bundleData, deploymentName, automaticPublishing = False):
	"""Uploads the bundle and returns the deployment id."""
	boundary = "----BuildAndPublish" + uuid.uuid4().hex
	bodyStart = ("--" + boundary + "\r\n"
		+ "Content-Disposition: form-data; name=\"bundle\"; filename=\"bundle.zip\"\r\n"
		+ "Content-Type: application/octet-stream\r\n\r\n").encode("UTF-8")
	bodyEnd = ("\r\n--" + boundary + "--\r\n").encode("UTF-8")

	queryParameters = urllib.parse.urlencode({
		"name": deploymentName,
		"publishingType": "AUTOMATIC" if automaticPublishing else "USER_MANAGED"
	})

	request = urllib.request.Request(CENTRAL_PUBLISHER_API_URL + "/upload?" + queryParameters, data = bodyStart + bundleData + bodyEnd, method = "POST")
	request.add_header("Authorization", createAuthorizationHeader(username, password))
	request.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)

	return sendRequest(request).strip()

def getDeploymentStatus(username, password, deploymentId):
	request = urllib.request.Request(CENTRAL_PUBLISHER_API_URL + "/status?" + urllib.parse.urlencode({"id": deploymentId}), method = "POST")
	request.add_header("Authorization", createAuthorizationHeader(username, password))
	return json.loads(sendRequest(request))

def waitForValidation(username, password, deploymentId, timeoutSeconds = 600, pollIntervalSeconds = 10):
	"""Polls until the deployment reached a final validation state. Raises UserException on failure or timeout."""
	endTime = time.time() + timeoutSeconds
	while True:
		status = getDeploymentStatus(username, password, deploymentId)
		deploymentState = status.get("deploymentState")

		if deploymentState == "FAILED":
			raise UserException("Maven Central validation failed: " + json.dumps(status.get("errors", {}), indent = "\t"))
		elif deploymentState in FINAL_DEPLOYMENT_STATES:
			return status
		elif time.time() > endTime:
			raise UserException("Maven Central validation timed out in state: " + str(deploymentState))

		time.sleep(pollIntervalSeconds)

def verifyCredentials(namespace, username, password):
	"""Checks the user token with a harmless read-only request. Returns False only if the token is rejected."""
	queryParameters = urllib.parse.urlencode({"namespace": namespace, "name": "credentials-check", "version": "0"})
	request = urllib.request.Request(CENTRAL_PUBLISHER_API_URL + "/published?" + queryParameters, method = "GET")
	request.add_header("Authorization", createAuthorizationHeader(username, password))
	try:
		with urllib.request.urlopen(request, timeout = 60):
			return True
	except urllib.error.HTTPError as e:
		if e.code in (401, 403):
			return False
		# Any other error says nothing about the token itself, so it is not treated as invalid
		print("Warning: Maven Central credentials could not be verified (HTTP " + str(e.code) + ")")
		return True
	except urllib.error.URLError as e:
		print("Warning: Maven Central not reachable, credentials not verified: " + str(e.reason))
		return True

def acquireCredentials(namespace):
	"""Asks for the Central Portal user token like the other connectors. Returns (username, password) or None if cancelled."""
	print("Maven Central user token (Central Portal -> Account -> Generate User Token)")
	try:
		while True:
			# Token user names are case-sensitive, so no lower() here
			username = QuestionTerminalDialog("Please enter Maven Central token username").show().strip()
			if username == "":
				return None

			print("Please enter Maven Central token password (Blank => Cancel):")
			password = DialogUtilities.flushStdInAndGetPassword(" > ")
			if password == "":
				return None

			if verifyCredentials(namespace, username, password):
				print()
				return (username, password)
			else:
				print(Colors.RED + "Invalid Maven Central credentials" + Colors.RESET)
	except UserException:
		# Esc or blank input in the dialog
		return None

MAVEN_CENTRAL_REPOSITORY_URL = "https://repo1.maven.org/maven2"

def getPublishedVersions(groupId, artifactId):
	"""
	Returns the versions of an artifact published in Maven Central, read from the public maven-metadata.xml (no credentials needed).
	Returns an empty list if the artifact was never published. Other problems are raised as UserException.
	Note: the metadata is updated with some delay (usually minutes) after a release.
	"""
	metadataUrl = MAVEN_CENTRAL_REPOSITORY_URL + "/" + groupId.replace(".", "/") + "/" + artifactId + "/maven-metadata.xml"
	request = urllib.request.Request(metadataUrl, method = "GET")
	request.add_header("User-Agent", "BuildAndPublish")
	try:
		with urllib.request.urlopen(request, timeout = 30) as response:
			metadataContent = response.read()
	except urllib.error.HTTPError as e:
		if e.code == 404:
			return []
		raise UserException("Maven Central metadata request failed (HTTP " + str(e.code) + "): " + metadataUrl)
	except urllib.error.URLError as e:
		raise UserException("Maven Central not reachable: " + str(e.reason))

	root = ElementTree.fromstring(metadataContent)
	return [versionElement.text.strip() for versionElement in root.findall("versioning/versions/version") if versionElement.text is not None and versionElement.text.strip() != ""]
