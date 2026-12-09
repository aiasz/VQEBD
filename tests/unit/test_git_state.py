"""Fázis 12 — a commitolt előrejelzés-fájl ellenőrzése ``git`` program nélkül (terv 8.2, K4).

A futtató konténerben nincs ``git``, ezért a ``vqebd.git_state`` közvetlenül a ``.git`` könyvtár
laza objektumait olvassa. A teszt kézzel épít fel egy apró tárolót (blob, fák, commit, refek).

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import hashlib
import zlib
from pathlib import Path

import pytest

from vqebd.git_state import GitStateError, committed_state

pytestmark = pytest.mark.unit

RELATIVE = "docs/f12/forecast/p0.json"
CONTENT = b'{"kind": "forecast"}\n'


def _store(git_dir: Path, kind: str, body: bytes) -> str:
    raw = kind.encode() + b" " + str(len(body)).encode() + b"\x00" + body
    sha = hashlib.sha1(raw, usedforsecurity=False).hexdigest()
    target = git_dir / "objects" / sha[:2] / sha[2:]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(zlib.compress(raw))
    return sha


def _tree(git_dir: Path, entries: list[tuple[str, str, str]]) -> str:
    body = b"".join(
        mode.encode() + b" " + name.encode() + b"\x00" + bytes.fromhex(sha)
        for mode, name, sha in entries
    )
    return _store(git_dir, "tree", body)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git_dir = tmp_path / ".git"
    blob = _store(git_dir, "blob", CONTENT)
    other = _store(git_dir, "blob", b"readme\n")
    forecast = _tree(git_dir, [("100644", "p0.json", blob)])
    f12 = _tree(git_dir, [("40000", "forecast", forecast)])
    docs = _tree(git_dir, [("40000", "f12", f12)])
    root = _tree(git_dir, [("100644", "README.md", other), ("40000", "docs", docs)])
    commit = _store(
        git_dir,
        "commit",
        (
            f"tree {root}\n"
            "author Teszt Elek <teszt@example.org> 1796817600 +0100\n"
            "committer Teszt Elek <teszt@example.org> 1796817600 +0100\n\n"
            "előrejelzés\n"
        ).encode(),
    )
    (git_dir / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    for ref in ("refs/heads/main", "refs/remotes/origin/main"):
        path = git_dir / ref
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(commit + "\n", encoding="utf-8")
    working = tmp_path / RELATIVE
    working.parent.mkdir(parents=True)
    working.write_bytes(CONTENT)
    return tmp_path


def test_a_committed_unmodified_pushed_file_is_recognised(repo: Path) -> None:
    state = committed_state(repo, RELATIVE)
    assert state["branch"] == "main"
    assert len(state["head"]) == 40
    assert state["tracked"] is True and state["matches_head"] is True
    assert state["pushed"] is True
    assert state["commit_time_utc"] == "2026-12-09T12:00:00Z"


def test_a_modified_working_file_does_not_match_the_commit(repo: Path) -> None:
    (repo / RELATIVE).write_bytes(CONTENT + b" ")
    state = committed_state(repo, RELATIVE)
    assert state["tracked"] is True and state["matches_head"] is False


def test_an_untracked_file_is_not_committed(repo: Path) -> None:
    extra = repo / "docs" / "f12" / "forecast" / "j1.json"
    extra.write_bytes(CONTENT)
    state = committed_state(repo, "docs/f12/forecast/j1.json")
    assert state["tracked"] is False and state["matches_head"] is False


def test_an_unpushed_commit_is_reported(repo: Path) -> None:
    (repo / ".git" / "refs" / "remotes" / "origin" / "main").write_text("0" * 40 + "\n")
    assert committed_state(repo, RELATIVE)["pushed"] is False
    (repo / ".git" / "refs" / "remotes" / "origin" / "main").unlink()
    assert committed_state(repo, RELATIVE)["pushed"] is False


def test_packed_refs_are_understood(repo: Path) -> None:
    head = committed_state(repo, RELATIVE)["head"]
    (repo / ".git" / "refs" / "remotes" / "origin" / "main").unlink()
    (repo / ".git" / "packed-refs").write_text(
        f"# pack-refs with: peeled fully-peeled sorted\n{head} refs/remotes/origin/main\n",
        encoding="utf-8",
    )
    assert committed_state(repo, RELATIVE)["pushed"] is True


def test_a_packed_object_is_a_clear_error_not_a_silent_pass(repo: Path) -> None:
    head = committed_state(repo, RELATIVE)["head"]
    (repo / ".git" / "objects" / head[:2] / head[2:]).unlink()
    with pytest.raises(GitStateError, match="objektum"):
        committed_state(repo, RELATIVE)


def test_a_missing_repository_is_a_clear_error(tmp_path: Path) -> None:
    with pytest.raises(GitStateError, match=r"\.git"):
        committed_state(tmp_path, RELATIVE)
