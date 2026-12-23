import base64
import html
import json
import mimetypes
import re
from pathlib import Path
from crypto_engine import encrypt_file


def js_safe_string(value: str) -> str:
    """Serialize a Python string into a safe JS string literal."""
    return (
        json.dumps(value)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def render_template(template: str, filename: str, mime_type: str, b64_data: str) -> str:
    replacements = {
        "__HTML_FILENAME__": html.escape(filename, quote=True),
        "__JS_FILENAME__": js_safe_string(filename),
        "__JS_MIME__": js_safe_string(mime_type),
        "__B64_DATA__": b64_data,
    }
    pattern = re.compile("|".join(re.escape(k) for k in replacements))
    return pattern.sub(lambda m: replacements[m.group(0)], template)


def create_html_vault(file_path: str, password: str, export_filepath: str) -> Path:
    """
    Creates an HTML vault for the specified file by encrypting it and embedding it in an HTML file.

    Args:
        file_path (str): The path to the file to include in the HTML vault.
        password (str): The password to use for encryption.
        export_filepath (str): The directory where the HTML vault will be written.

    Returns:
        Path: The path to the generated HTML vault.
    """
    path = Path(file_path)
    output_dir = Path(export_filepath)
    mime_type, _ = mimetypes.guess_type(path)
    mime_type = mime_type or "application/octet-stream" #Fallback filetype if MIME type cannot be determined

    MAX_FILE_SIZE_MB = 100
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    if not output_dir.is_dir():
        raise NotADirectoryError(f"Export folder does not exist: {export_filepath}")
    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise ValueError(f"File too large ({size_mb:.1f} MB). Max is {MAX_FILE_SIZE_MB} MB.")

    locked_path = Path(encrypt_file(str(path), password))
    base_stem = f"{path.stem}_locked"
    suffix = ".html"

    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>__HTML_FILENAME__</title>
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
    </head>
    <body>
        <div class="vault-card">
            <h2>Unlock __HTML_FILENAME__</h2>
            <input type="password" id="password" placeholder="Enter password" />
            <button onclick="unlockFile()">Unlock</button>
            <p id="status"></p>
            <div id="output"></div>
        </div>
        <script>
            const FILE_NAME = __JS_FILENAME__;
            const ENCRYPTED_DATA = "__B64_DATA__";
            const MIME_TYPE = __JS_MIME__;

            async function unlockFile() {
                const password = document.getElementById("password").value;
                const status = document.getElementById("status");
                const output = document.getElementById("output");

                if (!window.crypto || !crypto.subtle) {
                    status.textContent = "Your browser does not support Web Crypto. Open this file in a modern browser.";
                    return;
                }

                if (!password) {
                    status.textContent = "Please enter a password.";
                    return;
                }

                status.textContent = "Unlocking " + FILE_NAME + "...";

                try {
                    // 1. Decode Base64 back into raw bytes
                    const res = await fetch("data:application/octet-stream;base64," + ENCRYPTED_DATA);
                    const bytes = new Uint8Array(await res.arrayBuffer());

                    // 2. Slice salt (16), nonce (12), and ciphertext (rest)
                    //Using subarray instead of slice for better memory managament (zero-copy)
                    const salt = bytes.subarray(0, 16);
                    const nonce = bytes.subarray(16, 28);
                    const ciphertext = bytes.subarray(28); 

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

    try:
        template_prefix, template_suffix = html_content.split("__B64_DATA__", 1)
        html_prefix = render_template(
            template_prefix,
            filename=path.name,
            mime_type=mime_type,
            b64_data="",
        )
        html_suffix = render_template(
            template_suffix,
            filename=path.name,
            mime_type=mime_type,
            b64_data="",
        )

        chunk_size = 3 * 1024 * 1024  # 3 MB (multiple of 3 to avoid mid-stream padding)
        saved_path = None
        for attempt in range(1000):
            filename = (
                f"{base_stem}{suffix}"
                if attempt == 0
                else f"{base_stem} ({attempt}){suffix}"
            )
            candidate = output_dir / filename
            if candidate.is_symlink():
                continue

            output_created = False
            try:
                with open(candidate, "x", encoding="utf-8") as out:
                    output_created = True
                    out.write(html_prefix)
                    with open(locked_path, "rb") as enc_file:
                        while chunk := enc_file.read(chunk_size):
                            out.write(base64.b64encode(chunk).decode("ascii"))
                    out.write(html_suffix)
                saved_path = candidate
                break
            except FileExistsError:
                continue
            except BaseException:
                if output_created:
                    candidate.unlink(missing_ok=True)
                raise

        if saved_path is None:
            raise RuntimeError(
                f"Could not find an available filename for '{base_stem}{suffix}' in '{output_dir}'."
            )

        return saved_path
    finally:
        locked_path.unlink(missing_ok=True)


def create_vault(file: str, export_filepath: Path, password: str) -> Path:
    file = Path(file)
    vault = create_html_vault(str(file), password, str(export_filepath))
    print(f"Created HTML vault -> {vault}")
    return vault