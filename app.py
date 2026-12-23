import customtkinter as ctk
import os
from pathlib import Path
from vault_exporter import create_vault
from tkinter import filedialog
from tkinterdnd2 import DND_FILES, TkinterDnD
import threading

ctk.set_appearance_mode("dark")

COLORS = {
    "bg": "#09090b",          # Main window background
    "surface": "#18181b",     # Drop-zone & input backgrounds
    "border": "#27272a",      # Subtle 1px borders
    "text": "#fafafa",        
    "muted": "#a1a1aa",      
    "accent": "#fafafa",      
    "accent_hover": "#e4e4e7",
    "accent_text": "#09090b", 
    "error": "#ef4444",
    "success": "#22c55e",
}

class App(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.TkdndVersion = TkinterDnD._require(self)

app = App()
app.title("TinyVault")
app.geometry("460x500")
app.configure(fg_color=COLORS["bg"])

title_label = ctk.CTkLabel(app, text="TinyVault", font=("Segoe UI", 22, "bold"))
title_label.pack(pady=(24, 12))

selected_file = None
export_filepath = None

MAX_FILE_SIZE_MB = 100

def set_file(path_str: str):
    global selected_file
    path = Path(path_str)

    if not path.exists() or not path.is_file():
        selected_file = None
        file_label.configure(
            text="Please select a valid file (folders are not supported).",
            text_color="#dc2626",
        )
        return

    try:
        size_mb = path.stat().st_size / (1024 * 1024)
    except OSError:
        selected_file = None
        file_label.configure(
            text="Could not read file. Check permissions or path.",
            text_color="#dc2626",
        )
        return

    if size_mb > MAX_FILE_SIZE_MB:
        selected_file = None
        file_label.configure(
            text=f"File too large ({size_mb:.1f} MB). Max is {MAX_FILE_SIZE_MB} MB.",
            text_color="#dc2626",
        )
        return

    selected_file = path
    file_label.configure(
        text=f"Selected: {selected_file.name} ({size_mb:.1f} MB)",
        text_color="gray",
    )

def set_export_filepath(path_str: str):
    global export_filepath
    export_filepath = Path(path_str)

def choose_file():
    path = filedialog.askopenfilename(title="Select a file to protect")
    if path:
        set_file(path)

def choose_export_filepath():
    path = filedialog.askdirectory(title="Select export filepath")
    if path:
        set_export_filepath(path)
        export_path_label.configure(
            text=f"Export Filepath: {export_filepath}",
            text_color="#16a34a",
        )


def on_drop(event):
    # splitlist() cleanly removes { } braces Windows adds around paths with spaces
    dropped_path = app.tk.splitlist(event.data)[0]
    set_file(dropped_path)

# The Drop-Zone Box
drop_frame = ctk.CTkFrame(
    app,
    fg_color=COLORS["surface"],
    border_width=1,
    border_color=COLORS["border"],
    corner_radius=10,
)
drop_frame.pack(pady=12, padx=32, fill="x")

drop_hint = ctk.CTkLabel(drop_frame, text="Drag & drop a file here", font=("Segoe UI", 14))
drop_hint.pack(pady=(20, 8))

file_button = ctk.CTkButton(
    drop_frame,
    text="Choose File",
    command=choose_file,
    fg_color=COLORS["surface"],
    hover_color=COLORS["border"],
    border_width=1,
    border_color=COLORS["border"],
    text_color=COLORS["text"],
)
file_button.pack(pady=8)

file_label = ctk.CTkLabel(drop_frame, text="No file selected", text_color="gray")
file_label.pack(pady=(4, 20))

drop_frame.drop_target_register(DND_FILES)
drop_frame.dnd_bind("<<Drop>>", on_drop)

# Password input row
password_frame = ctk.CTkFrame(app, fg_color="transparent")
password_frame.pack(pady=(16, 12), padx=32, fill="x")

password_entry = ctk.CTkEntry(
    password_frame,
    placeholder_text="Enter password",
    show="•",
    height=38,
)
password_entry.pack(side="left", fill="x", expand=True)

password_visible = False

def toggle_password():
    global password_visible
    password_visible = not password_visible
    if password_visible:
        password_entry.configure(show="")
        eye_button.configure(text="Hide")
    else:
        password_entry.configure(show="•")
        eye_button.configure(text="Show")

eye_button = ctk.CTkButton(
    password_frame,
    text="Show",
    width=60,
    height=38,
    command=toggle_password,
    fg_color=COLORS["surface"],
    hover_color=COLORS["border"],
    border_width=1,
    border_color=COLORS["border"],
    text_color=COLORS["text"],
)
eye_button.pack(side="right", padx=(6, 0))

created_vault_path = None

def handle_create_vault():
    global created_vault_path
    password = password_entry.get()

    if not selected_file:
        status_label.configure(text="Please select a file first.", text_color="#dc2626")
        return
    if not password:
        status_label.configure(text="Please enter a password.", text_color="#dc2626")
        return
    if export_filepath is None:
        status_label.configure(text="Please select an export folder first.", text_color="#dc2626")
        return

    try:
        created_vault_path = create_vault(str(selected_file), export_filepath, password)
        status_label.configure(
            text=f"Vault created: {created_vault_path.name}",
            text_color="#16a34a",
        )
        open_button.pack(pady=(4, 12))
    except Exception as e:
        status_label.configure(text=f"Error: {e}", text_color="#dc2626")

def open_vault():
    if created_vault_path:
        os.startfile(created_vault_path)

select_filepath_button = ctk.CTkButton(
    app,
    text="Select Export Filepath",
    height=40,
    fg_color=COLORS["surface"],
    hover_color=COLORS["border"],
    border_width=1,
    border_color=COLORS["border"],
    text_color=COLORS["text"],
    command=choose_export_filepath,
)
select_filepath_button.pack(pady=(0, 0), padx=32, fill="x")

export_path_label = ctk.CTkLabel(
    app,
    text="No export folder selected",
    text_color="gray",
)
export_path_label.pack(pady=(0, 8), padx=32)

create_button = ctk.CTkButton(
    app,
    text="Create HTML Vault",
    height=40,
    fg_color=COLORS["accent"],
    hover_color=COLORS["accent_hover"],
    text_color=COLORS["accent_text"],
    font=("Segoe UI", 13, "bold"),
    command=handle_create_vault,
)
create_button.pack(pady=(25, 14), padx=32, fill="x")

status_label = ctk.CTkLabel(app, text="", font=("Segoe UI", 13))
status_label.pack(pady=(0, 4))

# Hidden until a vault is created
open_button = ctk.CTkButton(
    app,
    text="Open Vault in Browser",
    fg_color="transparent",
    border_width=1,
    text_color=("gray10", "gray90"),
    command=open_vault,
)

# 3. Start the event loop
app.mainloop()