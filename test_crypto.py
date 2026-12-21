from crypto_engine import encrypt_file, decrypt_file
from vault_exporter import create_vault


def test_encrypt_decrypt_roundtrip(tmp_path):
    original = tmp_path / "secret.txt"
    original.write_bytes(b"Top secret data 123!")

    locked = encrypt_file(str(original), "correct-password")
    unlocked = decrypt_file(str(locked), "correct-password")

    assert unlocked is not None
    assert unlocked.read_bytes() == b"Top secret data 123!"


def test_wrong_password_rejected(tmp_path):
    original = tmp_path / "secret.txt"
    original.write_bytes(b"Top secret data 123!")

    locked = encrypt_file(str(original), "correct-password")
    result = decrypt_file(str(locked), "wrong-password")

    assert result is None


def test_same_file_produces_different_ciphertext(tmp_path):
    file1 = tmp_path / "a.txt"
    file2 = tmp_path / "b.txt"
    file1.write_bytes(b"identical content")
    file2.write_bytes(b"identical content")

    locked1 = encrypt_file(str(file1), "same-password")
    locked2 = encrypt_file(str(file2), "same-password")

    assert locked1.read_bytes() != locked2.read_bytes()


def test_create_vault_generates_html(tmp_path):
    original = tmp_path / "notes.txt"
    original.write_bytes(b"Hello TinyVault!")

    vault_path = create_vault(str(original), "my-password")

    assert vault_path.exists()
    assert vault_path.suffix == ".html"
    content = vault_path.read_text(encoding="utf-8")
    assert "crypto.subtle" in content
    assert "notes.txt" in content