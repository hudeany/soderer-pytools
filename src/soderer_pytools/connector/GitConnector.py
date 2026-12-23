import os
import tempfile
import urllib
import logging
import subprocess
from soderer_pytools.utilities import Utilities

def checkGitCredentials(gitRepositoryUrl, gitUsername, gitPassword):
	try:
		getTagNames(gitRepositoryUrl, gitUsername, gitPassword)
		return True
	except Exception as e:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute checkGitCredentials")
		return False

def getDefaultBranchName(gitRepositoryUrl, gitUsername, gitPassword):
	repoUrl = createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword)
	result = subprocess.run(["git", "ls-remote", "--symref", repoUrl, "HEAD"], stdout=subprocess.PIPE, text=True)
	if result.returncode != 0:
		raise Exception("Git repository not reachable: " + str(gitRepositoryUrl))
	for line in result.stdout.splitlines():
		if line.startswith("ref:") and "refs/heads/" in line:
			return line.split("refs/heads/")[-1].split()[0]
	raise Exception("Cannot determine default branch of repository '" + gitRepositoryUrl + "'")

def getBranchNames(gitRepositoryUrl, gitUsername, gitPassword):
	repoUrl = createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword)
	result = subprocess.run(["git", "ls-remote", repoUrl], stdout=subprocess.PIPE, text=True)
	if result.returncode != 0:
		raise Exception("Git repository not reachable: " + str(gitRepositoryUrl))
	branchNames = []
	for line in result.stdout.splitlines():
		if "refs/heads/" in line and "^{}" not in line:
			branchName = line.split("refs/heads/")[-1]
			branchNames.append(branchName)
	return branchNames

def getTagNames(gitRepositoryUrl, gitUsername, gitPassword):
	repoUrl = createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword)
	result = subprocess.run(["git", "ls-remote", "--tags", repoUrl], stdout=subprocess.PIPE, text=True)
	if result.returncode != 0:
		raise Exception("Git repository not reachable: " + str(gitRepositoryUrl))
	tagNames = []
	for line in result.stdout.splitlines():
		if "refs/tags/" in line and "^{}" not in line:
			tagName = line.split("refs/tags/")[-1]
			tagNames.append(tagName)
	return tagNames

def getLatestCommitMessage(gitRepositoryUrl, gitUsername, gitPassword):
	return getLatestBranchCommitMessage(gitRepositoryUrl, gitUsername, gitPassword, getDefaultBranchName(gitRepositoryUrl, gitUsername, gitPassword))

def getLatestBranchCommitMessage(gitRepositoryUrl, gitUsername, gitPassword, branchName):
	if branchName == "trunk":
		branchName = getDefaultBranchName(gitRepositoryUrl, gitUsername, gitPassword)
	repositoryUrlWithCredentials = createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword)
	with tempfile.TemporaryDirectory() as tmpdirname:
		previousWorkingDirectory = os.getcwd()
		try:
			os.chdir(tmpdirname)

			returnValue = os.system("git clone --quiet --no-checkout --single-branch --branch '" + branchName + "' '" + repositoryUrlWithCredentials + "' .")
			if returnValue != 0:
				raise Exception("Cannot clone GIT repository '" + gitRepositoryUrl + "'")

			try:
				latestCommitMessage = subprocess.check_output(['git', 'log', '-1', '--pretty=%B'])
				if latestCommitMessage is not None:
					return latestCommitMessage.decode('UTF-8').strip()
				else:
					return None
			except subprocess.CalledProcessError as err:
				logging.exception("Error in getLatestCommitMessage")
				return None
		finally:
			os.chdir(previousWorkingDirectory)

def getLatestCommitHash(gitRepositoryUrl, gitUsername, gitPassword):
	return getLatestBranchCommitHash(gitRepositoryUrl, gitUsername, gitPassword, getDefaultBranchName(gitRepositoryUrl, gitUsername, gitPassword))

def getLatestBranchCommitHash(gitRepositoryUrl, gitUsername, gitPassword, branchName):
	if branchName == "trunk":
		branchName = getDefaultBranchName(gitRepositoryUrl, gitUsername, gitPassword)
	repoUrl = createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword)
	result = subprocess.run(["git", "ls-remote", repoUrl, "refs/heads/" + branchName], stdout=subprocess.PIPE, text=True)
	if result.returncode != 0:
		raise Exception("Git repository not reachable: " + str(gitRepositoryUrl))
	for line in result.stdout.splitlines():
		if "refs/heads/" + branchName in line:
			return line.split()[0]
	return None

def getTagCommitHash(gitRepositoryUrl, gitUsername, gitPassword, tagName):
	repoUrl = createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword)
	result = subprocess.run(["git", "ls-remote", "--tags", repoUrl, "refs/tags/" + tagName], stdout=subprocess.PIPE, text=True)
	if result.returncode != 0:
		raise Exception("Git repository not reachable: " + str(gitRepositoryUrl))
	for line in result.stdout.splitlines():
		if line.endswith("refs/tags/" + tagName):
			return line.split()[0]
	return None

def createTag(gitRepositoryUrl, gitUsername, gitPassword, authorEmail, branchName, tagNameToCreate, tagMessage):
	if branchName == "trunk":
		branchName = getDefaultBranchName(gitRepositoryUrl, gitUsername, gitPassword)

	repositoryUrlWithCredentials = createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword)
	with tempfile.TemporaryDirectory() as tmpdirname:
		previousWorkingDirectory = os.getcwd()
		try:
			os.chdir(tmpdirname)

			returnValue = os.system("git clone '" + repositoryUrlWithCredentials + "' .")
			if returnValue != 0:
				raise Exception("Cannot clone GIT repository '" + gitRepositoryUrl + "'")

			returnValue = os.system("git checkout '" + branchName + "'")
			if returnValue != 0:
				raise Exception("Cannot checkout GIT branch '" + branchName + "' from repository '" + gitRepositoryUrl + "'")

			returnValue = os.system("git config user.name \"" + Utilities.escapeForShell(gitUsername) + "\"")
			returnValue = os.system("git config user.email '" + authorEmail + "'")

			returnValue = os.system("git tag -a '" + tagNameToCreate + "' -m \"" + Utilities.escapeForShell(tagMessage) + "\"")
			if returnValue != 0:
				raise Exception("Cannot create GIT tag '" + tagNameToCreate + "' in local repository")

			returnValue = os.system("git push origin '" + tagNameToCreate + "'")
			if returnValue != 0:
				raise Exception("Cannot push GIT tag '" + tagNameToCreate + "' to repository '" + gitRepositoryUrl + "'")

			return True
		finally:
			os.chdir(previousWorkingDirectory)

def createBranch(gitRepositoryUrl, gitUsername, gitPassword, tagNameToBranch, branchNameToCreate):
	repositoryUrlWithCredentials = createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword)
	with tempfile.TemporaryDirectory() as tmpdirname:
		previousWorkingDirectory = os.getcwd()
		try:
			os.chdir(tmpdirname)

			returnValue = os.system("git clone --quiet '" + repositoryUrlWithCredentials + "' .")
			if returnValue != 0:
				raise Exception("Cannot clone GIT repository '" + gitRepositoryUrl + "'")

			returnValue = os.system("git fetch --quiet --all --tags")
			if returnValue != 0:
				raise Exception("Cannot fetch from GIT repository '" + gitRepositoryUrl + "'")

			returnValue = os.system("git checkout --quiet 'tags/" + tagNameToBranch + "'")
			if returnValue != 0:
				raise Exception("Cannot checkout from GIT repository '" + gitRepositoryUrl + "'")

			returnValue = os.system("git branch --quiet '" + branchNameToCreate + "'")
			if returnValue != 0:
				raise Exception("Cannot branch GIT repository '" + gitRepositoryUrl + "'")

			returnValue = os.system("git push --quiet -u origin '" + branchNameToCreate + "'")
			if returnValue != 0:
				raise Exception("Cannot push branch to GIT repository '" + gitRepositoryUrl + "'")

			return True
		finally:
			os.chdir(previousWorkingDirectory)

def createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword):
	if gitRepositoryUrl.lower().startswith("https://"):
		protocol = "https://"
		gitRepositoryUrl = gitRepositoryUrl[8:]
	elif gitRepositoryUrl.lower().startswith("http://"):
		protocol = "http://"
		gitRepositoryUrl = gitRepositoryUrl[7:]
	else:
		protocol = "https://"
	return protocol + gitUsername + ":" + urllib.parse.quote(gitPassword, safe='') + "@" + gitRepositoryUrl

def checkoutTag(gitRepositoryUrl, gitUsername, gitPassword, tagName, localPath):
	if tagName == "trunk" or tagName == getDefaultBranchName(gitRepositoryUrl, gitUsername, gitPassword):
		projectFilePath = "HEAD"
	else:
		projectFilePath = "tags/" + tagName
	repositoryUrlWithCredentials = createRepositoryConnectionUrl(gitRepositoryUrl, gitUsername, gitPassword)
	with tempfile.TemporaryDirectory() as tmpdirname:
		previousWorkingDirectory = os.getcwd()
		try:
			os.chdir(tmpdirname)

			returnValue = os.system("git clone \"" + repositoryUrlWithCredentials + "\" .")
			if returnValue != 0:
				raise Exception("Cannot clone GIT repository '" + gitRepositoryUrl + "'")

			returnValue = os.system("git checkout \"" + projectFilePath + "\"")
			if returnValue != 0:
				raise Exception("Cannot checkout GIT '" + projectFilePath + "' from repository '" + gitRepositoryUrl + "'")
			
			if not os.path.isdir(localPath) and not os.path.exists(localPath):
				os.makedirs(localPath)

			returnValue = os.system("cp -rT \"" + tmpdirname + "\" \"" + localPath + "\"")
			if returnValue != 0:
				raise Exception("Cannot copy GIT '" + projectFilePath + "' from repository '" + gitRepositoryUrl + "' to '" + localPath + "'")
		finally:
			os.chdir(previousWorkingDirectory)
