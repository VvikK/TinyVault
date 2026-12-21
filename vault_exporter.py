import base64
from pathlib import Path
from crypto_engine import encrypt_file
import mimetypes



def create_html_vault(file_path: str, password: str) -> Path:
    """
    Creates an HTML vault for the specified file by encrypting it and embedding it in an HTML file.

    Args:
        file_path (str): The path to the file to include in the HTML vault.
        password (str): The password to use for encryption.

    Returns:
        Path: The path to the generated HTML vault.
    """
    path = Path(file_path)
    mime_type, _ = mimetypes.guess_type(path)
    if mime_type is None:
        raise ValueError(f"Could not determine MIME type for file: {file_path}")
    locked_path = encrypt_file(str(path), password)
    with open(locked_path, "rb") as f:
        encrypted_data = f.read()

    b64_data = base64.b64encode(encrypted_data).decode()

    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <style>
        body {
            margin: 0;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            background-color: #e5e7eb;
            font-family: system-ui, -apple-system, sans-serif;
        }

        .vault-card {
            background: #ffffff;
            padding: 32px;
            border-radius: 12px;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
            text-align: center;
            width: 90%;
            max-width: 480px;
        }

        input[type="password"] {
            padding: 10px 12px;
            width: 70%;
            border: 1px solid #d1d5db;
            border-radius: 6px;
            font-size: 14px;
        }

        button {
            padding: 10px 16px;
            background-color: #2563eb;
            color: white;
            border: none;
            border-radius: 6px;
            font-size: 14px;
            cursor: pointer;
        }

        button:hover {
            background-color: #1d4ed8;
        }

        #output pre {
            text-align: left;
            background: #f3f4f6;
            padding: 12px;
            border-radius: 6px;
            overflow-x: auto;
        }

        #output a {
            display: inline-block;
            margin-top: 12px;
            padding: 10px 20px;
            background-color: #16a34a;
            color: white;
            text-decoration: none;
            border-radius: 6px;
            font-size: 14px;
            font-weight: 500;
        }

        #output a:hover {
            background-color: #15803d;
        }
    </style>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>__FILE_NAME__</title>
    </head>
    <body>
        <div class="vault-card">
            <h2>Unlock __FILE_NAME__</h2>
            <input type="password" id="password" placeholder="Enter password" />
            <button onclick="unlockFile()">Unlock</button>
            <p id="status"></p>
            <div id="output"></div>
        </div>
        <script>
            const FILE_NAME = "__FILE_NAME__";
            const ENCRYPTED_DATA = "__B64_DATA__";
            const MIME_TYPE = "__MIME_TYPE__";

            async function unlockFile() {
                const password = document.getElementById("password").value;
                const status = document.getElementById("status");
                const output = document.getElementById("output");

                if (!password) {
                    status.textContent = "Please enter a password.";
                    return;
                }

                status.textContent = "Unlocking " + FILE_NAME + "...";

                try {
                    // 1. Decode Base64 back into raw bytes
                    const binary = atob(ENCRYPTED_DATA);
                    const bytes = Uint8Array.from(binary, c => c.charCodeAt(0));

                    // 2. Slice salt (16), nonce (12), and ciphertext (rest)
                    const salt = bytes.slice(0, 16);
                    const nonce = bytes.slice(16, 28);
                    const ciphertext = bytes.slice(28);

                    // 3. Import the password for PBKDF2
                    const keyMaterial = await crypto.subtle.importKey(
                        "raw",
                        new TextEncoder().encode(password),
                        "PBKDF2",
                        false,
                        ["deriveKey"]
                    );

                    // 4. Derive the exact same 256-bit AES-GCM key Python used
                    const key = await crypto.subtle.deriveKey(
                        { name: "PBKDF2", salt: salt, iterations: 600000, hash: "SHA-256" },
                        keyMaterial,
                        { name: "AES-GCM", length: 256 },
                        false,
                        ["decrypt"]
                    );

                    // 5. Decrypt! (Throws an error if the password is wrong)
                    const decrypted = await crypto.subtle.decrypt(
                        { name: "AES-GCM", iv: nonce },
                        key,
                        ciphertext
                    );

                    // 6. Create a downloadable Blob & preview if supported
                    status.textContent = "Unlocked!";
                    output.innerHTML = "";

                    const blob = new Blob([decrypted], { type: MIME_TYPE });
                    const url = URL.createObjectURL(blob);

                    // Always show a Download link (works for ANY file type)
                    const link = document.createElement("a");
                    link.href = url;
                    link.download = FILE_NAME;
                    link.textContent = "Download " + FILE_NAME;
                    link.style.display = "block";
                    link.style.marginBottom = "12px";
                    output.appendChild(link);

                    // Inline preview for text or images
                    if (MIME_TYPE.startsWith("text/")) {
                        const pre = document.createElement("pre");
                        pre.textContent = new TextDecoder().decode(decrypted);
                        output.appendChild(pre);
                    } else if (MIME_TYPE.startsWith("image/")) {
                        const img = document.createElement("img");
                        img.src = url;
                        img.style.maxWidth = "100%";
                        output.appendChild(img);
                    }
                } catch (err) {
                    status.textContent = "Wrong password or corrupted file.";
                    output.textContent = "";
                }
            }
        </script>
    </body>
    </html>
    """
    html_content = html_content.replace("__FILE_NAME__", path.name)
    html_content = html_content.replace("__B64_DATA__", b64_data)
    html_content = html_content.replace("__MIME_TYPE__", mime_type)

    html_path = path.with_name(path.stem + "_locked" + ".html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    return html_path

def create_vault(file:str, password:str) -> Path:
    file = Path(file)
    vault = create_html_vault(str(file), password)
    print(f"Created HTML vault -> {vault}")
    return vault


