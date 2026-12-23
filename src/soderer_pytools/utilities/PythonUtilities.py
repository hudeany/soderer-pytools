import html
import re
import zipfile

from email.parser import BytesParser

# Link lines of a pip index file as written by createIndexContent
INDEX_ENTRY_PATTERN = re.compile(r'<a [^>]*>([^<]+)</a><br>')

def getNormalizedProjectName(projectName):
	"""
	Returns the project name as pip uses it in index urls, e.g. "My_Lib" -> "my-lib" (see PEP 503).
	"""
	return re.sub(r"[-_.]+", "-", projectName).lower()

def replaceProjectVersion(pyprojectContent, version):
	"""
	Replaces the value of "version" in section "[project]" of a pyproject.toml content.
	Raises an exception if there is no such static version.
	"""
	projectSectionMatch = re.search(r'^\[project\][^\n]*\n(?:(?!\[)[^\n]*(?:\n|$))*', pyprojectContent, re.MULTILINE)
	if projectSectionMatch is not None:
		projectSection, replacementCount = re.subn(r'^(version\s*=\s*)(?:"[^"\n]*"|\'[^\'\n]*\')', lambda match: match.group(1) + '"' + version + '"', projectSectionMatch.group(0), count=1, flags=re.MULTILINE)
		if replacementCount == 1:
			return pyprojectContent[:projectSectionMatch.start()] + projectSection + pyprojectContent[projectSectionMatch.end():]
	raise Exception("Missing entry 'version = \"...\"' in section '[project]' of pyproject.toml")

def readWheelMetadata(wheelFilePath):
	"""
	Returns the metadata of a wheel file. Values are available by name, e.g. metadata["Name"], metadata["Version"] or metadata["Requires-Python"] (None if missing).
	"""
	with zipfile.ZipFile(wheelFilePath) as wheelFile:
		for entryName in wheelFile.namelist():
			if re.fullmatch(r"[^/]+\.dist-info/METADATA", entryName):
				return BytesParser().parsebytes(wheelFile.read(entryName))
	raise Exception("Missing metadata in wheel file: " + str(wheelFilePath))

def createIndexContent(projectName, wheelFileName, wheelUrl, sha256Checksum, requiresPython=None, existingIndexContent=None):
	"""
	Returns the content of a pip index file (PEP 503) with a link to the given wheel file.
	The links of an existing index are kept, only a link to the same wheel file name is replaced.
	"""
	indexEntries = {}
	if existingIndexContent is not None:
		for match in INDEX_ENTRY_PATTERN.finditer(existingIndexContent):
			indexEntries[match.group(1)] = match.group(0)

	requiresPythonAttribute = "" if requiresPython is None else " data-requires-python=\"" + html.escape(requiresPython) + "\""
	indexEntries[html.escape(wheelFileName)] = "<a href=\"" + html.escape(wheelUrl + "#sha256=" + sha256Checksum) + "\"" + requiresPythonAttribute + ">" + html.escape(wheelFileName) + "</a><br>"

	return "\n".join([
		"<!DOCTYPE html>",
		"<html>",
		"<head><meta charset=\"UTF-8\"><title>" + html.escape(projectName) + "</title></head>",
		"<body>",
		*indexEntries.values(),
		"</body>",
		"</html>"
	]) + "\n"
