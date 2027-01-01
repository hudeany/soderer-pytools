import base64
import datetime
import hashlib
import os
import textwrap

import cryptography.hazmat.primitives.asymmetric.padding
import cryptography.hazmat.primitives.asymmetric.rsa
import cryptography.hazmat.primitives.hashes
import cryptography.hazmat.primitives.serialization
import cryptography.hazmat.primitives.serialization.pkcs12

from soderer_pytools.utilities import CryptoUtilities
from soderer_pytools.utilities import Utilities

SIGNATURE_FILE_EXTENSION = ".signature"

def loadSigner(keyStoreFilePath, keyStorePassword, caCertificateFilePath):
	"""
	Returns private key and code signing certificate of a PKCS#12 key store file.
	Raises an exception if the certificate was not issued by the CA or one of both certificates is not valid now, because such signatures would be rejected.
	"""
	if Utilities.isBlank(keyStoreFilePath) or not os.path.isfile(keyStoreFilePath):
		raise Exception("Code signing key store file does not exist: " + str(keyStoreFilePath))
	elif Utilities.isBlank(caCertificateFilePath) or not os.path.isfile(caCertificateFilePath):
		raise Exception("CA certificate file does not exist: " + str(caCertificateFilePath))

	password = None if keyStorePassword is None else keyStorePassword.encode("UTF-8")
	try:
		privateKey, certificate, _ = cryptography.hazmat.primitives.serialization.pkcs12.load_key_and_certificates(Utilities.readBinaryFile(keyStoreFilePath), password)
	except ValueError as e:
		raise Exception("Cannot read code signing key store " + keyStoreFilePath + ": " + str(e)) from e
	if privateKey is None or certificate is None:
		raise Exception("Code signing key store contains no private key with certificate: " + keyStoreFilePath)
	elif not isinstance(privateKey, cryptography.hazmat.primitives.asymmetric.rsa.RSAPrivateKey):
		raise Exception("Code signing key is no RSA key: " + keyStoreFilePath)

	caCertificate = CryptoUtilities.readCertificateFile(caCertificateFilePath)
	try:
		certificate.verify_directly_issued_by(caCertificate)
	except Exception as e:
		raise Exception("Code signing certificate '" + certificate.subject.rfc4514_string() + "' was not issued by the CA of " + caCertificateFilePath) from e

	now = datetime.datetime.now(datetime.timezone.utc)
	for certificateToCheck in (certificate, caCertificate):
		if now < certificateToCheck.not_valid_before_utc or now > certificateToCheck.not_valid_after_utc:
			raise Exception("Certificate '" + certificateToCheck.subject.rfc4514_string() + "' is only valid from " + str(certificateToCheck.not_valid_before_utc) + " to " + str(certificateToCheck.not_valid_after_utc))
	return privateKey, certificate

def createSignatureFile(filePath, privateKey, certificate):
	"""
	Creates the file "<filePath>.signature" and returns its path. It contains two PEM blocks:
	  CERTIFICATE: The code signing certificate
	  SIGNATURE: RSA signature (PKCS#1 v1.5, SHA-256) of the output of "sha256sum <file name>", which is "<checksum>  <file name>\\n"
	The signature includes the file name, so an old version cannot be offered as a new one by renaming its file.
	"""
	checksum = hashlib.sha256(Utilities.readBinaryFile(filePath)).hexdigest()
	signedText = checksum + "  " + os.path.basename(filePath) + "\n"
	signature = privateKey.sign(signedText.encode("UTF-8"), cryptography.hazmat.primitives.asymmetric.padding.PKCS1v15(), cryptography.hazmat.primitives.hashes.SHA256())

	content = certificate.public_bytes(cryptography.hazmat.primitives.serialization.Encoding.PEM).decode("UTF-8")
	content += "-----BEGIN SIGNATURE-----\n" + "\n".join(textwrap.wrap(base64.b64encode(signature).decode("UTF-8"), 64)) + "\n-----END SIGNATURE-----\n"
	signatureFilePath = filePath + SIGNATURE_FILE_EXTENSION
	Utilities.createTextFile(signatureFilePath, content)
	return signatureFilePath
