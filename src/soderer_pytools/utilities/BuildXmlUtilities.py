import re
import xml.etree.ElementTree as ET

from soderer_pytools.utilities.UserException import UserException

# Prefix of the Ant properties in build.xml that declare the dependencies of the Maven POM.
# Value format: "groupId:artifactId:version" or "groupId:artifactId:version:optional"
MAVEN_DEPENDENCY_PREFIX = "mavenDependency."

# Guard against cyclic property definitions like a=${b}, b=${a}
MAX_PROPERTY_EXPANSION_DEPTH = 10

PROPERTY_REFERENCE_PATTERN = re.compile(r"\$\{([^}]+)\}")

# Download tasks in build.xml: plain Ant <get> and the AntBuildHelp tasks <getDependency>/<getMavenDependency>,
# optionally with a namespace prefix (e.g. <abh:getDependency .../>), self-closing or not
DOWNLOAD_TASK_PATTERN = re.compile(r'<(?:[\w\-]+:)?(get|getDependency|getMavenDependency)\b[^>]*>')
ATTRIBUTE_PATTERN = re.compile(r'([\w:\-]+)\s*=\s*"([^"]*)"')
VERSION_REFERENCE_PATTERN = re.compile(r'\$\{([\w.\-]+)\.version\}')
URL_ATTRIBUTE_NAMES = ("src", "url", "downloadUrl")

# Download URL from Maven Central, whose version path segment is a "${<lib>.version}" property,
# e.g. https://repo1.maven.org/maven2/org/apache/ant/ant/${apacheant.version}/ant-${apacheant.version}.jar
MAVEN_CENTRAL_URL_PATTERN = re.compile(r'^https?://(?:repo1\.maven\.org|repo\.maven\.apache\.org)/maven2/(.+)/([^/]+)/\$\{[\w.\-]+\.version\}/')

def readProperties(buildXmlContent):
	"""Returns the raw values of all top-level <property name="..." value="..."/> definitions of a build.xml in document order.
	Like in Ant, the first definition of a property wins. Properties from files (<property file="..."/>) or tasks like <loadfile> are not included."""
	root = ET.fromstring(buildXmlContent)
	properties = {}
	for propertyElement in root.findall("property"):
		if "name" in propertyElement.attrib and "value" in propertyElement.attrib:
			properties.setdefault(propertyElement.attrib["name"], propertyElement.attrib["value"])
	return properties

def expandPropertyValue(value, properties, depth = 0):
	"""Replaces all ${...} references in the value by the referenced property values (recursively)."""
	if depth > MAX_PROPERTY_EXPANSION_DEPTH:
		raise UserException("Cyclic or too deeply nested Ant property definition: " + value)

	def replaceReference(match):
		propertyName = match.group(1)
		if propertyName not in properties:
			raise UserException("Unresolved Ant property '${" + propertyName + "}' in build.xml value: " + value)
		return expandPropertyValue(properties[propertyName], properties, depth + 1)

	return PROPERTY_REFERENCE_PATTERN.sub(replaceReference, value)

def readMavenDependencies(buildXmlContent):
	"""Returns the Maven POM dependencies declared by "mavenDependency.*" properties in a build.xml.
	Each dependency is a dict with "groupId", "artifactId", "version" and, if declared, "optional": True.
	Dependencies embedded into the jar, build and test dependencies must not be declared as such properties."""
	properties = readProperties(buildXmlContent)

	dependencies = []
	seenArtifacts = set()
	for propertyName, rawValue in properties.items():
		if not propertyName.startswith(MAVEN_DEPENDENCY_PREFIX):
			continue

		value = expandPropertyValue(rawValue, properties)
		parts = [part.strip() for part in value.split(":")]
		if len(parts) not in (3, 4) or not all(parts[:3]) or (len(parts) == 4 and parts[3] != "optional"):
			raise UserException("Invalid value of build.xml property '" + propertyName + "': '" + value + "' (expected 'groupId:artifactId:version' or 'groupId:artifactId:version:optional')")

		groupId, artifactId, version = parts[0], parts[1], parts[2]
		if version.upper() in ("LATEST", "RELEASE", "CURRENT"):
			raise UserException("Floating version '" + version + "' of '" + groupId + ":" + artifactId + "' cannot be written to a Maven POM")

		artifactKey = (groupId, artifactId)
		if artifactKey in seenArtifacts:
			raise UserException("Duplicate Maven dependency in build.xml: " + groupId + ":" + artifactId)
		seenArtifacts.add(artifactKey)

		dependency = {"groupId": groupId, "artifactId": artifactId, "version": version}
		if len(parts) == 4:
			dependency["optional"] = True
		dependencies.append(dependency)

	return dependencies

def collectDownloadTasksByLibName(buildXmlContent):
	"""
	Returns a dict: lib name -> list of attribute dicts of all download tasks in build.xml,
	which reference the property "${<lib name>.version}" in any of their attributes.
	"""
	downloadTasksByLibName = {}
	for taskMatch in DOWNLOAD_TASK_PATTERN.finditer(buildXmlContent):
		taskText = taskMatch.group(0)
		attributes = dict(ATTRIBUTE_PATTERN.findall(taskText))
		attributes["_task"] = taskMatch.group(1)
		for libName in set(VERSION_REFERENCE_PATTERN.findall(taskText)):
			downloadTasksByLibName.setdefault(libName, []).append(attributes)
	return downloadTasksByLibName

def getMavenCoordinates(downloadTasks):
	"""
	Returns the sorted (groupId, artifactId) pairs of the external Maven Central artifacts among the download tasks of one lib.
	Coordinates are taken from groupId/artifactId attributes (AntBuildHelp tasks) or from a Maven Central download URL (<get>).
	"""
	coordinates = set()
	for attributes in downloadTasks:
		groupId = attributes.get("groupId")
		artifactId = attributes.get("artifactId")
		if groupId and artifactId:
			if "${" not in groupId and "${" not in artifactId:
				coordinates.add((groupId, artifactId))
			continue
		for attributeName in URL_ATTRIBUTE_NAMES:
			urlMatch = MAVEN_CENTRAL_URL_PATTERN.match(attributes.get(attributeName, ""))
			if urlMatch is not None:
				coordinates.add((urlMatch.group(1).replace("/", "."), urlMatch.group(2)))
	return sorted(coordinates)

def getLibVersion(buildXmlContent, libName):
	"""
	Returns the value of the property "<lib name>.version" in build.xml, or None if it is not defined.
	"""
	propertyMatch = re.search(r'<property\s+name="' + re.escape(libName) + r'\.version"\s+value="([^"]+)"\s*/>', buildXmlContent)
	return None if propertyMatch is None else propertyMatch.group(1)

def replaceLibVersion(buildXmlContent, libName, oldVersion, newVersion):
	"""
	Returns the build.xml content with the new value of the property "<lib name>.version". All other text stays unchanged.
	"""
	propertyPattern = re.compile(r'(<property\s+name="' + re.escape(libName) + r'\.version"\s+value=")' + re.escape(oldVersion) + r'("\s*/>)')
	newBuildXmlContent, replacementCount = propertyPattern.subn(lambda match: match.group(1) + newVersion + match.group(2), buildXmlContent)
	if replacementCount != 1:
		raise UserException("Unexpected number of property replacements for " + libName + " in build.xml: " + str(replacementCount))
	return newBuildXmlContent

def replaceClasspathJarVersion(classpathContent, jarBaseName, oldVersion, newVersion, libDirectory=None):
	"""
	Replaces the version of a jar file "<directory>/<jarBaseName>-<version>.jar" in the content of an Eclipse .classpath file,
	including its attached sources and javadoc jars. Without libDirectory the jar file is replaced in any directory.
	Returns a tuple of the new content and the number of replacements.
	"""
	directoryPattern = r'[\w.\-]+' if libDirectory is None else re.escape(libDirectory)
	classpathEntryPattern = re.compile(r'(?<=["/])(' + directoryPattern + r'/' + re.escape(jarBaseName) + r'-)' + re.escape(oldVersion) + r'((?:[-_](?:sources|javadoc))?\.jar)(?=["!])')
	return classpathEntryPattern.subn(lambda match: match.group(1) + newVersion + match.group(2), classpathContent)
