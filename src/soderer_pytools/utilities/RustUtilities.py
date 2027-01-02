import json
import os
import re
import subprocess
import tarfile
import zipfile

from soderer_pytools.utilities import Utilities

# Supported Rust targets: platform name used in archive file names, archive file extension and the linker needed on a Linux host
SUPPORTED_TARGETS = {
	"x86_64-unknown-linux-gnu": {"platformName": "linux-x86_64", "archiveExtension": "tar.gz", "linker": "cc", "linkerPackage": "build-essential"},
	"x86_64-pc-windows-gnu": {"platformName": "windows-x86_64", "archiveExtension": "zip", "linker": "x86_64-w64-mingw32-gcc", "linkerPackage": "mingw-w64"}
}

def findRustExecutable(executableName):
	"""
	Returns the full path of an executable of the Rust installation, e.g. "cargo" or "rustc", or None if not found.
	The installation directory of rustup is searched first, because it is only part of PATH in login shells
	and another Rust installation in PATH (e.g. by apt) may not support the needed targets.
	"""
	return Utilities.findExecutable(executableName, os.path.join(Utilities.getUserHome(), ".cargo")) or Utilities.findExecutable(executableName)

def getRustVersion():
	rustcExecutable = findRustExecutable("rustc")
	if rustcExecutable is None:
		return None
	# Example output: "rustc 1.92.0 (ded5c06cf 2025-12-08)"
	output = Utilities.runAndGetOutput([rustcExecutable, "--version"])
	match = re.search("rustc ([0-9]+(\\.[0-9]+)+)", output) if output is not None else None
	return match.group(1) if match is not None else None

def checkTargets(targets):
	"""
	Raises an exception if there is no target or a target is not supported.
	"""
	if not isinstance(targets, (list, tuple)) or len(targets) == 0:
		raise Exception("Rust targets must be a non-empty list, but was: " + str(targets))
	for target in targets:
		if target not in SUPPORTED_TARGETS:
			raise Exception("Unsupported Rust target '" + str(target) + "'. Supported targets: " + ", ".join(SUPPORTED_TARGETS))

def getMissingPrerequisites(targets, workingDirectory=None):
	"""
	Checks if everything needed to build the given targets is available on this system.
	Returns None if nothing is missing, otherwise a text with the missing parts and the commands to install them on Debian or Ubuntu.
	"""
	checkTargets(targets)
	if Utilities.isWindows():
		return "Rust projects can only be built on Linux"

	missingParts = []
	missingPackages = []
	for target in targets:
		if Utilities.findExecutable(SUPPORTED_TARGETS[target]["linker"]) is None:
			missingParts.append("Linker for " + target)
			missingPackages.append(SUPPORTED_TARGETS[target]["linkerPackage"])

	rustcExecutable = findRustExecutable("rustc")
	if rustcExecutable is None or findRustExecutable("cargo") is None:
		missingParts.append("Rust")
		missingTargets = list(targets)
	else:
		missingTargets = [target for target in targets if not _isTargetInstalled(rustcExecutable, target, workingDirectory)]
		missingParts.extend("Rust target " + target for target in missingTargets)

	if len(missingParts) == 0:
		return None

	commands = []
	# A Rust installation without rustup (e.g. by apt) cannot install additional targets
	rustupExecutable = findRustExecutable("rustup")
	isRustupNeeded = len(missingTargets) > 0 and rustupExecutable is None
	if isRustupNeeded and Utilities.findExecutable("curl") is None:
		missingPackages.append("curl")
	if len(missingPackages) > 0:
		commands.append("sudo apt install " + " ".join(missingPackages))
	if isRustupNeeded:
		commands.append("curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh")
	elif "Rust" in missingParts:
		commands.append("\"" + rustupExecutable + "\" default stable")
	if len(missingTargets) > 0:
		# The full path is also usable before PATH was changed by a new login
		commands.append("\"" + (rustupExecutable or "$HOME/.cargo/bin/rustup") + "\" target add " + " ".join(missingTargets))
	return "Missing for Rust builds: " + ", ".join(missingParts) + "\nUse these commands for installation as user '" + Utilities.getCurrentUsername() + "':\n" + "\n".join("\t" + command for command in commands)

def _isTargetInstalled(rustcExecutable, target, workingDirectory):
	result = subprocess.run([rustcExecutable, "--print", "target-libdir", "--target", target], cwd=workingDirectory, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, text=True)
	# The path is also printed for targets which are not installed
	return result.returncode == 0 and os.path.isdir(result.stdout.strip())

def getCargoVersion(version):
	"""
	Returns the version as needed by Cargo, which only accepts exactly three numbers, e.g. "1.2" -> "1.2.0".
	"""
	versionParts = str(version).split(".")
	if len(versionParts) > 3 or not all(versionPart.isdigit() for versionPart in versionParts):
		raise Exception("Cargo needs a version of three numbers, but was: " + str(version))
	# Leading zeros are not allowed
	return ".".join(str(int(versionPart)) for versionPart in versionParts + ["0"] * (3 - len(versionParts)))

def replaceProjectVersion(cargoTomlContent, version):
	"""
	Replaces the value of "version" in section "[package]" of a Cargo.toml content, or in "[workspace.package]" for a workspace.
	Raises an exception if there is no such version.
	"""
	cargoVersion = getCargoVersion(version)
	replacementCount = 0
	currentSection = None
	lines = cargoTomlContent.split("\n")
	for i, line in enumerate(lines):
		sectionMatch = re.match(r'\s*\[+\s*([^\]]+?)\s*\]+', line)
		if sectionMatch is not None:
			currentSection = sectionMatch.group(1)
		elif currentSection in ("package", "workspace.package"):
			lines[i], count = re.subn(r'^(\s*version\s*=\s*)(?:"[^"]*"|\'[^\']*\')', lambda match: match.group(1) + '"' + cargoVersion + '"', line)
			replacementCount += count
	if replacementCount == 0:
		raise Exception("Missing entry 'version = \"...\"' in section '[package]' or '[workspace.package]' of Cargo.toml")
	return "\n".join(lines)

def getBuildCacheDirectory():
	"""
	Directory for the compiled dependencies of all Rust projects. It is outside of the project directories, which are created anew for each build,
	because otherwise all dependencies would be compiled again each time. It can be deleted at any time.
	"""
	return os.path.join(Utilities.getUserHome(), ".cache", "soderer-pytools", "rust-target")

def _getCargoEnvironment():
	environment = os.environ.copy()
	# A directory defined by the user has priority
	environment.setdefault("CARGO_TARGET_DIR", getBuildCacheDirectory())
	# Incremental data is bound to the path of the project directory, so it would only fill the disk
	environment["CARGO_INCREMENTAL"] = "0"
	# Backtraces still contain line numbers, but the tests are linked faster and need less disk space
	environment.setdefault("CARGO_PROFILE_DEV_DEBUG", "line-tables-only")
	return environment

def runTests(projectDirectory):
	"""
	Runs all tests of the project on this system and raises an exception if any test fails or cannot be compiled.
	The tests are only compiled for the local platform, so code for other targets is not tested.
	"""
	environment = _getCargoEnvironment()
	try:
		returnCode = subprocess.run([findRustExecutable("cargo"), "test"], cwd=projectDirectory, env=environment, stdin=subprocess.DEVNULL).returncode
	finally:
		# Keep only the dependencies. The files of the project itself are not reusable, because its directory is a different one each time
		subprocess.run([findRustExecutable("cargo"), "clean", "--workspace", "--profile", "dev"], cwd=projectDirectory, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
	if returnCode != 0:
		raise Exception("Cargo tests failed")

def buildExecutables(projectDirectory, target):
	"""
	Builds the release version for the target and returns the paths of all created executables.
	"""
	# Cargo reports the created files as JSON lines in stdout, progress and compiler messages are still shown via stderr
	command = [findRustExecutable("cargo"), "build", "--release", "--target", target, "--message-format", "json-render-diagnostics"]
	executables = []
	with subprocess.Popen(command, cwd=projectDirectory, env=_getCargoEnvironment(), stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, encoding="UTF-8", errors="replace") as process:
		for line in process.stdout:
			if line.startswith("{"):
				message = json.loads(line)
				if message.get("reason") == "compiler-artifact" and message.get("executable") is not None:
					executables.append(message["executable"])
			else:
				print(line, end="")
	if process.returncode != 0:
		raise Exception("Cargo build failed for target " + target)
	if len(executables) == 0:
		raise Exception("Cargo build created no executable for target " + target + ", is it a library project?")
	return executables

def getArchiveFileName(baseName, target):
	"""
	Returns the archive file name for the target, e.g. "MyApp-1.0.0" -> "MyApp-1.0.0-linux-x86_64.tar.gz".
	"""
	return baseName + "-" + SUPPORTED_TARGETS[target]["platformName"] + "." + SUPPORTED_TARGETS[target]["archiveExtension"]

def createArchive(archiveFilePath, filePaths):
	"""
	Creates a zip or tar.gz file, depending on the file extension. Files in tar.gz are marked as executable.
	"""
	if archiveFilePath.endswith(".zip"):
		with zipfile.ZipFile(archiveFilePath, "w", zipfile.ZIP_DEFLATED) as archive:
			for filePath in filePaths:
				archive.write(filePath, os.path.basename(filePath))
	else:
		def setFileAttributes(tarInfo):
			# Do not publish the name of the local user
			tarInfo.uid = tarInfo.gid = 0
			tarInfo.uname = tarInfo.gname = "root"
			tarInfo.mode = 0o755
			return tarInfo

		with tarfile.open(archiveFilePath, "w:gz") as archive:
			for filePath in filePaths:
				archive.add(filePath, os.path.basename(filePath), filter=setFileAttributes)

def buildArchives(projectDirectory, targets, archiveBaseName, outputDirectory):
	"""
	Builds the project for all targets and creates one archive per target in the output directory. Returns the paths of the archives.
	No archive is created if the build of any target fails.
	"""
	checkTargets(targets)
	executablesByTarget = {}
	for target in targets:
		print("Building for " + target)
		executablesByTarget[target] = buildExecutables(projectDirectory, target)

	os.makedirs(outputDirectory, exist_ok=True)
	archiveFilePaths = []
	for target, executables in executablesByTarget.items():
		archiveFilePath = os.path.join(outputDirectory, getArchiveFileName(archiveBaseName, target))
		createArchive(archiveFilePath, executables)
		archiveFilePaths.append(archiveFilePath)
	return archiveFilePaths
