import os
import logging
import subprocess
import shutil

import xml.etree.ElementTree as ET

from soderer_pytools.utilities import Utilities

def checkSvnCredentials(svnRepositoryUrl, username, password):
	try:
		response = Utilities.executeHttpRequest("GET", svnRepositoryUrl, username, password)
		if response["httpcode"] == 403:
			raise Exception("Permission denied for '" + svnRepositoryUrl + "'")
		else:
			return response["httpcode"] == 200
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute syn request checkSvnCredentials")
		raise Exception("Svn is not reachable: " + svnRepositoryUrl)

def getProjectBranches(svnRepositoryUrl, username, password):
	response = Utilities.executeHttpRequest("PROPFIND", svnRepositoryUrl + "/branches", username, password, {"Depth": "1"})
	if response["httpcode"] == 403:
		raise Exception("Permission denied for '" + svnRepositoryUrl + "'")
	elif response["httpcode"] != 207:
		return None
	else:
		branches = []
		xmlString = response["responsebody"]
		xml = ET.fromstring(xmlString)
		for fileElement in xml.findall(".//{DAV:}response"):
			path = fileElement.findtext("{DAV:}href")
			subPath = Utilities.removeSuffix(path.split("/branches/", 1)[1], "/")
			if Utilities.isNotBlank(subPath):
				branches.append(subPath)
		return branches

def getProjectTags(svnRepositoryUrl, username, password):
	response = Utilities.executeHttpRequest("PROPFIND", svnRepositoryUrl + "/tags", username, password, {"Depth": "1"})
	if response["httpcode"] == 403:
		raise Exception("Permission denied for '" + svnRepositoryUrl + "'")
	elif response["httpcode"] != 207:
		return None
	else:
		tags = []
		xml = ET.fromstring(response["responsebody"])
		for fileElement in xml.findall(".//{DAV:}response"):
			path = fileElement.findtext("{DAV:}href")
			subPath = Utilities.removeSuffix(path.split("/tags/", 1)[1], "/")
			if Utilities.isNotBlank(subPath):
				tags.append(subPath)
		return tags

def branchExists(svnRepositoryUrl, username, password, branchName):
	response = Utilities.executeHttpRequest("PROPFIND", svnRepositoryUrl + "/branches/" + branchName, username, password, {"Depth": "0"})
	if response["httpcode"] == 403:
		raise Exception("Permission denied for '" + svnRepositoryUrl + "'")
	elif response["httpcode"] == 404:
		return False
	elif response["httpcode"] == 207:
		return True
	else:
		raise Exception("Unexpected return code for branchExists: " + str(response["httpcode"]))
		return tags

def tagExists(svnRepositoryUrl, username, password, tag):
	response = Utilities.executeHttpRequest("PROPFIND", svnRepositoryUrl + "/tags/" + tag, username, password, {"Depth": "0"})
	if response["httpcode"] == 403:
		raise Exception("Permission denied for '" + svnRepositoryUrl + "'")
	elif response["httpcode"] == 404:
		return False
	elif response["httpcode"] == 207:
		return True
	else:
		raise Exception("Unexpected return code for tagExists: " + str(response["httpcode"]))

def createBranch(svnRepositoryUrl, username, password, tag, branchName, comment):
	sourceUrl = svnRepositoryUrl + "/tags/" + tag
	destination = svnRepositoryUrl + "/branches/" + branchName
	returnValue = os.system("svn copy --non-interactive --username \"" + Utilities.escapeForShell(username) + "\" --password \"" + Utilities.escapeForShell(password) + "\" " + sourceUrl + " " + destination + " -m \"" + Utilities.escapeForShell(comment) + "\"")
	return returnValue == 0

def createTag(svnRepositoryUrl, username, password, branch, tag, comment):
	if "trunk" == branch.lower():
		sourceUrl = svnRepositoryUrl + "/trunk"
	else:
		sourceUrl = svnRepositoryUrl + "/branches/" + branch
	destination = svnRepositoryUrl + "/tags/" + tag
	returnValue = os.system("svn copy --non-interactive --username \"" + Utilities.escapeForShell(username) + "\" --password \"" + Utilities.escapeForShell(password) + "\" " + sourceUrl + " " + destination + " -m \"" + Utilities.escapeForShell(comment) + "\"")
	return returnValue == 0

def getTagRevisionNumber(svnRepositoryUrl, username, password, tag):
	response = Utilities.executeHttpRequest("PROPFIND", svnRepositoryUrl + "/tags/" + tag, username, password, {"Depth": "0"})
	if response["httpcode"] == 403:
		raise Exception("Permission denied for '" + svnRepositoryUrl + "'")
	elif response["httpcode"] != 207:
		return None
	else:
		branches = []
		xml = ET.fromstring(response["responsebody"])
		revisionNumber = xml.findtext(".//{DAV:}response/{DAV:}propstat/{DAV:}prop/{DAV:}version-name")
		return revisionNumber

def getLatestCommitCommentInProjectBranch(svnRepositoryUrl, username, password, branchName):
	svnOutput = None
	try:
		if branchName == "trunk":
			subProcess = subprocess.Popen("svn log -l1 --username \"" + Utilities.escapeForShell(username) + "\" --password \"" + Utilities.escapeForShell(password) + "\" " + svnRepositoryUrl + "/" + branchName, shell=True, stdout=subprocess.PIPE)
		else:
			subProcess = subprocess.Popen("svn log -l1 --username \"" + Utilities.escapeForShell(username) + "\" --password \"" + Utilities.escapeForShell(password) + "\" " + svnRepositoryUrl + "/branches/" + branchName, shell=True, stdout=subprocess.PIPE)
		processOutput, processError = subProcess.communicate()
		if processError is None and processOutput is not None and processOutput.decode("UTF-8").strip() != "":
			svnOutput = processOutput.decode("UTF-8")
		else:
			if Utilities.isDebugMode():
				logging.exception("Cannot read latestCommitCommentInProjectBranch")
			return None
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot read latestCommitCommentInProjectBranch")
		return None

	comment = ""
	for line in svnOutput.strip().split("\n"):
		if Utilities.isBlank(line):
			comment = ""
		else:
			if len(comment) > 0:
				comment = comment + "\n"
			comment = comment + line

	comment = comment.strip("-").strip()
	return comment

def checkinFiles(svnRepositoryUrl, username, password, localFilesBySvnSubpath, comment):
	localSvnTempPath = "/tmp/svnTempCheckout"
	if os.path.isdir(localSvnTempPath):
		shutil.rmtree(localSvnTempPath)

	tagName = "trunk"

	try:
		checkoutTag(svnRepositoryUrl, username, password, tagName, localSvnTempPath)
		for svnSubpath in localFilesBySvnSubpath:
			svnSubpathPart = ""
			if Utilities.isNotBlank(svnSubpath):
				svnSubpathPart = "/" + svnSubpath
			for localFilePath in localFilesBySvnSubpath[svnSubpath]:
				localFileName = os.path.basename(localFilePath)
				shutil.copyfile(localFilePath, localSvnTempPath + svnSubpathPart + "/" + localFileName)
				returnValue = os.system("svn add --non-interactive --username \"" + Utilities.escapeForShell(username) + "\" --password \"" + Utilities.escapeForShell(password) + "\" \"" + localSvnTempPath + svnSubpathPart + "/" + localFileName + "\" > /dev/null")
				if returnValue != 0:
					if os.path.isdir(localSvnTempPath):
						shutil.rmtree(localSvnTempPath)
					raise Exception("Cannot add file to " + svnRepositoryUrl + "/" + tagName)
		returnValue = os.system("svn commit --non-interactive --username \"" + Utilities.escapeForShell(username) + "\" --password \"" + Utilities.escapeForShell(password) + "\" \"" + localSvnTempPath + "\" -m \"" + Utilities.escapeForShell(comment) + "\"")
		if returnValue != 0:
			if os.path.isdir(localSvnTempPath):
				shutil.rmtree(localSvnTempPath)
			raise Exception("Cannot commit to " + svnRepositoryUrl + "/" + tagName)
		shutil.rmtree(localSvnTempPath)
	except Exception as e:
		if os.path.isdir(localSvnTempPath):
			shutil.rmtree(localSvnTempPath)
		if Utilities.isDebugMode():
			logging.exception("Cannot checkinFilesToSvnPath")
		raise e

def checkoutTag(svnRepositoryUrl, username, password, tagName, localPath):
	try:
		projectFilePath = "trunk" if tagName == "trunk" else ("tags/" + tagName)
		returnValue = os.system("svn checkout --non-interactive --username \"" + Utilities.escapeForShell(username) + "\" --password \"" + Utilities.escapeForShell(password) + "\" \"" + svnRepositoryUrl + "/" + projectFilePath + "\" \"" + localPath + "\" > /dev/null")
		if returnValue != 0:
			if os.path.isdir(localPath):
				shutil.rmtree(localPath)
			raise Exception("Cannot checkout " + svnRepositoryUrl + "/" + projectFilePath)
	except Exception as e:
		if os.path.isdir(localPath):
			shutil.rmtree(localPath)
		if Utilities.isDebugMode():
			logging.exception("Cannot checkoutFilesFromSvnPath")
		raise e
