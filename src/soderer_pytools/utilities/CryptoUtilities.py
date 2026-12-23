import os
import subprocess
import logging
import re
import base64
import hashlib
import datetime
import cryptography
import secrets
import string
import cryptography.hazmat.primitives.serialization
import cryptography.hazmat.primitives.serialization.pkcs12
import cryptography.hazmat.primitives.hashes
import cryptography.hazmat.primitives.asymmetric.dsa
import cryptography.hazmat.primitives.asymmetric.ec
import cryptography.hazmat.primitives.asymmetric.ed25519
import cryptography.hazmat.primitives.asymmetric.ed448
import cryptography.hazmat.primitives.asymmetric.rsa
import cryptography.x509
import cryptography.x509.oid

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from soderer_pytools.utilities import Colors
from soderer_pytools.utilities import Utilities


def _runCommand(command):
	"""
	Runs a command given as argument list without shell and returns its exit code (-1 if the executable is not found).
	Works the same on Linux and Windows and needs no shell escaping.
	"""
	try:
		return subprocess.run(command).returncode
	except FileNotFoundError:
		print("Executable not found: " + command[0])
		return -1

def generatePassword(length:int, includeSpecialCharacters:bool=True):
	alphabet = string.ascii_letters + string.digits
	if includeSpecialCharacters:
		alphabet += "!\"#$%&'()*+,-./:;<=>?@[]\\^_`{}|~"
	password = ''.join(secrets.choice(alphabet) for i in range(length))
	return password

def generatePrivateKeyFile(privateKeyFilePath:str, privateKeyPasswordString:str, comment:str):
	if privateKeyPasswordString is not None:
		encryptionAlgorithm = cryptography.hazmat.primitives.serialization.BestAvailableEncryption(privateKeyPasswordString.encode("UTF-8"))
	else:
		encryptionAlgorithm = cryptography.hazmat.primitives.serialization.NoEncryption()

	keyPair = cryptography.hazmat.primitives.asymmetric.rsa.generate_private_key(public_exponent=65537, key_size=4096)
	with open(privateKeyFilePath, 'wb') as privateKeyFileHandle:
		privateKeyFileHandle.write(keyPair.private_bytes(
			encoding=cryptography.hazmat.primitives.serialization.Encoding.PEM,
			format=cryptography.hazmat.primitives.serialization.PrivateFormat.TraditionalOpenSSL,
			encryption_algorithm=encryptionAlgorithm,
		))
		privateKeyFileHandle.write(comment.encode("UTF-8"))
	return keyPair

def readPrivateKeyFile(privateKeyFilePath:str, privateKeyPasswordString:str):
	try:
		with open(privateKeyFilePath, "rb") as privateKeyFileHandle:
			if Utilities.isNotBlank(privateKeyPasswordString):
				privateKey = cryptography.hazmat.primitives.serialization.load_pem_private_key(privateKeyFileHandle.read(), password=privateKeyPasswordString.encode("UTF-8"))
			else:
				privateKey = cryptography.hazmat.primitives.serialization.load_pem_private_key(privateKeyFileHandle.read(), password=None)
			return privateKey
	except Exception as e:
		raise Exception("Cannot read private key: " + str(e))

def readCertificateFile(certificateFilePath:str):
	try:
		with open(certificateFilePath, "rb") as certificateFileHandle:
			certificate = cryptography.x509.load_pem_x509_certificate(certificateFileHandle.read())
			return certificate
	except Exception as e:
		raise Exception("Cannot read certificate: " + str(e))

def loadCertificateFromKeyStore(keyStoreFilePath, keyStorePassword=None):
	"""
	Returns the certificate of a PKCS#12 key store file, or None if it does not contain a certificate with its private key.
	Raises an exception if the file cannot be read, e.g. because of a missing or wrong password.
	"""
	password = None if keyStorePassword is None else keyStorePassword.encode("UTF-8")
	return cryptography.hazmat.primitives.serialization.pkcs12.load_key_and_certificates(Utilities.readBinaryFile(keyStoreFilePath), password)[1]

def getCertificateValidityText(notValidAfter):
	"""
	Returns a colored text for the end of validity (datetime with time zone), e.g. "Valid until 31.12.2027, 373 days".
	"""
	dateText = notValidAfter.strftime("%d.%m.%Y")
	remainingTime = notValidAfter - datetime.datetime.now(datetime.timezone.utc)
	if remainingTime.total_seconds() <= 0:
		return Colors.RED + "Expired since " + dateText + Colors.RESET

	if remainingTime.days < 14:
		color = Colors.RED
	elif remainingTime.days < 60:
		color = Colors.YELLOW
	else:
		color = Colors.GREEN
	return "Valid until " + dateText + ", " + color + str(remainingTime.days) + (" day" if remainingTime.days == 1 else " days") + Colors.RESET

def getKeyInfo(key):
	if key is None:
		return None
	elif isinstance(key, cryptography.hazmat.primitives.asymmetric.rsa.RSAPrivateKey):
		openSshKeyData = key.public_key().public_bytes(cryptography.hazmat.primitives.serialization.Encoding.OpenSSH, cryptography.hazmat.primitives.serialization.PublicFormat.OpenSSH).decode("UTF-8")
		matcher = re.match("ssh-rsa ([A-Za-z0-9+/=]+)", openSshKeyData)
		if matcher is None:
			raise Exception("Given key is not a RSA key")
		publicKeyBinaryData = base64.b64decode(matcher.group(1))

		keyInfo = {}
		keyInfo["Keystrength"] = str(key.public_key().key_size) + " Bytes"
		keyInfo["Publickey OpenSSH fingerprint MD5"] = str(Utilities.toHexString(hashlib.md5(publicKeyBinaryData).digest(), ":").upper())
		keyInfo["Publickey OpenSSH fingerprint SHA1"] = str(base64.b64encode(hashlib.sha1(publicKeyBinaryData).digest()).decode("UTF-8"))
		keyInfo["Publickey OpenSSH fingerprint SHA256"] = str(base64.b64encode(hashlib.sha256(publicKeyBinaryData).digest()).decode("UTF-8"))

		return keyInfo
	else:
		keyInfo = {}
		keyInfo["KeyType"] = str(type(key))
		return keyInfo

def _getNameText(name):
	"""
	Returns "<common name> (<email address>)" of a certificate subject or issuer. Both attributes are optional in a certificate.
	"""
	commonNames = name.get_attributes_for_oid(cryptography.x509.oid.NameOID.COMMON_NAME)
	emailAddresses = name.get_attributes_for_oid(cryptography.x509.oid.NameOID.EMAIL_ADDRESS)
	nameText = str(commonNames[0].value) if len(commonNames) > 0 else name.rfc4514_string()
	if len(emailAddresses) > 0 and Utilities.isNotBlank(str(emailAddresses[0].value)):
		nameText += " (" + str(emailAddresses[0].value) + ")"
	return nameText

def getCertificateInfo(certificate):
	try:
		publicKey = certificate.public_key()
		if isinstance(publicKey, cryptography.hazmat.primitives.asymmetric.rsa.RSAPublicKey):
			keyType = "RSA"
		elif isinstance(publicKey, cryptography.hazmat.primitives.asymmetric.dsa.DSAPublicKey):
			keyType = "DSA"
		elif isinstance(publicKey, cryptography.hazmat.primitives.asymmetric.ec.EllipticCurvePublicKey):
			keyType = "EC"
		elif isinstance(publicKey, cryptography.hazmat.primitives.asymmetric.ed448.Ed448PublicKey):
			keyType = "Ed448"
		elif isinstance(publicKey, cryptography.hazmat.primitives.asymmetric.ed25519.Ed25519PublicKey):
			keyType = "Ed25519"
		else:
			keyType = type(publicKey)
	except Exception as e:
		if Utilities.isDebugMode():
			logging.exception("Cannot determine certificate key type")
		keyType = "Unknown"

	try:
		keyStrength = str(certificate.public_key().key_size) + " Bytes"
	except Exception as e:
		if Utilities.isDebugMode():
			logging.exception("Cannot determine certificate key strength")
		keyStrength = "Unknown"

	try:
		signatureHashAlgorithm = certificate.signature_hash_algorithm
		if isinstance(signatureHashAlgorithm, cryptography.hazmat.primitives.hashes.SHA512):
			signatureHashAlgorithmString = "SHA-512"
		elif isinstance(signatureHashAlgorithm, cryptography.hazmat.primitives.hashes.SHA384):
			signatureHashAlgorithmString = "SHA-384"
		elif isinstance(signatureHashAlgorithm, cryptography.hazmat.primitives.hashes.SHA256):
			signatureHashAlgorithmString = "SHA-256"
		elif isinstance(signatureHashAlgorithm, cryptography.hazmat.primitives.hashes.SHA1):
			signatureHashAlgorithmString = "SHA-1"
		elif isinstance(signatureHashAlgorithm, cryptography.hazmat.primitives.hashes.MD5):
			signatureHashAlgorithmString = "MD5"
		else:
			signatureHashAlgorithmString = str(type(signatureHashAlgorithm))
	except Exception as e:
		if Utilities.isDebugMode():
			logging.exception("Cannot determine certificate hash algorithm")
		signatureHashAlgorithmString = "Unknown"

	certificateInfo = {}

	certificateInfo["Subject"] = _getNameText(certificate.subject)
	certificateInfo["Issuer"] = _getNameText(certificate.issuer)

	certificateInfo["Serial"] = str(certificate.serial_number)
	certificateInfo["Version"] = str(str(certificate.version).replace("Version.", ""))
	certificateInfo["Keytype"] = str(keyType)
	certificateInfo["Keystrength"] = str(keyStrength)
	certificateInfo["Signature hash algorithm"] = str(signatureHashAlgorithmString)
	certificateInfo["Not valid before"] = str(certificate.not_valid_before)
	certificateInfo["Not valid after"] = str(certificate.not_valid_after)
	certificateInfo["Fingerprint MD5"] = str(Utilities.toHexString(certificate.fingerprint(cryptography.hazmat.primitives.hashes.MD5()), ":").upper())
	certificateInfo["Fingerprint SHA1"] = str(base64.b64encode(certificate.fingerprint(cryptography.hazmat.primitives.hashes.SHA1())).decode("UTF-8"))
	certificateInfo["Fingerprint SHA256"] = str(base64.b64encode(certificate.fingerprint(cryptography.hazmat.primitives.hashes.SHA256())).decode("UTF-8"))

	try:
		basicConstraintsExtension = certificate.extensions.get_extension_for_oid(cryptography.x509.oid.ExtensionOID.BASIC_CONSTRAINTS)
	except cryptography.x509.ExtensionNotFound as e:
		basicConstraintsExtension = None
	if basicConstraintsExtension is not None:
		basicConstraints = basicConstraintsExtension.value
		certificateInfo["Certificate Authority"] = str(basicConstraints.ca)
		if basicConstraints.ca:
			certificateInfo["Maximum CA path length"] = "Unlimited" if basicConstraints.path_length is None else str(basicConstraints.path_length)

	try:
		keyUsageExtension = certificate.extensions.get_extension_for_oid(cryptography.x509.oid.ExtensionOID.KEY_USAGE)
	except cryptography.x509.ExtensionNotFound as e:
		keyUsageExtension = None
	if keyUsageExtension is not None:
		keyUsages = []
		if keyUsageExtension.value.digital_signature:
			keyUsages.append("DigitalSignature")
		if keyUsageExtension.value.content_commitment:
			keyUsages.append("ContentCommitment")
		if keyUsageExtension.value.key_encipherment:
			keyUsages.append("KeyEncipherment")
		if keyUsageExtension.value.data_encipherment:
			keyUsages.append("DataEncipherment")
		if keyUsageExtension.value.key_cert_sign:
			keyUsages.append("KeyCertSign")
		if keyUsageExtension.value.crl_sign:
			keyUsages.append("CrlSign")

		if keyUsageExtension.value.key_agreement:
			keyUsages.append("KeyAgreement")
			if keyUsageExtension.value.encipher_only:
				keyUsages.append("EncipherOnly")
			if keyUsageExtension.value.decipher_only:
				keyUsages.append("DecipherOnly")

		if len(keyUsages) > 0:
			certificateInfo["KeyUsage (" + str(keyUsageExtension.oid.dotted_string) + (", critical" if keyUsageExtension.critical else "") + ")"] = ", ".join(keyUsages)

	try:
		extendedKeyUsageExtension = certificate.extensions.get_extension_for_oid(cryptography.x509.oid.ExtensionOID.EXTENDED_KEY_USAGE)
	except cryptography.x509.ExtensionNotFound as e:
		extendedKeyUsageExtension = None
	if extendedKeyUsageExtension is not None:
		extendedKeyUsages = []
		for extension in extendedKeyUsageExtension.value:
			extendedKeyUsages.append(extension._name + " (" + extension.dotted_string + ")")
		certificateInfo["ExtendedKeyUsage (" + str(extendedKeyUsageExtension.oid.dotted_string) + (", critical" if extendedKeyUsageExtension.critical else "") + ")"] = ", ".join(extendedKeyUsages)

	try:
		subjectKeyIdentifierExtension = certificate.extensions.get_extension_for_oid(cryptography.x509.oid.ExtensionOID.SUBJECT_KEY_IDENTIFIER)
	except cryptography.x509.ExtensionNotFound as e:
		subjectKeyIdentifierExtension = None
	if subjectKeyIdentifierExtension is not None:
		extensionParts = []
		if hasattr(subjectKeyIdentifierExtension.value, 'key_identifier') and subjectKeyIdentifierExtension.value.key_identifier is not None:
			extensionParts.append("KeyIdentifier: " + Utilities.toHexString(subjectKeyIdentifierExtension.value.key_identifier))
		if subjectKeyIdentifierExtension.value.digest is not None:
			extensionParts.append("Digest: " + Utilities.toHexString(subjectKeyIdentifierExtension.value.digest))
		certificateInfo["SubjectKeyIdentifier (" + str(subjectKeyIdentifierExtension.oid.dotted_string) + (", critical" if subjectKeyIdentifierExtension.critical else "") + ")"] = ", ".join(extensionParts)

	try:
		authorityKeyIdentifierExtension = certificate.extensions.get_extension_for_oid(cryptography.x509.oid.ExtensionOID.AUTHORITY_KEY_IDENTIFIER)
	except cryptography.x509.ExtensionNotFound as e:
		authorityKeyIdentifierExtension = None
	if authorityKeyIdentifierExtension is not None:
		extensionParts = []
		if authorityKeyIdentifierExtension.value.key_identifier is not None:
			extensionParts.append("KeyIdentifier: " + Utilities.toHexString(authorityKeyIdentifierExtension.value.key_identifier))
		if authorityKeyIdentifierExtension.value.authority_cert_issuer is not None:
			extensionParts.append("AuthorityCertIssuer: " + str(authorityKeyIdentifierExtension.value.authority_cert_issuer))
		if authorityKeyIdentifierExtension.value.authority_cert_serial_number is not None:
			extensionParts.append("AuthorityCertSerialNumber: " + str(authorityKeyIdentifierExtension.value.authority_cert_serial_number))
		certificateInfo["AuthorityKeyIdentifier (" + str(authorityKeyIdentifierExtension.oid.dotted_string) + (", critical" if authorityKeyIdentifierExtension.critical else "") + ")"] = ", ".join(extensionParts)

	for extension in certificate.extensions:
		if extension.oid != cryptography.x509.BasicConstraints.oid \
			and extension.oid != cryptography.x509.KeyUsage.oid \
			and extension.oid != cryptography.x509.ExtendedKeyUsage.oid \
			and extension.oid != cryptography.x509.oid.ExtensionOID.SUBJECT_KEY_IDENTIFIER \
			and extension.oid != cryptography.x509.oid.ExtensionOID.AUTHORITY_KEY_IDENTIFIER:
			certificateInfo["Extension " + str(extension.oid._name) + " (" + str(extension.oid.dotted_string) + (", critical" if extension.critical else "") + ")"] = str(extension.value)

	return certificateInfo

def generateSelfsignedCertificate(privateKeyFilePath:str, privateKeyPasswordString:str, certificateFilePath:str, commonName:str, validityDays:int=10*365, emailAddress:str=None, countryCode:str=None, state:str=None, organization:str=None,
	certificateAuthority=False, maxCaPathLength=None, digitalSignature=False, contentCommitment=False, keyEncipherment=False, dataEncipherment=False, keyCertSign=False, crlSign=False, keyAgreement=False, encipherOnly=False, decipherOnly=False, serverAuth=False):
	if os.path.exists(certificateFilePath):
		raise Exception("CertificateFilePath already exists: " + str(certificateFilePath))

	if not os.path.exists(privateKeyFilePath):
		keyPair = generatePrivateKeyFile(privateKeyFilePath, privateKeyPasswordString, "Certificate key '" + commonName + "'")
	else:
		keyPair = readPrivateKeyFile(privateKeyFilePath, privateKeyPasswordString)

	issuerNameAttributes = []
	issuerNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.COMMON_NAME, commonName))
	if emailAddress is not None:
		issuerNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.EMAIL_ADDRESS, emailAddress))
	if countryCode is not None:
		issuerNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.COUNTRY_NAME, countryCode))
	if state is not None:
		issuerNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.STATE_OR_PROVINCE_NAME, state))
	if organization is not None:
		issuerNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.ORGANIZATION_NAME, organization))
	issuer = cryptography.x509.Name(issuerNameAttributes)

	subjectNameAttributes = []
	subjectNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.COMMON_NAME, commonName))
	if emailAddress is not None:
		subjectNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.EMAIL_ADDRESS, emailAddress))
	if countryCode is not None:
		subjectNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.COUNTRY_NAME, countryCode))
	if state is not None:
		subjectNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.STATE_OR_PROVINCE_NAME, state))
	if organization is not None:
		subjectNameAttributes.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.ORGANIZATION_NAME, organization))
	subject = cryptography.x509.Name(subjectNameAttributes)

	keyUsage = cryptography.x509.KeyUsage(
		digital_signature=digitalSignature,
		key_encipherment=keyEncipherment,
		key_cert_sign=keyCertSign,
		key_agreement=keyAgreement,
		content_commitment=contentCommitment,
		data_encipherment=dataEncipherment,
		crl_sign=crlSign,
		encipher_only=encipherOnly,
		decipher_only=decipherOnly)

	#subject_key = x509.SubjectKeyIdentifier(digest=keyPair.public_key())
	#authority_key = x509.AuthorityKeyIdentifier(key_identifier=keyPair.public_key(), authority_cert_issuer=None, authority_cert_serial_number=None)

	now = datetime.datetime.now()
	certificateBuilder = cryptography.x509.CertificateBuilder() \
		.subject_name(subject) \
		.issuer_name(issuer) \
		.public_key(keyPair.public_key()) \
		.serial_number(cryptography.x509.random_serial_number()) \
		.not_valid_before(now) \
		.not_valid_after(now + datetime.timedelta(days=validityDays)) \
		.add_extension(keyUsage, critical=True)

	if serverAuth:
		extendedKeyUsage = cryptography.x509.ExtendedKeyUsage([cryptography.x509.oid.ExtendedKeyUsageOID.SERVER_AUTH])
		certificateBuilder = certificateBuilder.add_extension(extendedKeyUsage, False)

		#.add_extension(subject_key, False) \
		#.add_extension(authority_key, False)

	if certificateAuthority:
		basicConstraintsExtension = cryptography.x509.BasicConstraints(ca=True, path_length=maxCaPathLength)
		certificateBuilder = certificateBuilder.add_extension(basicConstraintsExtension, False)

	certificate = certificateBuilder.sign(keyPair, cryptography.hazmat.primitives.hashes.SHA256())

	with open(certificateFilePath, 'wb') as certificateFileHandle:
		certificateFileHandle.write(certificate.public_bytes(encoding=cryptography.hazmat.primitives.serialization.Encoding.PEM))

	return True

def createCertificateSigningRequestFile(privateKeyFilePath:str, privateKeyPasswordString:str, certificateSigningRequestFilePath:str, commonName:str, email:str, countryCode:str=None, state:str=None, organization:str=None, alternativeNameStrings:list[str]=None):
	if not os.path.isfile(privateKeyFilePath):
		raise Exception("PrivateKeyFilePath doe not exist: " + str(privateKeyFilePath))
	elif os.path.exists(certificateSigningRequestFilePath):
		raise Exception("CertificateSigningRequestFilePath already exists: " + str(certificateSigningRequestFilePath))

	privateKey = readPrivateKeyFile(privateKeyFilePath, privateKeyPasswordString)

	certificateSigningRequestBuilder = cryptography.x509.CertificateSigningRequestBuilder()

	subjectNameParts = []
	if Utilities.isBlank(commonName):
		raise Exception("Mandatory common name is missing")
	else:
		subjectNameParts.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.COMMON_NAME, commonName))
	
	if not Utilities.isBlank(email):
		subjectNameParts.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.EMAIL_ADDRESS, email))
	if not Utilities.isBlank(countryCode):
		subjectNameParts.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.COUNTRY_NAME, countryCode))
	if not Utilities.isBlank(state):
		subjectNameParts.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.STATE_OR_PROVINCE_NAME, state))
	if not Utilities.isBlank(organization):
		subjectNameParts.append(cryptography.x509.NameAttribute(cryptography.x509.oid.NameOID.ORGANIZATION_NAME, organization))

	certificateSigningRequestBuilder = certificateSigningRequestBuilder.subject_name(cryptography.x509.Name(subjectNameParts))

	if alternativeNameStrings is not None:
		alternativeNames = []
		for alternativeName in alternativeNameStrings:
			alternativeNames.append(cryptography.x509.DNSName(alternativeName))
		certificateSigningRequestBuilder = certificateSigningRequestBuilder.add_extension(cryptography.x509.SubjectAlternativeName(alternativeNames), critical=False)

	certificateSigningRequest = certificateSigningRequestBuilder.sign(privateKey, cryptography.hazmat.primitives.hashes.SHA256())

	with open(certificateSigningRequestFilePath, "wb") as certificateSigningRequestFileHandle:
		certificateSigningRequestFileHandle.write(certificateSigningRequest.public_bytes(cryptography.hazmat.primitives.serialization.Encoding.PEM))

	return True

def getCertificateCommonName(certificate):														
	commonNameItems = certificate.subject.get_attributes_for_oid(cryptography.x509.oid.NameOID.COMMON_NAME)
	if commonNameItems is None:
		return None
	elif len(commonNameItems) == 0:
		return None
	elif len(commonNameItems) > 1:
		print("xxx: " + str(commonNameItems))
		raise Exception("Found multiple common name attributes in certificate")
	else:
		return commonNameItems[0].value

def getCertificateEmail(certificate):
	emailItems = certificate.subject.get_attributes_for_oid(cryptography.x509.oid.NameOID.EMAIL_ADDRESS)
	if emailItems is None:
		return None
	elif len(emailItems) == 0:
		return None
	elif len(emailItems) > 1:
		print("xxx: " + str(emailItems))
		raise Exception("Found multiple email attributes in certificate")
	else:
		return emailItems[0].value

def getCertificateCountryCode(certificate):
	countryCodeItems = certificate.subject.get_attributes_for_oid(cryptography.x509.oid.NameOID.COUNTRY_NAME)
	if countryCodeItems is None:
		return None
	elif len(countryCodeItems) == 0:
		return None
	elif len(countryCodeItems) > 1:
		print("xxx: " + str(countryCodeItems))
		raise Exception("Found multiple country code attributes in certificate")
	else:
		return countryCodeItems[0].value

def getCertificateState(certificate):
	stateItems = certificate.subject.get_attributes_for_oid(cryptography.x509.oid.NameOID.STATE_OR_PROVINCE_NAME)
	if stateItems is None:
		return None
	elif len(stateItems) == 0:
		return None
	elif len(stateItems) > 1:
		print("xxx: " + str(stateItems))
		raise Exception("Found multiple state attributes in certificate")
	else:
		return stateItems[0].value

def getCertificateOrganization(certificate):
	organizationItems = certificate.subject.get_attributes_for_oid(cryptography.x509.oid.NameOID.ORGANIZATION_NAME)
	if organizationItems is None:
		return None
	elif len(organizationItems) == 0:
		return None
	elif len(organizationItems) > 1:
		print("xxx: " + str(organizationItems))
		raise Exception("Found multiple organization attributes in certificate")
	else:
		return organizationItems[0].value

# TODO:
# verify keys priv and cert
# verify keys priv and pub

# Use ASCII password characters only
def signCertificateSigningRequestFile(certificateSigningRequestFilePath:str, caCertificateFilePath:str, caPrivateKeyFilePath:str, caPrivateKeyPasswordString:str, signedCertificateFilePath:str, validityDays:int=365):
	if Utilities.isBlank(certificateSigningRequestFilePath):
		raise Exception("certificateSigningRequestFilePath is missing or empty")
	elif Utilities.isBlank(caCertificateFilePath):
		raise Exception("caCertificateFilePath is missing or empty")
	elif Utilities.isBlank(caPrivateKeyFilePath):
		raise Exception("caPrivateKeyFilePath is missing or empty")
	elif Utilities.isBlank(caPrivateKeyPasswordString):
		raise Exception("caPrivateKeyPasswordString is missing or empty")
	elif Utilities.isBlank(signedCertificateFilePath):
		raise Exception("signedCertificateFilePath is missing or empty")

	# Argument list without shell, so it works the same on Linux and Windows and needs no shell escaping
	command = ["openssl", "x509", "-req",
		"-in", certificateSigningRequestFilePath,
		"-CA", caCertificateFilePath,
		"-CAkey", caPrivateKeyFilePath,
		"-passin", "pass:" + caPrivateKeyPasswordString,
		"-out", signedCertificateFilePath,
		"-CAcreateserial",
		"-days", str(validityDays)]
	returnValue = _runCommand(command)
	if returnValue == 0:
		print("CertificateSigningRequest successfully signed")
		return True
	else:
		raise Exception("Signing CertificateSigningRequest failed")

def createKeyStoreFiles(pkcs12KeyStoreFilePath:str, javaKeyStoreFilePath:str, keyStorePassword:str, keyFilePath:str, keyName:str, keyPassword:str, caCertificateFilePath:str, caName:str, certificateFilePath:str):
	if Utilities.isBlank(pkcs12KeyStoreFilePath):
		raise Exception("pkcs12KeyStoreFilePath is missing or empty")
	elif Utilities.isBlank(keyStorePassword):
		raise Exception("keyStorePassword is missing or empty")
	elif Utilities.isBlank(keyFilePath):
		raise Exception("keyFilePath is missing or empty")
	elif Utilities.isBlank(keyName):
		raise Exception("keyName is missing or empty")
	elif Utilities.isBlank(keyPassword):
		raise Exception("keyPassword is missing or empty")
	elif Utilities.isBlank(caCertificateFilePath):
		raise Exception("caCertificateFilePath is missing or empty")
	elif Utilities.isBlank(caCertificateFilePath):
		raise Exception("caCertificateFilePath is missing or empty")
	elif Utilities.isBlank(certificateFilePath):
		raise Exception("certificateFilePath is missing or empty")
	
	if not Utilities.isAsciiString(keyStorePassword):
		raise Exception("keyStorePassword must contain ASCII characters only")
	elif not Utilities.isAsciiString(keyPassword):
		raise Exception("keyPassword must contain ASCII characters only")

	command = ["openssl", "pkcs12", "-export",
		"-out", pkcs12KeyStoreFilePath,
		"-in", certificateFilePath,
		"-inkey", keyFilePath,
		"-name", keyName,
		"-passout", "pass:" + keyStorePassword,
		"-passin", "pass:" + keyPassword]
	returnValue = _runCommand(command)
	if returnValue == 0:
		print("PKCS12 keystore successfully created")
	else:
		raise Exception("PKCS12 keystore creation failed")
	
	command = ["keytool", "-importcert", "-noprompt",
		"-storetype", "PKCS12",
		"-keystore", pkcs12KeyStoreFilePath,
		"-storepass", keyStorePassword,
		"-file", caCertificateFilePath,
		"-alias", caName]
	returnValue = _runCommand(command)
	if returnValue == 0:
		print("CA certificate successfully imported in PKCS12 keystore")
	else:
		raise Exception("CA certificate import in PKCS12 keystore failed")

	if javaKeyStoreFilePath is not None:
		command = ["keytool", "-importkeystore",
			"-destkeystore", javaKeyStoreFilePath,
			"-deststoretype", "JKS",
			"-deststorepass", keyStorePassword,
			"-destkeypass", keyPassword,
			"-srckeystore", pkcs12KeyStoreFilePath,
			"-srcstoretype", "PKCS12",
			"-srcstorepass", keyStorePassword,
			"-alias", keyName]
		returnValue = _runCommand(command)
		if returnValue == 0:
			print("JKS key store successfully created")
		else:
			raise Exception("JKS key store creation failed")

		returnValue = _runCommand(["keytool", "-import", "-noprompt",
			"-keystore", javaKeyStoreFilePath,
			"-storepass", keyStorePassword,
			"-file", caCertificateFilePath,
			"-alias", caName])
		if returnValue == 0:
			print("CA certificate successfully imported in JKS keystore")
		else:
			raise Exception("CA certificate import in JKS keystore failed")

	return True

def encrypt(password, data):
	encryptionKey = hashlib.sha256(password.encode("UTF-8")).digest()[0:32]
	iv = os.urandom(16)
	dataBytes = data.encode("UTF-8")
	dataBytes = iv + dataBytes
	cipher = Cipher(algorithms.AES(encryptionKey), modes.CBC(iv))
	encryptor = cipher.encryptor()
	encryptedBytes = encryptor.update(addRandomPadding(dataBytes, 16)) + encryptor.finalize()
	return encryptedBytes

def decrypt(password, encryptedData):
	encryptionKey = hashlib.sha256(password.encode("UTF-8")).digest()[0:32]
	iv = encryptedData[0:16]
	encryptedData = encryptedData[16:]
	cipher = Cipher(algorithms.AES(encryptionKey), modes.CBC(iv))
	decryptor = cipher.decryptor()
	decryptedData = decryptor.update(encryptedData) + decryptor.finalize()
	decryptedString = removeRandomPadding(decryptedData).decode("UTF-8")
	return decryptedString

def addRandomPadding(dataBytes, paddingSize):
	paddingLength = (paddingSize - (len(dataBytes) % paddingSize))
	return dataBytes + os.urandom(paddingLength - 1) + bytes([paddingLength])

def removeRandomPadding(paddedBytes):
	paddingLength = paddedBytes[len(paddedBytes) - 1]
	return paddedBytes[0:len(paddedBytes) - paddingLength]
