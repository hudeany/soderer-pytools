import subprocess

from soderer_pytools.connector import GitConnector_Local
from soderer_pytools.utilities.Version import Version
from soderer_pytools.utilities.UserException import UserException

# Only commit message lines starting with this prefix (case-insensitive) are shown in the version info file
CHANGELOG_PREFIX = "Changelog:"

def getVersionTagNamesUpTo(gitRepositoryPath, tagName):
	"""Version tags of the repository sorted ascending, up to and including the given tag"""
	versionTagNames = [existingTagName for existingTagName in GitConnector_Local.getTagNames(gitRepositoryPath) if Version.isVersionNumber(existingTagName)]
	versionTagNames.sort(key=Version.parseVersionNumber)
	if tagName not in versionTagNames:
		raise UserException("Version tag not found: " + str(tagName))
	return versionTagNames[:versionTagNames.index(tagName) + 1]

def getCommitMessageLinesOfVersion(gitRepositoryPath, tagName):
	"""Commit message lines between the previous version tag and the given version tag"""
	versionTagNames = getVersionTagNamesUpTo(gitRepositoryPath, tagName)
	if len(versionTagNames) == 1:
		# Oldest version tag contains all commits since the initial commit
		return getCommitMessageLines(gitRepositoryPath, tagName)
	else:
		return getCommitMessageLines(gitRepositoryPath, versionTagNames[-2] + ".." + tagName)

def getCommitMessageLines(gitRepositoryPath, revisionRange):
	# Commit messages are separated by NUL characters, because a single message may contain multiple lines
	try:
		result = subprocess.run(["git", "-C", gitRepositoryPath, "-c", "i18n.logOutputEncoding=UTF-8", "log", "--no-merges", "--format=%B%x00", revisionRange], capture_output=True, check=True, encoding="utf-8", errors="replace")
	except subprocess.CalledProcessError as e:
		raise UserException("Reading git commit messages for '" + revisionRange + "' failed: " + str(e.stderr).strip())

	messageLines = []
	for commitMessage in result.stdout.split("\0"):
		for line in commitMessage.splitlines():
			line = line.strip()
			# Skip empty lines and duplicates (e.g. repeated "Bugfix" commits)
			if line != "" and line not in messageLines:
				messageLines.append(line)
	return messageLines

def getChangelogLines(gitRepositoryPath, revisionRange):
	"""User relevant changelog entries of the given revision range: only lines starting with CHANGELOG_PREFIX, prefix removed"""
	changelogLines = []
	lowerCasePrefix = CHANGELOG_PREFIX.lower()
	for messageLine in getCommitMessageLines(gitRepositoryPath, revisionRange):
		# Message lines are already stripped by getCommitMessageLines
		if messageLine.lower().startswith(lowerCasePrefix):
			changelogLine = messageLine[len(CHANGELOG_PREFIX):].strip()
			# Skip empty entries and duplicates that only differed in the prefix spelling
			if changelogLine != "" and changelogLine not in changelogLines:
				changelogLines.append(changelogLine)
	return changelogLines

def getChangelogLinesOfVersion(gitRepositoryPath, tagName):
	"""Changelog entries between the previous version tag and the given version tag"""
	versionTagNames = getVersionTagNamesUpTo(gitRepositoryPath, tagName)
	if len(versionTagNames) == 1:
		# Oldest version tag contains all commits since the initial commit
		return getChangelogLines(gitRepositoryPath, tagName)
	else:
		return getChangelogLines(gitRepositoryPath, versionTagNames[-2] + ".." + tagName)

def createVersionInfoContent(gitRepositoryPath, tagName):
	"""Version history of all version tags up to the given tag, newest first. Contains only changelog entries (see CHANGELOG_PREFIX)"""
	versionTagNames = getVersionTagNamesUpTo(gitRepositoryPath, tagName)
	content = ""
	for index in range(len(versionTagNames) - 1, -1, -1):
		versionTagName = versionTagNames[index]
		if index == 0:
			revisionRange = versionTagName
		else:
			revisionRange = versionTagNames[index - 1] + ".." + versionTagName

		changelogLines = getChangelogLines(gitRepositoryPath, revisionRange)
		# Versions without changelog entries are omitted
		if len(changelogLines) > 0:
			content += "Version " + versionTagName + "\n"
			for changelogLine in changelogLines:
				content += changelogLine + "\n"
			content += "\n"
	if content == "":
		# No changelog entries at all: empty file instead of a single line break
		return ""
	return content.rstrip("\n") + "\n"
