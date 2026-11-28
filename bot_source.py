"""
Read the git state of a bot's source checkout.

The Run Match page shows what a bot is about to run: the branch that is
checked out, its short commit hash and whether the working tree has
uncommitted changes.  The optional "source branch" dropdown of the
custom-match form is filled with the local branches of the same
repository.

Everything is derived from the bot's registered ``source_path`` — no bot
is special-cased, and a bot whose source path is not a git repository
simply has no state to show.
"""

from __future__ import annotations

import logging
import os
import subprocess
from dataclasses import dataclass, field

logger = logging.getLogger('test_lab')

#: Timeout (seconds) for the git queries below.  They are cheap, but they
#: run while a page is rendered, so a wedged git must not hang the page.
GIT_TIMEOUT = 10


@dataclass
class SourceState:
    """The git state of a bot's source checkout."""

    branch: str
    short_sha: str
    dirty_files: int
    branches: list[str] = field(default_factory=list)

    @property
    def is_dirty(self) -> bool:
        return self.dirty_files > 0


def _git(repo_path: str, *args: str) -> str | None:
    """Run a git command in *repo_path* and return its output.

    Returns ``None`` when the command fails (not a repository, unknown
    revision, ...) — the caller then treats the path as "no git repo".
    """
    try:
        result = subprocess.run(
            ['git', '-C', repo_path, *args],
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        logger.warning('git %s in %s failed: %s', ' '.join(args), repo_path, exc)
        return None
    if result.returncode != 0:
        return None
    return result.stdout


def is_git_repo(repo_path: str) -> bool:
    """Return True when *repo_path* is the root of a git repository.

    A path that merely *lies inside* a repository is not accepted: the
    worktree machinery mounts the source path as the bot's source
    directory, so the source path has to be the repository root.
    """
    if not repo_path or not os.path.isdir(repo_path):
        return False
    toplevel = _git(repo_path, 'rev-parse', '--show-toplevel')
    if toplevel is None:
        return False
    toplevel = toplevel.strip()
    if not toplevel:
        return False
    return os.path.realpath(toplevel) == os.path.realpath(repo_path)


def list_local_branches(repo_path: str) -> list[str]:
    """Return the local branches of the repository at *repo_path*."""
    if not is_git_repo(repo_path):
        return []
    output = _git(repo_path, 'branch', '--format=%(refname:short)')
    if output is None:
        return []
    return [line.strip() for line in output.splitlines() if line.strip()]


def get_source_state(repo_path: str) -> SourceState | None:
    """Return the git state of the checkout at *repo_path*.

    ``None`` means *repo_path* is not a git repository — the caller then
    shows nothing at all for that bot.
    """
    if not is_git_repo(repo_path):
        return None

    branch = (_git(repo_path, 'rev-parse', '--abbrev-ref', 'HEAD') or '').strip()
    short_sha = (_git(repo_path, 'rev-parse', '--short', 'HEAD') or '').strip()
    status = _git(repo_path, 'status', '--porcelain') or ''
    dirty_files = len([line for line in status.splitlines() if line.strip()])

    return SourceState(
        branch=branch or 'HEAD',
        short_sha=short_sha,
        dirty_files=dirty_files,
        branches=list_local_branches(repo_path),
    )
