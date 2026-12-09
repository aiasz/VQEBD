"""Egy fájl commitolt állapotának ellenőrzése ``git`` program nélkül (Fázis 12, terv 8.2).

A Fázis 12 blokkfuttatója csak akkor küldhet be jobot, ha az előrejelzés-fájl **commitolva van és
nem módosult**. A futtató konténerben nincs ``git``, ezért ez a modul közvetlenül a ``.git``
könyvtárat olvassa: a ``HEAD`` commitjából végigjárja a fákat a fájlig, és a munkakönyvtárbeli
fájl blob-azonosítóját összeveti a commitoltéval.

Csak **laza** (nem csomagolt) objektumokat olvas. Egy friss commit a fájlig vezető összes fát
újonnan, laza objektumként hozza létre, ezért a rendes menetben ez elég; csomagolt objektumnál a
modul hibát ad — nem enged át ellenőrizetlen fájlt.

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import zlib
from pathlib import Path
from typing import Any

__all__ = ["GitStateError", "committed_state"]

_TREE_MODE = "40000"


class GitStateError(RuntimeError):
    """A tároló állapota nem olvasható ki (nincs ``.git``, csomagolt vagy sérült objektum)."""


def _resolve_ref(git_dir: Path, ref: str) -> str | None:
    loose = git_dir / ref
    if loose.is_file():
        return loose.read_text(encoding="utf-8").strip()
    packed = git_dir / "packed-refs"
    if packed.is_file():
        for line in packed.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1] == ref:
                return parts[0]
    return None


def _read_object(git_dir: Path, sha: str, expected: str) -> bytes:
    path = git_dir / "objects" / sha[:2] / sha[2:]
    if not path.is_file():
        raise GitStateError(
            f"a(z) {sha[:12]} git-objektum nem olvasható laza objektumként (csomagolt vagy "
            "hiányzik) — az előrejelzés-fájl commitja így nem ellenőrizhető"
        )
    try:
        raw = zlib.decompress(path.read_bytes())
    except zlib.error as exc:
        raise GitStateError(f"a(z) {sha[:12]} git-objektum sérült: {exc}") from exc
    header, _, body = raw.partition(b"\x00")
    kind = header.split(b" ")[0].decode("ascii", "replace")
    if kind != expected:
        raise GitStateError(f"a(z) {sha[:12]} git-objektum típusa {kind}, nem {expected}")
    return body


def _tree_entries(body: bytes) -> dict[str, tuple[str, str]]:
    entries: dict[str, tuple[str, str]] = {}
    position = 0
    while position < len(body):
        space = body.index(b" ", position)
        end = body.index(b"\x00", space)
        mode = body[position:space].decode("ascii")
        name = body[space + 1 : end].decode("utf-8")
        entries[name] = (mode, body[end + 1 : end + 21].hex())
        position = end + 21
    return entries


def _blob_sha(data: bytes) -> str:
    raw = b"blob " + str(len(data)).encode("ascii") + b"\x00" + data
    return hashlib.sha1(raw, usedforsecurity=False).hexdigest()


def committed_state(repo_root: Path, relative_path: str) -> dict[str, Any]:
    """A fájl állapota a ``HEAD`` commithoz képest.

    Args:
        repo_root: A tároló gyökere (benne a ``.git`` könyvtár).
        relative_path: A fájl útja a gyökérhez képest, ``/`` elválasztóval.

    Returns:
        ``head`` (a commit azonosítója), ``branch``, ``commit_time_utc`` (a commitoló időbélyege),
        ``tracked`` (a fájl szerepel-e a commitban), ``matches_head`` (a munkakönyvtárbeli fájl
        bájtra azonos-e a commitolttal) és ``pushed`` (az ``origin`` azonos ágán ugyanez a commit
        áll-e).

    Raises:
        GitStateError: Ha a tároló vagy egy szükséges objektum nem olvasható.
    """
    git_dir = Path(repo_root) / ".git"
    head_file = git_dir / "HEAD"
    if not head_file.is_file():
        raise GitStateError(f"a(z) {git_dir} nem git-tároló (.git/HEAD hiányzik)")
    head_text = head_file.read_text(encoding="utf-8").strip()
    branch: str | None = None
    if head_text.startswith("ref:"):
        ref = head_text.split(None, 1)[1]
        branch = ref.removeprefix("refs/heads/")
        head = _resolve_ref(git_dir, ref)
        if head is None:
            raise GitStateError(f"a(z) {ref} hivatkozás nem oldható fel")
    else:
        head = head_text

    commit = _read_object(git_dir, head, "commit").decode("utf-8", "replace")
    header = commit.split("\n\n", 1)[0].splitlines()
    tree = next(line.split()[1] for line in header if line.startswith("tree "))
    committer = next(line for line in header if line.startswith("committer "))
    stamp = int(committer.rsplit(" ", 2)[1])
    commit_time = _dt.datetime.fromtimestamp(stamp, _dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    parts = [p for p in relative_path.replace("\\", "/").split("/") if p]
    committed_blob: str | None = None
    current = tree
    for depth, name in enumerate(parts):
        entry = _tree_entries(_read_object(git_dir, current, "tree")).get(name)
        if entry is None:
            break
        mode, sha = entry
        last = depth == len(parts) - 1
        if last and mode != _TREE_MODE:
            committed_blob = sha
        elif not last and mode == _TREE_MODE:
            current = sha
        else:
            break

    working = Path(repo_root) / relative_path
    matches = (
        committed_blob is not None
        and working.is_file()
        and _blob_sha(working.read_bytes()) == committed_blob
    )
    remote = None if branch is None else _resolve_ref(git_dir, f"refs/remotes/origin/{branch}")
    return {
        "head": head,
        "branch": branch,
        "commit_time_utc": commit_time,
        "tracked": committed_blob is not None,
        "matches_head": bool(matches),
        "pushed": remote == head,
    }
