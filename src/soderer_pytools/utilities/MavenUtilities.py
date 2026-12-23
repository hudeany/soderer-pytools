import datetime
import os
import re
import time
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

from soderer_pytools.utilities.UserException import UserException

# Qualifiers of versions, which are no final releases
PRERELEASE_PATTERN = re.compile(r'(?:alpha|beta|rc|cr|milestone|snapshot|preview|incubating|[.\-]ea(?:[.\-]|$)|[.\-]m\d+)', re.IGNORECASE)

def getVersionSortKey(version):
	"""Sort key for version texts: numeric parts compare numerically, textual parts sort before numbers."""
	return [(1, int(part)) if part.isdigit() else (0, part) for part in re.split(r"[.\-_]", version)]

def isNumericVersion(version):
	"""Returns True for versions like '26.1.3' or '26_1_3', which only consist of numbers."""
	return all(part.isdigit() for part in re.split(r"[.\-_]", version))

def isPrereleaseVersion(version):
	return PRERELEASE_PATTERN.search(version) is not None

def getMajorVersion(version):
	return re.split(r"[.\-_]", version)[0]

def createMavenProjectMetadata(groupId, artifactId, newVersion, oldVersions=None):
	content = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
	content += "<metadata>\n"
	content += "\t<groupId>" + groupId + "</groupId>\n"
	content += "\t<artifactId>" + artifactId + "</artifactId>\n"

	content += "\t<versioning>\n"
	content += "\t\t<latest>" + newVersion + "</latest>\n"
	content += "\t\t<release>" + newVersion + "</release>\n"

	content += "\t\t<versions>\n"
	if oldVersions is not None:
		for oldVersion in sorted(oldVersions, key=getVersionSortKey):
			if newVersion != oldVersion:
				content += "\t\t\t<version>" + oldVersion + "</version>\n"
	content += "\t\t\t<version>" + newVersion + "</version>\n"
	content += "\t\t</versions>\n"

	nowString = datetime.datetime.today().strftime("%Y%m%d%H%M%S")
	content += "\t\t<lastUpdated>" + nowString + "</lastUpdated>\n"

	content += "\t</versioning>\n"

	content += "</metadata>\n"
	return content

def createMavenProjectPom(groupId, artifactId, version, projectName, projectDescription, developerName, developerEmail, projectGitRepositoryUrl, licenseName = None, licenseUrl = None, dependencies=None):
	# Web URL of the repository without trailing ".git", used for <url> and <scm><url>
	projectWebUrl = None
	if projectGitRepositoryUrl is not None:
		projectWebUrl = projectGitRepositoryUrl[:-len(".git")] if projectGitRepositoryUrl.endswith(".git") else projectGitRepositoryUrl

	content = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
	content += "<project xmlns=\"http://maven.apache.org/POM/4.0.0\" xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\" xsi:schemaLocation=\"http://maven.apache.org/POM/4.0.0 http://maven.apache.org/maven-v4_0_0.xsd\">\n"
	content += "\t<modelVersion>4.0.0</modelVersion>\n"
	content += "\t<groupId>" + escape(groupId) + "</groupId>\n"
	content += "\t<artifactId>" + escape(artifactId) + "</artifactId>\n"
	content += "\t<version>" + escape(version) + "</version>\n"
	content += "\t<packaging>jar</packaging>\n"
	content += "\t<name>" + escape(projectName) + "</name>\n"
	content += "\t<description>" + escape(projectDescription) + "</description>\n"
	if projectWebUrl is not None:
		content += "\t<url>" + escape(projectWebUrl) + "</url>\n"

	if licenseName is not None and licenseUrl is not None:
		content += "\t<licenses>\n"
		content += "\t\t<license>\n"
		content += "\t\t\t<name>" + escape(licenseName) + "</name>\n"
		content += "\t\t\t<url>" + escape(licenseUrl) + "</url>\n"
		content += "\t\t</license>\n"
		content += "\t</licenses>\n"

	content += "\t<developers>\n"
	content += "\t\t<developer>\n"
	content += "\t\t\t<name>" + escape(developerName) + "</name>\n"
	content += "\t\t\t<email>" + escape(developerEmail) + "</email>\n"
	content += "\t\t</developer>\n"
	content += "\t</developers>\n"

	if projectGitRepositoryUrl is not None:
		content += "\t<scm>\n"
		content += "\t\t<connection>scm:git:" + escape(projectGitRepositoryUrl) + "</connection>\n"
		content += "\t\t<developerConnection>scm:git:" + escape(projectGitRepositoryUrl) + "</developerConnection>\n"
		content += "\t\t<url>" + escape(projectWebUrl) + "</url>\n"
		content += "\t</scm>\n"

	if dependencies:
		content += "\t<dependencies>\n"
		for dependency in dependencies:
			content += "\t\t<dependency>\n"
			content += "\t\t\t<groupId>" + dependency["groupId"] + "</groupId>\n"
			content += "\t\t\t<artifactId>" + dependency["artifactId"] + "</artifactId>\n"
			content += "\t\t\t<version>" + dependency["version"] + "</version>\n"
			if "scope" in dependency:
				content += "\t\t\t<scope>" + dependency["scope"] + "</scope>\n"
			if "optional" in dependency:
				content += "\t\t\t<optional>" + str(dependency["optional"]).lower() + "</optional>\n"
			content += "\t\t</dependency>\n"
		content += "\t</dependencies>\n"

	content += "</project>\n"

	return content

def replaceMetadataVersions(metadataXml, keptVersions):
	"""Replaces the <versions> list and <lastUpdated> in the given maven-metadata.xml content, keeping all other entries."""
	root = ET.fromstring(metadataXml)
	namespace = ""
	if root.tag.startswith("{"):
		namespace = root.tag[1:root.tag.index("}")]
		ET.register_namespace("", namespace)
	prefix = "{" + namespace + "}" if namespace else ""

	versioning = root.find(prefix + "versioning")
	if versioning is None:
		raise ValueError("Missing <versioning> element")

	versions = versioning.find(prefix + "versions")
	if versions is None:
		versions = ET.SubElement(versioning, prefix + "versions")
	for versionElement in list(versions):
		versions.remove(versionElement)
	for keptVersion in keptVersions:
		ET.SubElement(versions, prefix + "version").text = keptVersion

	# latest/release must point to an existing version; normally they already are the newest kept version
	for elementName in ["latest", "release"]:
		element = versioning.find(prefix + elementName)
		if element is not None and element.text not in keptVersions:
			element.text = keptVersions[-1]

	lastUpdated = versioning.find(prefix + "lastUpdated")
	if lastUpdated is None:
		lastUpdated = ET.SubElement(versioning, prefix + "lastUpdated")
	lastUpdated.text = time.strftime("%Y%m%d%H%M%S", time.gmtime())

	ET.indent(root, space="\t")
	return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"

def findClassifierJarFile(jarFile, classifier):
	"""Returns the jar with the given Maven classifier ('_<classifier>.jar' or '-<classifier>.jar') next to the given jar file or None if not existing."""
	for separator in ["_", "-"]:
		classifierJarFilePath = jarFile[:-len(".jar")] + separator + classifier + ".jar"
		if os.path.isfile(classifierJarFilePath):
			return classifierJarFilePath
	return None

def findSourceJarFile(jarFile):
	"""Returns the sources jar ('_sources.jar' or '-sources.jar') next to the given jar file or None if not existing."""
	return findClassifierJarFile(jarFile, "sources")

def findJavadocJarFile(jarFile):
	"""Returns the javadoc jar ('_javadoc.jar' or '-javadoc.jar') next to the given jar file or None if not existing."""
	return findClassifierJarFile(jarFile, "javadoc")

def getMavenClassifierFileName(jarFileName, classifier):
	"""Returns the Maven-layout file name '<artifact>-<version>-<classifier>.jar' for the given main jar file name."""
	return jarFileName[:-len(".jar")] + "-" + classifier + ".jar"

def getArtifactIdFromJarFile(jarFile, version):
	"""Returns the Maven artifactId from a jar file name '<artifactId>-<version>.jar'."""
	jarFileName = os.path.basename(jarFile)
	suffix = "-" + version + ".jar"
	if not jarFileName.endswith(suffix) or len(jarFileName) == len(suffix):
		raise UserException("Jar file name does not match '<artifactId>-<version>.jar': " + jarFileName)
	return jarFileName[:-len(suffix)]
