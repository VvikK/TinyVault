import os
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

def derive_key(password: str, salt: bytes) -> bytes:
    """
    Derives a cryptographic key from the given password using the `PBKDF2HMAC` key derivation function.

    Args:
        password (str): The password to derive the key from.
        salt (bytes): The salt to use for key derivation.

    Returns:
        bytes: The derived key.
    """
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=600000,
    )
    return kdf.derive(password.encode())

def encrypt_file(file_path: str, password: str) -> Path:
    """
    Encrypts the specified file using the provided password and AES-GCM encryption.

    Args:
        file_path (str): The path to the file to encrypt.
        password (str): The password to use for encryption.

    Returns:
        Path: The path to the encrypted file.
    """
    file_path = Path(file_path)
    with open(file_path, "rb") as f:
        data = f.read()

    salt = os.urandom(16)
    key = derive_key(password, salt)
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    encrypted_data = aesgcm.encrypt(nonce, data, None)

    output_path = file_path.with_name(file_path.name + ".lock")

    with open(output_path, "wb") as f:
        f.write(salt + nonce + encrypted_data)

    return output_path


def decrypt_file(file_path: str, password: str) -> Path:
    """
    Decrypts the specified file using the provided password and AES-GCM decryption.

    Args:
        file_path (str): The path to the file to decrypt.
        password (str): The password to use for decryption.

    Returns:
        Path: The path to the decrypted file.
    """
    file_path = Path(file_path)
    with open(file_path, "rb") as f:
        encrypted_data = f.read()


    if len(encrypted_data) < 44:
        raise ValueError("Invalid or corrupted .lock file.")
    salt = encrypted_data[:16]
    nonce = encrypted_data[16:28]
    ciphertext = encrypted_data[28:]

    key = derive_key(password, salt)
    aesgcm = AESGCM(key)
    try:
        data = aesgcm.decrypt(nonce, ciphertext, None)
    except InvalidTag:
        print("Invalid password or corrupted file.")
        return

    output_path = file_path.with_name(file_path.stem + ".unlock")
    with open(output_path, "wb") as f:
        f.write(data)
    return output_path

