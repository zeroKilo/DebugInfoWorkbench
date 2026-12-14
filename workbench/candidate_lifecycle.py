"""Shared candidate staging and atomic pinned publication mechanics.

No admission policy, record serialization or independent binary oracle lives here.
A writer must validate its own inputs, produce its own candidate and independently
verify its own output before invoking `publish`. This never authorizes new writes.
"""
import os
import tempfile
from pathlib import Path
from .archive import safe_name
from .errors import PdbError
from .util import file_sha256


def _link_candidate(staged, output):
    """Publish the staged inode, never replacing an existing destination."""
    info = staged.stat(follow_symlinks=False)
    os.link(staged, output)
    return info.st_dev, info.st_ino

def _unlink_published(output, identity):
    """Remove only the inode we published, not a later replacement."""
    try:
        info = output.stat(follow_symlinks=False)
        if (info.st_dev, info.st_ino) == identity:
            output.unlink(missing_ok=True)
    except FileNotFoundError:
        pass


class CandidateTransaction:
    """Single-use staging context; preserve existing destination on collisions.

    Caller performs operation-specific preflight before entry. Temporary sibling
    is unlinked before writing so existing writer.save/clone preconditions hold.
    On failure staging is removed; on a post-publication failure only our own
    hardlinked inode may be removed, never a concurrently replaced file.
    """
    __slots__ = ('source', 'output', 'expected_source_sha256', 'prefix',
                 'candidate', '_published_identity', '_entered')

    def __init__(self, source, output, expected_source_sha256, *, prefix):
        self.source = Path(source)
        self.output = Path(output)
        self.expected_source_sha256 = expected_source_sha256
        if type(prefix) is not str or not prefix.startswith('.') or '/' in prefix or '\\' in prefix:
            raise ValueError('INVALID_CANDIDATE_STAGE_PREFIX')
        self.prefix = prefix
        self.candidate = None
        self._published_identity = None
        self._entered = False

    def __enter__(self):
        if self._entered:
            raise RuntimeError('CANDIDATE_TRANSACTION_ALREADY_ENTERED')
        self._entered = True
        fd, name = tempfile.mkstemp(prefix=self.prefix, suffix='.pdb', dir=self.output.parent)
        try:
            os.close(fd)
        except BaseException:
            os.unlink(name)
            raise
        self.candidate = Path(name)
        self.candidate.unlink()
        return self

    def publish(self, expected_candidate_sha256, *, changed_error, hash_function=file_sha256):
        """Rehash source and candidate immediately before atomic no-overwrite link.

        A specialized writer supplies the same historical error it previously
        used for source/candidate drift. A failed hardlink never removes a
        third-party destination, including an output created by a race.
        """
        if not self._entered or self.candidate is None or self._published_identity is not None:
            raise RuntimeError('CANDIDATE_TRANSACTION_NOT_STAGED_OR_ALREADY_PUBLISHED')
        if (hash_function(self.source) != self.expected_source_sha256 or
                hash_function(self.candidate) != expected_candidate_sha256):
            raise PdbError(changed_error)
        # Pin the inode being published, not a destination that a different
        # process could replace after the hardlink succeeds.
        self._published_identity = _link_candidate(self.candidate, self.output)

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is not None and self._published_identity is not None:
                _unlink_published(self.output, self._published_identity)
        finally:
            if self.candidate is not None:
                self.candidate.unlink(missing_ok=True)
        return False


class TaskOutput:
    """Check task mode, path and registry without creating an output."""
    def __init__(self, ctx, name, extension, reject):
        self.ctx = ctx
        self.name = safe_name(name)
        self.reject = reject
        self.emitter = ctx.emit
        self.target = self.emitter.root.joinpath(*self.name.split('/'))
        if not self.name.lower().endswith(extension):
            reject('OUTPUT_EXTENSION')
        self.check()

    def check(self):
        if self.ctx.mode == 'research':
            self.reject('RESEARCH_MODE')
        if self.name.casefold() in {key.casefold() for key in self.emitter.entries}:
            self.reject('OUTPUT_ALREADY_DECLARED')
        if not self.target.resolve().is_relative_to(self.emitter.root.resolve()):
            self.reject('OUTPUT_OUTSIDE_ROOT')
        if self.target.exists() or self.target.is_symlink():
            self.reject('OUTPUT_MUST_BE_ABSENT')

    def prepare_parent(self):
        self.check()
        self.target.parent.mkdir(parents=True, exist_ok=True)

    def register(self):
        self.emitter.entries[self.name] = self.target

def publish_new(target, *, prefix, filename, stage, current, reject):
    """Stage and check a candidate, then link it without replacing any file.

    The stage callback returns the completed report. Current checks source,
    revision and (for task outputs) registry/path policy before publication.
    No output is registered here. Not a concurrent filesystem security boundary.
    """
    target = Path(target)
    current()
    if target.exists() or target.is_symlink() or not target.parent.is_dir():
        reject('OUTPUT_MUST_BE_ABSENT')
    identity = None
    try:
        with tempfile.TemporaryDirectory(prefix=prefix, dir=target.parent) as tmp:
            staged = Path(tmp) / filename
            report = stage(staged)
            current()
            try:
                identity = _link_candidate(staged, target)
            except FileExistsError:
                reject('OUTPUT_MUST_BE_ABSENT')
            except OSError:
                reject('ATOMIC_PUBLICATION_UNAVAILABLE')
    except BaseException:
        if identity is not None:
            _unlink_published(target, identity)
        raise
    return report

def admission_fields(status, revision, source_sha256):
    return dict(status=status, revision=revision, source_sha256=source_sha256,
                independent_verification=False, authorizes_native_output=False)

def saved_fields(status, revision, source_sha256, digest, size):
    return dict(status=status, revision=revision, source_sha256=source_sha256,
                sha256=digest, size=size, independent_verification=False,
                seed_promotion_authorized=False)
