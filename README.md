# TinyVault

An offline Windows desktop application that encrypts files into standalone, self-decrypting `.html` vaults. Recipients don't need to install any software—they just open the `.html` file in any modern web browser and enter the password. A simple solution with zero bloat.

<img width="457" height="477" alt="image" src="https://github.com/user-attachments/assets/36121f10-68a4-4b24-9c6e-fef4852db15b" />


## Security Architecture
- **Key Derivation:** PBKDF2-HMAC-SHA256 (600,000 iterations, random 16-byte salt)
- **Encryption:** AES-256-GCM (random 12-byte nonce)
- **Browser Decryption:** Native Web Crypto API (`crypto.subtle`) with zero external dependencies or network calls

## Quick Start
```bash
pip install -r requirements.txt
python app.py
