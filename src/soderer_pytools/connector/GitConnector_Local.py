import git
import tempfile

COMMIT_MESSAGE_LIMIT_FOR_TAG_COMMENT = 20

def getDefaultBranchName(gitRepositoryLocalPath):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	return gitRepository.head.reference.name

def getTagNames(gitRepositoryLocalPath):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	tags = sorted(gitRepository.tags, key=lambda t: t.commit.committed_datetime)
	tagNames = []
	for tag in tags:
		tagNames.append(str(tag))
	return tagNames

def getBranchNames(gitRepositoryLocalPath):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	branches = sorted(gitRepository.branches, key=lambda t: t.commit.committed_datetime)
	branchNames = []
	for branch in branches:
		branchNames.append(str(branch))
	return branchNames

def getLatestCommitMessage(gitRepositoryLocalPath):
	return getLatestBranchCommitMessage(gitRepositoryLocalPath, getDefaultBranchName(gitRepositoryLocalPath))

def getLatestBranchCommitMessage(gitRepositoryLocalPath, branchName):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	if branchName == getDefaultBranchName(gitRepositoryLocalPath):
		defaultBranch = gitRepository.head.reference
		return defaultBranch.commit.message
	else:
		for branch in gitRepository.branches:
			if branch.name == branchName:
				return branch.commit.message
		return None

def getLatestCommitHash(gitRepositoryLocalPath):
	return getLatestBranchCommitHash(gitRepositoryLocalPath, getDefaultBranchName(gitRepositoryLocalPath))

def getLatestBranchCommitHash(gitRepositoryLocalPath, branchName):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	if branchName == getDefaultBranchName(gitRepositoryLocalPath):
		return gitRepository.head.reference.commit.hexsha
	else:
		for branch in gitRepository.branches:
			if branch.name == branchName:
				return branch.commit.hexsha
		return None

def getTagCommitHash(gitRepositoryLocalPath, tagName):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	for tag in gitRepository.tags:
		if str(tag) == tagName:
			return tag.commit.hexsha
	return None

def createTag(gitRepositoryLocalPath, branchName, tagNameToCreate, tagMessage):
	if branchName == "trunk":
		branchName = getDefaultBranchName(gitRepositoryLocalPath)

	with tempfile.TemporaryDirectory() as tmpdirname:
		branchToTag = None
		gitRepository = git.Repo.clone_from(gitRepositoryLocalPath, tmpdirname)
		if branchName == getDefaultBranchName(gitRepositoryLocalPath):
			branchToTag = gitRepository.head.reference
		else:
			for branch in gitRepository.branches:
				if branch.name == branchName:
					branchToTag = branch
					break
		if branchToTag is None:
			gitRepository.close()
			return None
		else:
			branchToTag.checkout()
		try:
			tag = gitRepository.create_tag(tagNameToCreate, message=tagMessage)
			gitRepository.remotes.origin.push(tag)
		finally:
			# Running git processes keep file handles open, which prevents deleting the temporary directory on Windows
			gitRepository.close()

def createBranch(gitRepositoryLocalPath, tagNameToBranch, branchNameToCreate, branchMessage):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	gitRepository.git.checkout(tagNameToBranch)
	gitRepository.create_head(branchNameToCreate, logmsg=branchMessage)

def checkoutTag(gitRepositoryLocalPath, checkoutBaseDestinationPath, tagName) :
	gitRepository = git.Repo.clone_from(gitRepositoryLocalPath, checkoutBaseDestinationPath)
	try:
		gitRepository.git.checkout(tagName)
	finally:
		gitRepository.close()

def cloneDefaultBranch(gitRepositoryLocalPath, checkoutDestinationPath):
	gitRepository = git.Repo.clone_from(gitRepositoryLocalPath, checkoutDestinationPath)
	try:
		defaultBranchName = getDefaultBranchName(gitRepositoryLocalPath)
		gitRepository.git.checkout(defaultBranchName)
	finally:
		# Running git processes keep file handles open, which prevents deleting a temporary checkout directory on Windows.
		# The returned repository object stays usable, GitPython restarts its processes on demand.
		gitRepository.close()
	return gitRepository

def commitFiles(gitRepositoryLocalPath, filePaths, commitMessage):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	if gitRepository.head.is_detached:
		raise Exception("Cannot commit: repository at '" + gitRepositoryLocalPath + "' is in detached HEAD state (not on a branch)")
	branchName = gitRepository.head.reference.name
	gitRepository.index.add(filePaths)
	gitRepository.index.commit(commitMessage)
	gitRepository.remotes.origin.push(branchName)

def getCommitMessagesSince(gitRepositoryLocalPath, sinceTagName=None, maxCount=COMMIT_MESSAGE_LIMIT_FOR_TAG_COMMENT):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	revisionRange = (sinceTagName + "..HEAD") if sinceTagName is not None else "HEAD"
	# Fetch one more than maxCount, so we can tell if there were more commits than the limit
	commits = list(gitRepository.iter_commits(revisionRange, max_count=maxCount + 1))
	truncated = len(commits) > maxCount
	commits = commits[:maxCount]
	return [commit.message.strip() for commit in commits], truncated

def getTagMessage(gitRepositoryLocalPath, tagName):
	gitRepository = git.Repo(gitRepositoryLocalPath)
	for tag in gitRepository.tags:
		if str(tag) == tagName:
			# Annotated tags carry their own message on tag.tag; lightweight tags have no
			# TagObject and fall back to the referenced commit's message.
			if tag.tag is not None:
				return tag.tag.message.strip()
			else:
				return tag.commit.message.strip()
	return None

def getFileContentOfTag(gitRepositoryLocalPath, tagName, filePath):
	"""Returns the content of a file as stored in the given tag, or None if the tag or the file does not exist."""
	gitRepository = git.Repo(gitRepositoryLocalPath)
	for tag in gitRepository.tags:
		if str(tag) == tagName:
			try:
				# Path separator inside a git tree is always "/"
				blob = tag.commit.tree / filePath
			except KeyError:
				return None
			return blob.data_stream.read().decode("utf-8")
	return None
