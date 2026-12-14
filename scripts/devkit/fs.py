"""MECHANICS: the only code that changes files. Dry-run aware, one printed line per change.

Nothing is ever deleted. Anything replaced is moved or copied into backup_dir
first, keeping its path relative to home, and every change is recorded in
backup_dir/manifest.json so `sync.py undo` can reverse the run exactly.
"""
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

MANIFEST = "manifest.json"


def new_run_dir(root: Path) -> Path:
    """A backup folder name unique to this run (two runs in one second get -2, -3...)."""
    base = dst = root / time.strftime("%Y%m%d-%H%M%S")
    n = 2
    while dst.exists():
        dst, n = base.with_name(f"{base.name}-{n}"), n + 1
    return dst


def _run_order(p: Path) -> tuple:
    """20261214-120000-10 sorts after -9: by timestamp, then numeric suffix."""
    date, time_, *suffix = p.name.split("-") + [""]  # "+ ['']" keeps unpacking safe for odd names
    return (date, time_, int(suffix[0]) if suffix[0].isdigit() else 1)


def latest_run_dir(root: Path) -> Path | None:
    runs = [p for p in root.glob("*/") if (p / MANIFEST).exists()] if root.is_dir() else []
    return max(runs, key=_run_order) if runs else None


def _atomic_write(target: Path, text: str) -> None:
    """Write via a temp file + rename, so a crash leaves the old or new text, never half of it."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
    with os.fdopen(fd, "w") as f:
        f.write(text)
    if target.exists():
        os.chmod(tmp, target.stat().st_mode & 0o777)
    os.replace(tmp, target)


class Fs:
    def __init__(self, home: Path, backup_dir: Path, dry: bool):
        self.home, self.backup_dir, self.dry = home, backup_dir, dry
        self.manifest: list[dict] = []

    @property
    def backed_up(self) -> bool:
        return bool(self.manifest)

    def show(self, path: Path) -> str:
        return f"~/{path.relative_to(self.home)}" if path.is_relative_to(self.home) else str(path)

    def record(self, entry: dict) -> None:
        """Append one undo step to this run's manifest. Callers record BEFORE changing anything
        (write-ahead), so a crash never leaves a change that undo doesn't know about."""
        if self.dry:
            return
        self.manifest.append(entry)
        _atomic_write(self.backup_dir / MANIFEST, json.dumps(self.manifest, indent=1) + "\n")

    def _backup_path(self, path: Path) -> Path:
        """A fresh backup location for path: never overwrites (or moves into) an earlier backup."""
        base = dst = self.backup_dir / path.relative_to(self.home)
        n = 1
        while os.path.lexists(dst):
            dst, n = base.with_name(f"{base.name}.{n}"), n + 1
        dst.parent.mkdir(parents=True, exist_ok=True)
        return dst

    def _created(self, path: Path) -> None:
        """Record that path did not exist before, so undo removes (stashes) it."""
        self.record({"path": str(path.relative_to(self.home)), "backup": None})

    def stash(self, path: Path) -> None:
        """Move path (file, folder or link) into the backup dir. No-op if absent."""
        if not os.path.lexists(path):
            return
        print(f"💾 {self.show(path)} → backup")
        if not self.dry:
            dst = self._backup_path(path)
            self.record({"path": str(path.relative_to(self.home)), "backup": str(dst.relative_to(self.backup_dir))})
            shutil.move(str(path), dst)

    def link(self, src: Path, dst: Path) -> None:
        """Make dst a symlink to src, stashing whatever else is there. No-op if already correct."""
        if dst.is_symlink() and os.readlink(dst) == str(src):
            return
        if os.path.lexists(dst):
            self.stash(dst)
        else:
            self._created(dst)
        print(f"🔗 {self.show(dst)} → {self.show(src)}")
        if not self.dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.symlink_to(src)

    def write(self, path: Path, text: str) -> None:
        """Atomically replace path's content (through a symlink if it is one). No-op if unchanged."""
        if path.exists() and path.read_text() == text:
            return
        print(f"📝 {self.show(path)}")
        if path.is_symlink() and not path.exists():
            self.stash(path)  # dangling link: replace it with a real file here, never create its target
        if self.dry:
            return
        target = path.resolve()
        if target.exists():
            dst = self._backup_path(path)
            shutil.copy2(target, dst)
            # content=True: undo puts the old text back in place (through a symlink), not a file swap
            self.record({"path": str(path.relative_to(self.home)), "backup": str(dst.relative_to(self.backup_dir)), "content": True})
        else:
            self._created(path)
        _atomic_write(target, text)

    def restore(self, entry: dict, run_dir: Path) -> None:
        """Undo one file step from run_dir's manifest; what's there now is stashed (so undo is undoable)."""
        path = self.home / entry["path"]
        src = run_dir / entry["backup"] if entry["backup"] else None
        if src and not os.path.lexists(src):
            print(f"⚠️  backup for {self.show(path)} is gone (already restored, or that run stopped before moving it); skipped")
            return
        if entry.get("content") and path.exists():
            print(f"↩️  {self.show(path)}")
            self.write(path, src.read_text())  # in place: a symlinked config stays a symlink
            return
        if os.path.lexists(path):
            self.stash(path)
        elif src:
            self._created(path)
        if src:
            print(f"↩️  {self.show(path)}")
            if not self.dry:
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), path)
