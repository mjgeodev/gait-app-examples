import base64
import functools
import inspect
import logging
import os
import threading
import json
from abc import ABC, abstractmethod
from functools import lru_cache
from pathlib import Path
from typing import Callable, Optional

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey
from .utils import get_filesystem


class AsymmetricCryptographySignatureABC(ABC):
    """Abstract base class for asymmetric cryptography signature services.

    This class defines the interface for asymmetric cryptography operations
    including key loading, text encryption, digital signatures, and signature verification.
    """

    @abstractmethod
    def to_private_key(
            self,
            path_to_private_key: str,
    ) -> rsa.RSAPrivateKey:
        """Load a private key from a file path.

        :param path_to_private_key: Path to the private key file
        :type path_to_private_key: str
        :return: RSA private key object
        :rtype: rsa.RSAPrivateKey
        """
        pass

    @abstractmethod
    def to_public_key(
            self,
    ) -> rsa.RSAPublicKey:
        """Get the public key.

        :return: RSA public key object
        :rtype: rsa.RSAPublicKey
        """
        pass

    @abstractmethod
    def encrypt_text(
            self,
            text: str,
            key: rsa.RSAPrivateKey,
    ) -> str:
        """Encrypt text using a private key.

        :param text: Text to encrypt
        :type text: str
        :param key: RSA private key for encryption
        :type key: rsa.RSAPrivateKey
        :return: Base64 encoded encrypted text
        :rtype: str
        """
        pass

    @abstractmethod
    def to_signature(
            self,
            data: str,
            key: rsa.RSAPrivateKey,
    ) -> bytes:
        """Create a signature for the given data using a private key.

        :param data: Data to sign
        :type data: str
        :param key: RSA private key for signing
        :type key: rsa.RSAPrivateKey
        :return: Digital signature as bytes
        :rtype: bytes
        """
        pass

    @abstractmethod
    def verify_signature(
            self,
            name_date: str,
            signature: bytes,
            public_key: rsa.RSAPublicKey,
    ) -> bool:
        """Verify a signature for the given data using a public key.

        :param name_date: Original data that was signed
        :type name_date: str
        :param signature: Digital signature to verify
        :type signature: bytes
        :param public_key: RSA public key for verification
        :type public_key: rsa.RSAPublicKey
        :return: True if signature is valid, False otherwise
        :rtype: bool
        """
        pass

    @abstractmethod
    def is_valid(
            self,
            name_date: str,
            signature: str,
    ) -> bool:
        """Validate a license key for a given user and date.

        :param name_date: Text to validate
        :type name_date: str
        :param signature: License key
        :type signature: str
        :return: True if license is valid, False otherwise
        :rtype: bool
        """
        pass


class AsymmetricCryptographySignature(AsymmetricCryptographySignatureABC):
    """Default implementation of AsymmetricCryptographySignatureService using RSA cryptography.

    This class provides concrete implementations for RSA-based cryptographic operations
    including key loading, text encryption, digital signatures, and signature verification.
    Uses PKCS1v15 padding and SHA256 hashing for compatibility with Java implementations.
    """

    CHARSET_NAME = "utf-8"

    def __init__(
            self,
            public_key_pem
    ) -> None:
        """Initialize the AsymmetricCryptographySignature instance.

        Sets up logging for the cryptography operations.
        """
        self.logger = logging.getLogger(__name__)
        self.public_key_pem = public_key_pem

    def to_private_key(
            self,
            path_to_private_key: str,
    ) -> RSAPrivateKey:
        """Load a private key from a PEM file.

        :param path_to_private_key: Path to the PEM-formatted private key file
        :type path_to_private_key: str
        :return: RSA private key object
        :rtype: RSAPrivateKey
        :raises ValueError: If the key is not an RSA private key
        """
        pem_data = Path(path_to_private_key).read_text(encoding=self.CHARSET_NAME)

        # Remove PEM headers and footers
        pem_key = pem_data.replace("-----BEGIN PRIVATE KEY-----\n", "")
        pem_key = pem_key.replace("-----END PRIVATE KEY-----", "")

        # Decode base64
        decoded = base64.b64decode(pem_key)

        # Load the private key
        private_key = serialization.load_der_private_key(decoded, password=None)

        if not isinstance(private_key, RSAPrivateKey):
            raise ValueError("Key is not an RSA private key")

        return private_key

    @lru_cache()
    def to_public_key(
            self,
    ) -> RSAPublicKey:
        """Get the embedded public key.

        :return: RSA public key object loaded from embedded PEM data
        :rtype: RSAPublicKey
        :raises ValueError: If the key is not an RSA public key
        """
        # Remove PEM headers and footers
        pem_key = self.public_key_pem.replace("-----BEGIN PUBLIC KEY-----", "")
        pem_key = pem_key.replace("-----END PUBLIC KEY-----", "")

        # Decode base64
        decoded = base64.b64decode(pem_key)

        # Load the public key
        public_key = serialization.load_der_public_key(decoded)

        if not isinstance(public_key, RSAPublicKey):
            raise ValueError("Key is not an RSA public key")

        return public_key

    def encrypt_text(
            self,
            text: str,
            key: RSAPrivateKey,
    ) -> str:
        """Encrypt text using RSA private key (unusual - typically done with public key).

        Note: This method uses the public key derived from the private key for encryption,
        which is the standard approach. The private key parameter is maintained for
        compatibility with the abstract interface.

        :param text: Plain text to encrypt
        :type text: str
        :param key: RSA private key (public key derived from this is used for encryption)
        :type key: RSAPrivateKey
        :return: Base64 encoded encrypted text
        :rtype: str
        """
        # Note: In Java code, private key is used for encryption, which is unusual
        # This is typically done for digital signatures, not encryption
        # We'll use PKCS1v15 padding to match Java's default RSA behavior
        text_bytes = text.encode(self.CHARSET_NAME)

        # Get the public key from the private key for encryption
        public_key = key.public_key()
        encrypted = public_key.encrypt(text_bytes, padding.PKCS1v15())

        return base64.b64encode(encrypted).decode("ascii")

    def to_signature(
            self,
            data: str,
            key: RSAPrivateKey,
    ) -> bytes:
        """Create a digital signature for the given data.

        Uses PKCS1v15 padding and SHA256 hashing algorithm.

        :param data: Data to be signed
        :type data: str
        :param key: RSA private key for signing
        :type key: RSAPrivateKey
        :return: Digital signature as bytes
        :rtype: bytes
        """
        data_bytes = data.encode(self.CHARSET_NAME)

        signature = key.sign(
            data_bytes,
            padding.PKCS1v15(),
            hashes.SHA256()
        )

        return signature

    def verify_signature(
            self,
            name_date: str,
            signature: bytes,
            public_key: RSAPublicKey,
    ) -> bool:
        """Verify a digital signature for the given data.

        Uses PKCS1v15 padding and SHA256 hashing algorithm for verification.

        :param name_date: Original data that was signed
        :type name_date: str
        :param signature: Digital signature to verify
        :type signature: bytes
        :param public_key: RSA public key for verification
        :type public_key: RSAPublicKey
        :return: True if signature is valid, False otherwise
        :rtype: bool
        """
        try:
            data_bytes = name_date.encode(self.CHARSET_NAME)

            public_key.verify(
                signature,
                data_bytes,
                padding.PKCS1v15(),
                hashes.SHA256()
            )
            return True
        except Exception as e:
            self.logger.error(e)
            return False

    @lru_cache()
    def is_valid(
            self,
            user_date: str,
            signature: str,
    ) -> bool:
        """Validate a license key for a given user and date.

        Creates a text string from user and date, then verifies the signature
        using the embedded public key.

        :param user_date: Username to validate
        :type user_date: str
        :param signature: License Key.
        :type signature: str
        :return: True if license signature is valid, False otherwise
        :rtype: bool
        """
        return self.verify_signature(
            user_date,
            base64.b64decode(signature),
            self.to_public_key())


class LicenseError(Exception):
    """Custom exception for license-related errors.

    Raised when license validation fails or when unlicensed functions
    are called through the requires_license decorator.
    """

    def __init__(
            self,
            message: Optional[str] = None,
    ):
        """Initialize LicenseError with optional message.

        :param message: Error message describing the license issue
        :type message: Optional[str]
        """
        if message:
            super().__init__(message)
        else:
            super().__init__("License validation failed")


class LicenseFileError(Exception):
    """Custom exception for license file-related errors.

    Raised when there are issues reading or processing the license file,
    such as file not found, invalid format, or permission errors.
    """

    def __init__(
            self,
            message: str,
            file_path: Optional[str] = None,
    ):
        """Initialize LicenseFileError with message and optional file path.

        :param message: Error message describing the issue
        :type message: str
        :param file_path: Path to the license file that caused the error
        :type file_path: Optional[str]
        """
        if file_path:
            super().__init__(f"{message} (file: {file_path})")
        else:
            super().__init__(message)


class LicenseManager:
    """A thread-safe singleton license manager for controlling function execution based on licensing status.

    Uses singleton pattern to ensure consistent licensing across the entire application.
    This class manages a set of licensed function names and provides thread-safe
    access to license validation functionality.

    :cvar _instance: Singleton instance storage
    :cvar _lock: Thread synchronization lock
    :cvar _initialized: Initialization flag to prevent multiple initialization
    """

    _instance = None
    _lock = threading.Lock()
    _initialized = False

    def __new__(
            cls,
            *args,
            **kwargs,
    ):
        """Thread-safe singleton implementation.

        :param args: Positional arguments (ignored)
        :param kwargs: Keyword arguments (ignored)
        :return: Singleton instance of LicenseManager
        :rtype: LicenseManager
        """
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(LicenseManager, cls).__new__(cls)
        return cls._instance

    def __init__(
            self,
    ):
        """Initialize the LicenseManager singleton.

        Note: Only the first initialization will set parameters.
        Subsequent calls will maintain existing configuration.

        Environment Variables:
        - GAIT_LICENSE_DATA: License content as fallback if license_data is not provided
        - GAIT_LICENSE_PATH: License file path as fallback if license_path is not provided

        Sets up the default licensed functions ("agent" and "flow") and
        initializes the logger for the instance.

        :raises LicenseFileError: If license file is not found, cannot be read, has invalid format,
                                 or license information is incomplete
        """
        if not LicenseManager._initialized:
            with LicenseManager._lock:
                if not LicenseManager._initialized:
                    user = None
                    date = None
                    self._signature = None
                    public_key_pem = None

                    if license_data := os.environ.get("GAIT_LICENSE_DATA"):
                        try:
                            user, date, self._signature, public_key_pem = license_data.split(":")
                        except ValueError:
                            raise LicenseFileError("Invalid license format: expected 'user:date:signature:public_key'")
                    elif os.environ.get("GAIT_LICENSE_PATH"):
                        license_path = os.path.expanduser(os.environ.get("GAIT_LICENSE_PATH"))
                        fs = get_filesystem(license_path)
                        if fs.exists(license_path):
                            try:
                                with fs.open(license_path, mode="r") as license_fp:
                                    content = json.load(license_fp)
                                    user = content["user"]
                                    date = content["date"]
                                    self._signature = content["signature"]
                                    public_key_pem = content["public_key"]
                            except (IOError, OSError) as e:
                                raise LicenseFileError(f"Error reading license file: {e}", license_path)
                            except ValueError:
                                raise LicenseFileError("Invalid license file format: expected 'user:date:signature:public_key'", license_path)
                        else:
                            raise LicenseFileError("License file not found", license_path)
                    else:
                        raise LicenseFileError("License configuration not found: set GAIT_LICENSE_PATH environment variable")

                    if user is None or date is None or self._signature is None:
                        raise LicenseFileError("License information is incomplete")

                    self._name_date = f"{user}:{date}"
                    self._acs = AsymmetricCryptographySignature(public_key_pem)
                    self._function_names = {"agent", "flow"}
                    self._logger = logging.getLogger(__name__)
                    LicenseManager._initialized = True

    @classmethod
    def instance(
            cls,
    ) -> "LicenseManager":
        """Get the singleton instance of LicenseManager.

        :return: The singleton LicenseManager instance
        :rtype: LicenseManager
        """
        return cls()

    @lru_cache()
    def is_licensed(
            self,
            function_name: str,
    ) -> bool:
        """Check if a function is licensed for execution.

        :param function_name: Name of the function to check
        :type function_name: str
        :return: True if function is licensed, False otherwise
        :rtype: bool
        """
        return self._acs.is_valid(self._name_date, self._signature) and function_name in self._function_names


def requires_license(
        function_name: Optional[str] = None,
):
    """Decorator that enforces licensing for function execution using the singleton LicenseManager.

    :param function_name: Optional custom function name for license lookup.
                         If None, uses the actual function name.
    :type function_name: Optional[str]
    :return: Decorator function
    :rtype: Callable
    :raises LicenseError: When the function is not licensed for execution

    Usage:
        @requires_license()
        def my_function():
            pass

        @requires_license("custom_license_name")
        def another_function():
            pass
    """

    def decorator(
            func: Callable,
    ) -> Callable:
        """Inner decorator function that wraps the target function.

        :param func: Function to be decorated with license checking
        :type func: Callable
        :return: Wrapped function with license validation
        :rtype: Callable
        """

        def _check_license():
            license_manager = LicenseManager.instance()
            license_name = function_name or func.__name__
            if not license_manager.is_licensed(license_name):
                error_msg = f"Function '{license_name}' is not licensed for execution."
                raise LicenseError(error_msg)

        if inspect.iscoroutinefunction(func):
            @functools.wraps(func)
            async def wrapper(
                    *args,
                    **kwargs,
            ):
                _check_license()
                return await func(*args, **kwargs)
        else:
            @functools.wraps(func)
            def wrapper(
                    *args,
                    **kwargs,
            ):
                _check_license()
                return func(*args, **kwargs)

        return wrapper

    return decorator


if __name__ == "__main__":
    # with open(os.path.expanduser("~/mraad.lic"), mode="r") as fp:
    #     _content = fp.read()
    #     os.environ["GAIT_LICENSE_DATA"] = _content
    os.environ["GAIT_LICENSE_PATH"] = "~/mraad.lic"
    manager = LicenseManager.instance()
    print(manager.is_licensed("agent"))
    manager = LicenseManager.instance()
    print(manager.is_licensed("foobar"))
