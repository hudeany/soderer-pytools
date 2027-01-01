import os
import time
import random
import logging
import github

from soderer_pytools.utilities import Colors
from soderer_pytools.utilities import Utilities
from soderer_pytools.utilities.Version import Version
from soderer_pytools.dialog import DialogUtilities

# See PyGithub sources and documentation at: https://github.com/PyGithub/PyGithub

# Set to True after any successful authenticated operation; applications read it to show the login state
credentialsVerified = False

def _setCredentialsVerified():
	global credentialsVerified
	credentialsVerified = True

class GitHubCredentials:
	username = None
	accesstoken = None

	def __init__(self, username=None, accesstoken=None):
		self.username = username
		self.accesstoken = accesstoken

	def getUsername(self):
		return self.username
	def setUsername(self, value):
		self.username = value

	def getAccessToken(self):
		return self.accesstoken
	def setAccessToken(self, value):
		self.accesstoken = value

def _callGitHubApiWithRetry(apiFunction, maxAttempts=4, initialDelaySeconds=2):
	"""
	Calls apiFunction() and retries with exponential backoff on transient errors
	(e.g. urllib3 "too many 5xx error responses", connection resets, GitHub secondary
	rate limits). Raises the last exception if all attempts fail.
	"""
	lastException = None
	for attempt in range(1, maxAttempts + 1):
		try:
			return apiFunction()
		except github.UnknownObjectException:
			# Missing repository (404), a retry would not change the result
			raise
		except Exception as exception:
			lastException = exception
			if attempt == maxAttempts:
				break
			delaySeconds = initialDelaySeconds * (2 ** (attempt - 1)) + random.uniform(0, 1)
			if Utilities.isDebugMode():
				logging.warning("GitHub API call failed (attempt " + str(attempt) + "/" + str(maxAttempts) + "), retrying in " + "{:.1f}".format(delaySeconds) + "s: " + str(exception))
			time.sleep(delaySeconds)
	raise lastException

def acquireCredentials():
	"""
	Asks for the GitHub access token. The username is read from GitHub, so it always matches the token.
	Returns None if cancelled.
	"""
	while True:
		print("Please enter GitHub AccessToken (Blank => Cancel):")
		accessToken = DialogUtilities.flushStdInAndGetPassword(" > ").strip()
		if accessToken == "":
			return None

		try:
			username = getUsernameOfAccessToken(accessToken)
		except Exception as e:
			if Utilities.isDebugMode():
				logging.exception("Error in GitHubConnector.acquireCredentials")
			print(Colors.RED + "Cannot check GitHub credentials: " + str(e) + Colors.RESET)
			continue

		if username is None:
			print(Colors.RED + "Invalid GitHub credentials" + Colors.RESET)
		else:
			print("GitHub username: " + username)
			print()
			_setCredentialsVerified()
			return GitHubCredentials(username, accessToken)

def getUsernameOfAccessToken(accessToken):
	"""
	Returns the username the access token belongs to, or None if GitHub rejects the token.
	Other problems (e.g. no network connection) are raised as exception.
	"""
	githubSession = github.Github(auth=github.Auth.Token(accessToken), retry=None)
	try:
		# The session object alone does not send any request, so an invalid token is only noticed here
		return githubSession.get_user().login
	except github.BadCredentialsException:
		return None
	finally:
		githubSession.close()

def checkCredentials(gitHubCredentials):
	"""
	Returns True if GitHub accepts the access token. Raises an exception if GitHub is not reachable.
	"""
	return getUsernameOfAccessToken(gitHubCredentials.getAccessToken()) is not None

def createSession(gitHubCredentials):
	auth = github.Auth.Token(gitHubCredentials.getAccessToken())
	return github.Github(auth=auth)

def getLatestRelease(gitHubCredentials, projectGitHubPath):
	auth = github.Auth.Token(gitHubCredentials.getAccessToken())
	githubSession = github.Github(auth=auth)

	def _fetch():
		gitHubRepository = githubSession.get_repo(projectGitHubPath)
		latestGitHubRelease = None
		for release in gitHubRepository.get_releases():
			releaseVersion = Version.getFirstVersionFromText(release.title, 2)
			if releaseVersion is not None and (latestGitHubRelease is None or Version.parseVersionNumber(latestGitHubRelease).compareTo(releaseVersion) < 0):
				latestGitHubRelease = str(releaseVersion)
		return latestGitHubRelease

	latestGitHubRelease = _callGitHubApiWithRetry(_fetch)
	_setCredentialsVerified()
	return latestGitHubRelease

def getLatestReleaseWithSession(githubSession:github.Github, projectGitHubPath):
	def _fetch():
		gitHubRepository = githubSession.get_repo(projectGitHubPath)
		latestGitHubRelease = None
		for release in gitHubRepository.get_releases():
			releaseVersion = Version.getFirstVersionFromText(release.title, 2)
			if releaseVersion is not None and (latestGitHubRelease is None or Version.parseVersionNumber(latestGitHubRelease).compareTo(releaseVersion) < 0):
				latestGitHubRelease = str(releaseVersion)
		return latestGitHubRelease

	latestGitHubRelease = _callGitHubApiWithRetry(_fetch)
	_setCredentialsVerified()
	return latestGitHubRelease

def createNewRelease(gitHubCredentials, projectGitHubPath, releaseVersion, releaseName, releaseMessage, releaseAssetFiles):
	auth = github.Auth.Token(gitHubCredentials.getAccessToken())
	githubSession = github.Github(auth=auth)
	gitHubRepository = githubSession.get_repo(projectGitHubPath)

	masterBranch = gitHubRepository.get_branch(gitHubRepository.default_branch)
	masterBranchSha = masterBranch.commit.sha

	print("GitHub master branch: " + str(masterBranch.name) + " " + str(masterBranchSha))

	gitHubRelease = None
	for release in gitHubRepository.get_releases():
		if releaseVersion == str(Version.getFirstVersionFromText(release.title, 2)):
			gitHubRelease = release
			break

	if gitHubRelease is None:
		try:
			gitHubTag = gitHubRepository.get_git_tag(releaseVersion)
		except Exception:
			gitHubTag = None

		if gitHubTag is None:
			gitHubTag = gitHubRepository.create_git_tag(
				releaseVersion,
				releaseName,
				masterBranchSha,
				type="commit")
			print("Created GitHub tag: " + str(gitHubTag.tag) + " " + str(gitHubTag.sha))

			# This makes the created tag visible in GitHub WebGUI
			gitHubReference = gitHubRepository.create_git_ref("refs/tags/" + gitHubTag.tag, gitHubTag.sha)
			print("Created GitHub reference: " + str(gitHubReference.ref))
		else:
			print("Using existing GitHub tag: " + str(gitHubTag.tag) + " " + str(gitHubTag.sha))

		gitHubRelease = gitHubRepository.create_git_release(
			gitHubTag.tag,
			releaseName,
			releaseMessage,
			draft=False,
			prerelease=False,
			generate_release_notes=False,
			target_commitish=gitHubRepository.default_branch,
		)
		print("Created GitHub release: " + str(gitHubRelease.title))
	else:
		print("Using existing GitHub release: " + str(gitHubRelease.title))

	for releaseAssetFile in releaseAssetFiles:
		releaseAssetFileName = os.path.basename(releaseAssetFile)
		existingAsset = None
		for asset in gitHubRelease.get_assets():
			if releaseAssetFileName == asset.name:
				existingAsset = asset
				break
		if existingAsset is None:
			print("Uploading GitHub release asset file: " + str(releaseAssetFile))
			gitHubRelease.upload_asset(releaseAssetFile)
			print("Uploaded GitHub release asset file: " + str(releaseAssetFileName))
		else:
			print("GitHub release asset file already exists: " + str(releaseAssetFileName))

	githubSession.close()
	_setCredentialsVerified()
	return True
