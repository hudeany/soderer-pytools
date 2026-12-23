import sys
import logging
import urllib.request, urllib.error, urllib.parse

import xml.etree.ElementTree as ET

from soderer_pytools.utilities import Utilities

def checkCloudCredentials(cloudUrl, cloudUsername, cloudPassword):
	try:
		response = Utilities.executeHttpRequest("GET", cloudUrl + "/ocs/v1.php/cloud/users/" + urllib.parse.quote(cloudUsername), cloudUsername, cloudPassword, {"OCS-APIRequest": "true"})
		return response["httpcode"] == 200
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request checkCloudCredentials")
		raise Exception("NextCloud is not reachable: " + cloudUrl)

def getUserInfomation(cloudUrl, cloudUsername, cloudPassword, userToRead):
	try:
		response = Utilities.executeHttpRequest("GET", cloudUrl + "/ocs/v1.php/cloud/users/" + urllib.parse.quote(userToRead), cloudUsername, cloudPassword, {"OCS-APIRequest": "true"})
		if response["httpcode"] != 200:
			return None
		else:
			userInformation = {}
			userInformation["username"] = userToRead
			xml = ET.fromstring(response["responsebody"])
			userInformation["email"] = xml.findtext(".//data/email")
			userInformation["displayname"] = xml.findtext(".//data/displayname")

			return userInformation
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request getUserInfomation")
		return None

def getAllShares(cloudUrl, cloudUsername, cloudPassword):
	try:
		response = Utilities.executeHttpRequest("GET", cloudUrl + "/ocs/v2.php/apps/files_sharing/api/v1/shares", cloudUsername, cloudPassword, {"OCS-APIRequest": "true"})
		if response["httpcode"] != 200:
			return None
		else:
			sharedItems = []
			xml = ET.fromstring(response["responsebody"])
			for sharedItemElement in xml.findall(".//data//element"):
				sharedItem = {}
				cloudToken = sharedItemElement.findtext("token")
				sharedItem["token"] = cloudToken
				sharedItem["downloadUrl"] = cloudUrl + "/index.php/s/" + cloudToken + "/download"
				sharedItem["path"] = sharedItemElement.findtext("path")
				sharedItem["itemType"] = sharedItemElement.findtext("item_type")
				sharedItems.append(sharedItem)
			return sharedItems
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request getAllShares")
		return None

def createPublicShare(cloudUrl, cloudUsername, cloudPassword, cloudFilePath):
	try:
		parameters = {}
		parameters["path"] = cloudFilePath
		parameters["shareType"] = "3" # 0 = user; 1 = group; 3 = public link; 4 = email; 6 = federated cloud share; 7 = circle; 10 = Talk conversation
		response = Utilities.executeHttpRequest("POST", cloudUrl + "/ocs/v2.php/apps/files_sharing/api/v1/shares", cloudUsername, cloudPassword, {"OCS-APIRequest": "true"}, parameters)
		if response["httpcode"] == 200:
			xml = ET.fromstring(response["responsebody"])
			for fileElement in xml.findall(".//data"):
				token = fileElement.findtext("token")
				return token
		else:
			return None
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request createPublicShare")
		raise Exception("Cannot execute nextcloud request createPublicShare")

def uploadFile(cloudUrl, cloudUsername, cloudPassword, localFilePath, destinationFilePath):
	try:
		return Utilities.uploadFileByCurl(cloudUrl + "/remote.php/dav/files/" + cloudUsername + Utilities.urlencodeFilePath(destinationFilePath), cloudUsername, cloudPassword, localFilePath)
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request uploadFile")
		return False

def downloadFile(cloudUrl, cloudUsername, cloudPassword, cloudFilePath, localFilePath):
	try:
		response = Utilities.executeHttpRequest("GET", cloudUrl + "/remote.php/dav/files/" + cloudUsername + Utilities.urlencodeFilePath(cloudFilePath), cloudUsername, cloudPassword, outputFilePath = localFilePath)
		return response["httpcode"] == 200
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request downloadFile")
		return False

def getFilesOfFolder(cloudUrl, cloudUsername, cloudPassword, cloudFolderPath):
	try:
		headers = {}
		headers["Depth"] = "1"
		response = Utilities.executeHttpRequest("PROPFIND", cloudUrl + "/remote.php/dav/files/" + cloudUsername + Utilities.urlencodeFilePath(cloudFolderPath), cloudUsername, cloudPassword, headers)
		if response["httpcode"] != 207:
			return None
		else:
			files = []
			xml = ET.fromstring(response["responsebody"])
			for fileElement in xml.findall(".//{DAV:}response"):
				resourcetype = fileElement.findtext("{DAV:}resourcetype//{DAV:}collection")
				if resourcetype is None:
					filePath = fileElement.findtext("{DAV:}href")
					fileName = filePath.replace("/remote.php/dav/files/" + cloudUsername, "").replace(cloudFolderPath + "/", "")
					if Utilities.isNotBlank(fileName):
						files.append(fileName)
			return files
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request getFilesOfFolder")
		return False

def moveFile(cloudUrl, cloudUsername, cloudPassword, oldFilePath, newFilePath):
	try:
		requestHeaders = {}
		requestHeaders["Destination"] = cloudUrl + "/remote.php/dav/files/" + cloudUsername + newFilePath
		response = Utilities.executeHttpRequest("MOVE", cloudUrl + "/remote.php/dav/files/" + cloudUsername + Utilities.urlencodeFilePath(oldFilePath), cloudUsername, cloudPassword, requestHeaders)
		return response["httpcode"] == 201
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request moveFile")
		return False

def existsFolder(cloudUrl, cloudUsername, cloudPassword, cloudFolderPath):
	try:
		headers = {}
		headers["Depth"] = "0"
		response = Utilities.executeHttpRequest("PROPFIND", cloudUrl + "/remote.php/dav/files/" + cloudUsername + Utilities.urlencodeFilePath(cloudFolderPath), cloudUsername, cloudPassword, headers)
		return response["httpcode"] == 207
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request existsFolder")
		return False

def existsFile(cloudUrl, cloudUsername, cloudPassword, cloudFilePath):
	try:
		headers = {}
		headers["Depth"] = "0"
		response = Utilities.executeHttpRequest("PROPFIND", cloudUrl + "/remote.php/dav/files/" + cloudUsername + Utilities.urlencodeFilePath(cloudFilePath), cloudUsername, cloudPassword, headers)
		return response["httpcode"] == 207
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request existsFile")
		return False

def createFolder(cloudUrl, cloudUsername, cloudPassword, cloudFolderPathcreateFolder):
	try:
		response = Utilities.executeHttpRequest("MKCOL", cloudUrl + "/remote.php/dav/files/" + cloudUsername + Utilities.urlencodeFilePath(cloudFolderPathcreateFolder), cloudUsername, cloudPassword)
		return response["httpcode"] == 201
	except Exception:
		if Utilities.isDebugMode():
			logging.exception("Cannot execute nextcloud request createFolder")
		return False
