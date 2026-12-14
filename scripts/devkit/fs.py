"""MECHANICS: the only code that changes files. Dry-run aware, one printed line per change.

Nothing is ever deleted: anything replaced is moved or copied into backup_dir
first, keeping its path relative to home.
"""
import os
import shutil
import tempfile
from pathlib import Path


class Fs:
    def __init__(self, home: Path, backup_dir: Path, dry: bool):
        self.home, self.backup_dir, self.dry = home, backup_dir, dry
        self.backed_up = False  # did this run put anything in backup_dir?

    def show(self, path: Path) -> str:
        return f"~/{path.relative_to(self.home)}" if path.is_relative_to(self.home) else str(path)

    def _backup_path(self, path: Path) -> Path:
        """A fresh backup location for path: never overwrites (or moves into) an earlier backup."""
        self.backed_up = True
        base = dst = self.backup_dir / path.relative_to(self.home)
        n = 1
        while os.path.lexists(dst):
            dst, n = base.with_name(f"{base.name}.{n}"), n + 1
        dst.parent.mkdir(parents=True, exist_ok=True)
        return dst

    def stash(self, path: Path) -> None:
        """Move path (file, folder or link) into the backup dir. No-op if absent."""
        if not os.path.lexists(path):
            return
        print(f"💾 {self.show(path)} → backup")
        if not self.dry:
            shutil.move(str(path), self._backup_path(path))

    def link(self, src: Path, dst: Path) -> None:
        """Make dst a symlink to src, stashing whatever else is there. No-op if already correct."""
        if dst.is_symlink() and os.readlink(dst) == str(src):
            return
        self.stash(dst)
        print(f"🔗 {self.show(dst)} → {self.show(src)}")
        if not self.dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.symlink_to(src)

    def write(self, path: Path, text: str) -> None:
        """Atomically replace path's content (through a symlink if it is one). No-op if unchanged."""
        if path.exists() and path.read_text() == text:
            return
        print(f"📝 {self.show(path)}")
        if self.dry:
            return
        target = path.resolve()
        if target.exists():
            shutil.copy2(target, self._backup_path(path))
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
        with os.fdopen(fd, "w") as f:
            f.write(text)
        if target.exists():
            os.chmod(tmp, target.stat().st_mode & 0o777)
        os.replace(tmp, target)
