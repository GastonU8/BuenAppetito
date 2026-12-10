"""Fail release CI when tracked files include local databases, keys or compiled bytecode.

Only inspects HEAD (git ls-files); never prints file contents or secrets.
This does not rewrite or sanitize Git history.
"""
import subprocess
import sys
from pathlib import PurePosixPath


def prohibited(path):
    normalized = path.replace("\\", "/")
    name = PurePosixPath(normalized).name.lower()
    parts = [p.lower() for p in PurePosixPath(normalized).parts]
    if name in {".env", ".env.production", ".env.prod", "id_rsa", "id_ed25519"}:
        return True
    if "__pycache__" in parts:
        return True
    return any(name.endswith(suffix) for suffix in (
        ".db", ".sqlite", ".sqlite3", ".pyc", ".p12", ".pfx", ".pem", ".key"
    ))


def audit(paths):
    return [path for path in paths if prohibited(path)]


def main():
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"], check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
    except (OSError, subprocess.CalledProcessError):
        print("ERROR: no se pudo inspeccionar el árbol de Git.", file=sys.stderr)
        return 2
    tracked = [p.decode("utf-8", errors="replace") for p in result.stdout.split(b"\0") if p]
    offenders = audit(tracked)
    if offenders:
        print("BLOQUEADO: archivos no apropiados para release:", file=sys.stderr)
        for path in offenders:
            print(f"  {path}", file=sys.stderr)
        return 1
    print(f"OK: {len(tracked)} archivos rastreados sin bases locales ni claves privadas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
