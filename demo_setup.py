from __future__ import annotations

from pathlib import Path


def create_demo_workspace(base_dir: str | None = None) -> Path:
    root = Path(base_dir).expanduser().resolve() if base_dir else Path.cwd() / "demo_workspace"
    root.mkdir(parents=True, exist_ok=True)

    (root / "notes.txt").write_text("This is a demo text file.\nYou can open, edit, save, rename, and delete it.\n", encoding="utf-8")
    (root / "draft.md").write_text("# Draft\n\nThis file starts with markdown style content.\n", encoding="utf-8")
    (root / "empty.txt").write_text("", encoding="utf-8")
    (root / "file with spaces.txt").write_text("Paths with spaces should work too.\n", encoding="utf-8")

    nested = root / "projects" / "archive"
    nested.mkdir(parents=True, exist_ok=True)
    (nested / "archived.txt").write_text("Archived content.\n", encoding="utf-8")

    readonly = root / "readonly.txt"
    readonly.write_text("This file is intended for a permission demo.\n", encoding="utf-8")
    readonly.chmod(0o444)

    locked_dir = root / "locked_dir"
    locked_dir.mkdir(exist_ok=True)
    (locked_dir / "inside.txt").write_text("Try creating or deleting inside this folder after its permissions change.\n", encoding="utf-8")
    locked_dir.chmod(0o555)

    big_file = root / "big_file.txt"
    if not big_file.exists() or big_file.stat().st_size < 1_000_000:
        chunk = ("A" * 100 + "\n") * 100
        with open(big_file, "w", encoding="utf-8") as handle:
            for _ in range(100):
                handle.write(chunk)

    return root


if __name__ == "__main__":
    workspace = create_demo_workspace()
    print(f"Demo workspace ready at: {workspace}")
