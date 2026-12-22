
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import shutil
import hashlib
import csv

CATEGORIES = {
    "Images": [".jpg", ".png", ".jpeg", ".gif", ".webp"],
    "Documents": [".pdf", ".docx", ".txt", ".doc"],
    "Videos": [".mp4", ".mkv", ".avi"],
    "Audio": [".mp3", ".wav"],
    "Archives": [".zip", ".rar", ".7z"],
    "Code": [".py", ".java", ".html", ".css", ".js"],
    "Spreadsheets": [".xlsx", ".xls", ".csv"],
    "Presentations": [".pptx", ".ppt"],
    "Others": []
}

class FileOrganizer:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart File Organizer Pro")
        self.root.geometry("950x650")
        self.root.configure(bg="#111827")

        self.folders = []
        self.files = []
        self.history = []

        self.build_gui()

    def build_gui(self):
        tk.Label(
            self.root, text="📁 Smart File Organizer Pro",
            font=("Arial", 24, "bold"),
            bg="#111827", fg="white"
        ).pack(pady=15)

        tk.Label(
            self.root, text="Organize • Search • Detect Duplicates",
            bg="#111827", fg="#9CA3AF"
        ).pack()

        buttons = tk.Frame(self.root, bg="#111827")
        buttons.pack(pady=15)

        actions = [
            ("Add Folder", self.add_folder),
            ("Preview", self.preview),
            ("Organize", self.organize),
            ("Duplicates", self.duplicates),
            ("Search", self.search),
            ("Undo", self.undo),
            ("Export CSV", self.export),
            ("Dashboard", self.dashboard)
        ]

        for name, command in actions:
            tk.Button(
                buttons, text=name, command=command,
                bg="#6366F1", fg="white",
                relief="flat", padx=12, pady=9,
                cursor="hand2"
            ).pack(side="left", padx=3)

        self.info = tk.Label(
            self.root, text="Select a folder to begin",
            bg="#111827", fg="#10B981",
            font=("Arial", 12)
        )
        self.info.pack(pady=8)

        self.tree = ttk.Treeview(
            self.root,
            columns=("Name", "Category", "Size", "Location"),
            show="headings"
        )

        for col in ("Name", "Category", "Size", "Location"):
            self.tree.heading(col, text=col)

        self.tree.column("Name", width=180)
        self.tree.column("Category", width=120)
        self.tree.column("Size", width=90)
        self.tree.column("Location", width=480)

        self.tree.pack(fill="both", expand=True, padx=15, pady=15)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background="#1F2937",
            foreground="white",
            fieldbackground="#1F2937",
            rowheight=28
        )
        style.configure(
            "Treeview.Heading",
            background="#374151",
            foreground="white"
        )

    def add_folder(self):
        folder = filedialog.askdirectory()
        if folder and folder not in self.folders:
            self.folders.append(folder)
            self.scan()
            self.info.config(
                text=f"{len(self.folders)} folder(s) selected"
            )

    def category(self, path):
        for name, extensions in CATEGORIES.items():
            if path.suffix.lower() in extensions:
                return name
        return "Others"

    def scan(self):
        self.files = []

        for folder in self.folders:
            base = Path(folder)

            for path in base.rglob("*"):
                try:
                    if not path.is_file() or path.is_symlink():
                        continue

                    relative = path.relative_to(base)

                    if relative.parts[0] in CATEGORIES:
                        continue

                    self.files.append(path)

                except OSError:
                    continue

    def show_files(self, files):
        self.tree.delete(*self.tree.get_children())

        for path in files:
            try:
                size = path.stat().st_size / (1024 * 1024)
                self.tree.insert("", "end", values=(
                    path.name,
                    self.category(path),
                    f"{size:.2f} MB",
                    str(path)
                ))
            except OSError:
                continue

    def preview(self):
        self.scan()
        self.show_files(self.files)
        self.info.config(text=f"{len(self.files)} files found")

    def safe_path(self, path):
        if not path.exists():
            return path

        i = 1
        while True:
            new = path.with_name(
                f"{path.stem}_{i}{path.suffix}"
            )
            if not new.exists():
                return new
            i += 1

    def organize(self):
        if not self.folders:
            messagebox.showwarning("Warning", "Add a folder first!")
            return

        self.scan()

        if not self.files:
            messagebox.showinfo("Info", "No files to organize.")
            return

        if not messagebox.askyesno(
            "Confirm", f"Organize {len(self.files)} files?"
        ):
            return

        batch = []

        for source in self.files:
            try:
                destination = (
                    source.parents[len(source.relative_to(
                        next(f for f in self.folders
                             if source.is_relative_to(Path(f)))
                    ).parts) - 1]
                    if False else None
                )

                base = next(
                    Path(f) for f in self.folders
                    if source.is_relative_to(Path(f))
                )

                destination = base / self.category(source) / source.name
                destination.parent.mkdir(exist_ok=True)
                destination = self.safe_path(destination)

                shutil.move(str(source), str(destination))
                batch.append((source, destination))

            except (OSError, shutil.Error):
                continue

        self.history.append(batch)
        self.scan()
        self.show_files(self.files)
        self.info.config(text=f"Organized {len(batch)} files")
        messagebox.showinfo("Success", f"{len(batch)} files organized!")

    def file_hash(self, path):
        h = hashlib.sha256()
        with open(path, "rb") as file:
            for chunk in iter(lambda: file.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    def duplicates(self):
        self.scan()
        groups = {}

        for path in self.files:
            try:
                key = (path.stat().st_size, self.file_hash(path))
                groups.setdefault(key, []).append(path)
            except OSError:
                continue

        duplicates = [
            path for group in groups.values()
            if len(group) > 1 for path in group
        ]

        self.show_files(duplicates)
        self.info.config(text=f"{len(duplicates)} duplicate files found")

    def search(self):
        if not self.folders:
            messagebox.showwarning("Warning", "Add a folder first!")
            return

        from tkinter.simpledialog import askstring
        word = askstring("Search", "Enter file name or extension:")

        if word:
            self.scan()
            results = [
                p for p in self.files
                if word.lower() in p.name.lower()
            ]
            self.show_files(results)
            self.info.config(text=f"{len(results)} results found")

    def undo(self):
        if not self.history or not self.history[-1]:
            messagebox.showinfo("Undo", "Nothing to undo!")
            return

        if not messagebox.askyesno("Undo", "Restore latest batch?"):
            return

        restored = 0

        for original, moved in reversed(self.history.pop()):
            try:
                if moved.exists():
                    original.parent.mkdir(parents=True, exist_ok=True)
                    target = self.safe_path(original)
                    shutil.move(str(moved), str(target))
                    restored += 1
            except OSError:
                continue

        self.scan()
        self.show_files(self.files)
        self.info.config(text=f"{restored} files restored")

    def export(self):
        if not self.files:
            self.scan()

        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")]
        )

        if not filename:
            return

        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["File", "Category", "Size", "Location"])

            for path in self.files:
                try:
                    writer.writerow([
                        path.name,
                        self.category(path),
                        f"{path.stat().st_size / (1024 * 1024):.2f} MB",
                        str(path)
                    ])
                except OSError:
                    continue

        messagebox.showinfo("Success", "CSV report exported!")

    def dashboard(self):
        self.scan()
        total = sum(
            p.stat().st_size for p in self.files if p.exists()
        )
        messagebox.showinfo(
            "Dashboard",
            f"Total Files: {len(self.files)}\n"
            f"Storage: {total / (1024 * 1024):.2f} MB\n"
            f"Folders: {len(self.folders)}\n"
            f"Organization Batches: {len(self.history)}"
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = FileOrganizer(root)
    root.mainloop()
