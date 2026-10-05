"""Where the private state lives and which folders may be indexed.

Everything private (config.toml, index.db) sits under home(), which is outside
the repository, so it cannot be committed by accident.
"""
import fnmatch
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

APP = "ProjectRecall"
MAX_FILE_BYTES = 200_000

SKIP_DIRS = {
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__", "dist", "build",
    ".next", ".cache", "site-packages", "target", ".pytest_cache",
}
# Never indexed, whatever the config says.
SECRET_GLOBS = [".env*", "*secret*", "*credential*", "*token*", "*password*", "*.pem", "*.key"]


@dataclass
class Source:
    name: str
    path: Path
    extensions: list[str] = field(default_factory=lambda: [".md"])
    exclude: list[str] = field(default_factory=list)
    # Public sources are already published, so the commit guard ignores their text.
    public: bool = False

    def files(self):
        for root, dirs, names in os.walk(self.path):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in names:
                p = Path(root) / name
                rel = p.relative_to(self.path).as_posix()
                if p.suffix.lower() not in self.extensions:
                    continue
                if any(fnmatch.fnmatch(name.lower(), g) for g in SECRET_GLOBS):
                    continue
                if any(fnmatch.fnmatch(rel, g) for g in self.exclude):
                    continue
                if p.stat().st_size > MAX_FILE_BYTES:
                    continue
                yield p


@dataclass
class Config:
    home: Path
    sources: list[Source]

    @property
    def db_path(self) -> Path:
        return self.home / "index.db"


def home() -> Path:
    override = os.environ.get("RECALL_HOME")
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA") or (Path.home() / ".local" / "share")
    return Path(base) / APP


def load(home_dir: Path | None = None) -> Config:
    home_dir = home_dir or home()
    cfg_file = home_dir / "config.toml"
    if not cfg_file.exists():
        raise FileNotFoundError(f"No config at {cfg_file}. Run `recall init` first.")
    raw = tomllib.loads(cfg_file.read_text(encoding="utf-8"))
    sources = []
    for s in raw.get("sources", []):
        path = Path(s["path"])
        if not path.is_absolute():
            path = (cfg_file.parent / path).resolve()
        sources.append(Source(
            name=s["name"],
            path=path,
            extensions=[e.lower() for e in s.get("extensions", [".md"])],
            exclude=s.get("exclude", []),
            public=s.get("public", False),
        ))
    return Config(home=home_dir, sources=sources)


TEMPLATE = '''# Allowlist: only the folders listed here are indexed.
# [[sources]]
# name = "MyProject"
# path = "C:/Users/me/Projects/MyProject"
# extensions = [".md"]        # default
# exclude = ["drafts/*"]      # globs on the path relative to `path`
# public = false              # true = already published; commit guard ignores its text
'''
