from __future__ import annotations

import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from demo_setup import create_demo_workspace
from fileops import FileOps, map_os_error


class FileManagerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("CS 3502 Project 3 - File Manager")
        self.root.geometry("1200x700")

        self.fileops = FileOps()
        self.current_dir = Path.cwd()
        self.current_file: Path | None = None
        self.selected_path: Path | None = None

        self._build_ui()
        self.refresh_view()

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=3)
        self.root.columnconfigure(1, weight=4)
        self.root.rowconfigure(1, weight=1)

        top_bar = ttk.Frame(self.root, padding=8)
        top_bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        top_bar.columnconfigure(1, weight=1)

        ttk.Label(top_bar, text="Current Path:").grid(row=0, column=0, padx=(0, 6))
        self.path_var = tk.StringVar(value=str(self.current_dir))
        self.path_entry = ttk.Entry(top_bar, textvariable=self.path_var)
        self.path_entry.grid(row=0, column=1, sticky="ew")
        ttk.Button(top_bar, text="Go", command=self.go_to_path).grid(row=0, column=2, padx=4)
        ttk.Button(top_bar, text="Up", command=self.go_up).grid(row=0, column=3, padx=4)
        ttk.Button(top_bar, text="Refresh", command=self.refresh_view).grid(row=0, column=4, padx=4)
        ttk.Button(top_bar, text="Demo Setup", command=self.build_demo_workspace).grid(row=0, column=5, padx=4)

        left = ttk.Frame(self.root, padding=8)
        left.grid(row=1, column=0, sticky="nsew")
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)

        button_bar = ttk.Frame(left)
        button_bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        buttons = [
            ("New File", self.create_file),
            ("New Folder", self.create_folder),
            ("Open", self.open_selected),
            ("Rename", self.rename_selected),
            ("Delete", self.delete_selected),
            ("Copy", self.copy_selected),
            ("Move", self.move_selected),
        ]
        for idx, (label, command) in enumerate(buttons):
            ttk.Button(button_bar, text=label, command=command).grid(row=0, column=idx, padx=2)

        columns = ("type", "size", "modified", "permissions")
        self.tree = ttk.Treeview(left, columns=columns, show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="Name")
        self.tree.heading("type", text="Type")
        self.tree.heading("size", text="Size")
        self.tree.heading("modified", text="Modified")
        self.tree.heading("permissions", text="Permissions")
        self.tree.column("#0", width=220)
        self.tree.column("type", width=80, anchor="center")
        self.tree.column("size", width=90, anchor="e")
        self.tree.column("modified", width=150)
        self.tree.column("permissions", width=100)
        self.tree.grid(row=1, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", self.on_double_click)

        tree_scroll = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        tree_scroll.grid(row=1, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=tree_scroll.set)

        right = ttk.Frame(self.root, padding=8)
        right.grid(row=1, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        metadata_frame = ttk.LabelFrame(right, text="Metadata", padding=8)
        metadata_frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        metadata_frame.columnconfigure(1, weight=1)
        self.meta_vars = {}
        labels = ["Name", "Path", "Type", "Size", "Modified", "Created", "Permissions", "Readable", "Writable", "Executable"]
        for i, label in enumerate(labels):
            ttk.Label(metadata_frame, text=f"{label}:").grid(row=i, column=0, sticky="nw", padx=(0, 6), pady=2)
            var = tk.StringVar(value="-")
            self.meta_vars[label.lower()] = var
            ttk.Label(metadata_frame, textvariable=var, wraplength=500).grid(row=i, column=1, sticky="w", pady=2)

        editor_frame = ttk.LabelFrame(right, text="File Content / Editor", padding=8)
        editor_frame.grid(row=1, column=0, sticky="nsew")
        editor_frame.rowconfigure(0, weight=1)
        editor_frame.columnconfigure(0, weight=1)

        self.text = tk.Text(editor_frame, wrap="word")
        self.text.grid(row=0, column=0, sticky="nsew")
        text_scroll = ttk.Scrollbar(editor_frame, orient="vertical", command=self.text.yview)
        text_scroll.grid(row=0, column=1, sticky="ns")
        self.text.configure(yscrollcommand=text_scroll.set)

        editor_buttons = ttk.Frame(editor_frame)
        editor_buttons.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(editor_buttons, text="Save", command=self.save_current_file).grid(row=0, column=0, padx=2)
        ttk.Button(editor_buttons, text="Clear Editor", command=lambda: self.text.delete("1.0", tk.END)).grid(row=0, column=1, padx=2)

        self.status_var = tk.StringVar(value="Ready")
        status = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w")
        status.grid(row=2, column=0, columnspan=2, sticky="ew")

    def set_status(self, message: str) -> None:
        self.status_var.set(message)

    def refresh_view(self) -> None:
        self.path_var.set(str(self.current_dir))
        for item in self.tree.get_children():
            self.tree.delete(item)
        try:
            entries = self.fileops.list_directory(self.current_dir)
            for entry in entries:
                values = (
                    "Directory" if entry.is_dir else "File",
                    "-" if entry.is_dir else f"{entry.size} B",
                    entry.modified,
                    entry.permissions,
                )
                tag = "dir" if entry.is_dir else "file"
                self.tree.insert("", "end", iid=str(entry.path), text=entry.name, values=values, tags=(tag,))
            self.tree.tag_configure("dir", foreground="#1f5aa6")
            self.tree.tag_configure("file", foreground="#202020")
            self.set_status(f"Loaded {len(entries)} item(s) from {self.current_dir}")
        except OSError as exc:
            messagebox.showerror("Directory Error", map_os_error(exc, self.current_dir))
            self.set_status("Failed to load directory")

    def on_select(self, _event=None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        self.selected_path = Path(selection[0])
        self.populate_metadata(self.selected_path)

    def populate_metadata(self, path: Path) -> None:
        try:
            meta = self.fileops.get_metadata(path)
            for key, value in meta.items():
                lookup = self.meta_vars.get(key)
                if lookup is not None:
                    lookup.set(str(value))
            self.set_status(f"Selected: {path.name}")
        except OSError as exc:
            messagebox.showerror("Metadata Error", map_os_error(exc, path))

    def on_double_click(self, _event=None) -> None:
        if not self.selected_path:
            return
        if self.selected_path.is_dir():
            self.current_dir = self.selected_path
            self.refresh_view()
        else:
            self.open_selected()

    def go_to_path(self) -> None:
        target = Path(self.path_var.get()).expanduser()
        if not target.exists() or not target.is_dir():
            messagebox.showerror("Invalid Path", f"That path is not a directory:\n{target}")
            return
        self.current_dir = target.resolve()
        self.refresh_view()

    def go_up(self) -> None:
        parent = self.current_dir.parent
        self.current_dir = parent if parent != self.current_dir else self.current_dir
        self.refresh_view()

    def build_demo_workspace(self) -> None:
        try:
            target = create_demo_workspace(self.current_dir / "demo_workspace")
            self.current_dir = target
            self.refresh_view()
            self.set_status(f"Demo workspace created at {target}")
            messagebox.showinfo("Demo Workspace", f"Demo workspace ready at:\n{target}")
        except OSError as exc:
            messagebox.showerror("Demo Setup Error", map_os_error(exc, self.current_dir))

    def create_file(self) -> None:
        name = simpledialog.askstring("Create File", "Enter file name:")
        if not name:
            return
        try:
            new_path = self.current_dir / name
            self.fileops.create_file(new_path, "")
            self.current_file = new_path
            self.text.delete("1.0", tk.END)
            self.refresh_view()
            self.populate_metadata(new_path)
            self.set_status(f"Created file: {new_path.name}")
        except OSError as exc:
            messagebox.showerror("Create File Error", map_os_error(exc, self.current_dir / name))

    def create_folder(self) -> None:
        name = simpledialog.askstring("Create Folder", "Enter folder name:")
        if not name:
            return
        try:
            self.fileops.create_directory(self.current_dir / name)
            self.refresh_view()
            self.set_status(f"Created folder: {name}")
        except OSError as exc:
            messagebox.showerror("Create Folder Error", map_os_error(exc, self.current_dir / name))

    def open_selected(self) -> None:
        if not self.selected_path:
            messagebox.showwarning("Open", "Select a file first.")
            return
        if self.selected_path.is_dir():
            self.current_dir = self.selected_path
            self.refresh_view()
            return
        try:
            content = self.fileops.read_text_file(self.selected_path)
            self.text.delete("1.0", tk.END)
            self.text.insert("1.0", content)
            self.current_file = self.selected_path
            self.populate_metadata(self.selected_path)
            self.set_status(f"Opened file: {self.selected_path.name}")
        except OSError as exc:
            messagebox.showerror("Open File Error", map_os_error(exc, self.selected_path))

    def save_current_file(self) -> None:
        if not self.current_file:
            messagebox.showwarning("Save", "Open or create a file first.")
            return
        try:
            content = self.text.get("1.0", tk.END)
            self.fileops.update_file(self.current_file, content)
            self.refresh_view()
            self.populate_metadata(self.current_file)
            self.set_status(f"Saved file: {self.current_file.name}")
        except OSError as exc:
            messagebox.showerror("Save Error", map_os_error(exc, self.current_file))

    def rename_selected(self) -> None:
        if not self.selected_path:
            messagebox.showwarning("Rename", "Select a file or folder first.")
            return
        new_name = simpledialog.askstring("Rename", "Enter new name:", initialvalue=self.selected_path.name)
        if not new_name:
            return
        try:
            renamed = self.fileops.rename_path(self.selected_path, new_name)
            if self.current_file == self.selected_path:
                self.current_file = renamed
            self.selected_path = renamed
            self.refresh_view()
            self.set_status(f"Renamed to: {renamed.name}")
        except OSError as exc:
            messagebox.showerror("Rename Error", map_os_error(exc, self.selected_path))

    def delete_selected(self) -> None:
        if not self.selected_path:
            messagebox.showwarning("Delete", "Select a file or folder first.")
            return
        confirm = messagebox.askyesno("Confirm Delete", f"Delete this item?\n{self.selected_path}")
        if not confirm:
            return
        try:
            self.fileops.delete_path(self.selected_path)
            if self.current_file == self.selected_path:
                self.current_file = None
                self.text.delete("1.0", tk.END)
            self.selected_path = None
            self.refresh_view()
            self.set_status("Delete completed")
        except OSError as exc:
            messagebox.showerror("Delete Error", map_os_error(exc, self.selected_path))

    def copy_selected(self) -> None:
        if not self.selected_path:
            messagebox.showwarning("Copy", "Select a file or folder first.")
            return
        destination = filedialog.askdirectory(initialdir=self.current_dir, title="Choose destination directory")
        if not destination:
            return
        try:
            copied = self.fileops.copy_path(self.selected_path, destination)
            self.refresh_view()
            self.set_status(f"Copied to {copied}")
        except OSError as exc:
            messagebox.showerror("Copy Error", map_os_error(exc, destination))

    def move_selected(self) -> None:
        if not self.selected_path:
            messagebox.showwarning("Move", "Select a file or folder first.")
            return
        destination = filedialog.askdirectory(initialdir=self.current_dir, title="Choose destination directory")
        if not destination:
            return
        try:
            moved = self.fileops.move_path(self.selected_path, destination)
            if self.current_file == self.selected_path:
                self.current_file = moved
            self.selected_path = None
            self.refresh_view()
            self.set_status(f"Moved to {moved}")
        except OSError as exc:
            messagebox.showerror("Move Error", map_os_error(exc, destination))


def main() -> None:
    root = tk.Tk()
    style = ttk.Style()
    if "clam" in style.theme_names():
        style.theme_use("clam")
    FileManagerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
