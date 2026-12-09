"""EXPERIMENTAL shared candidate staging and atomic pinned publication mechanics.

No admission policy, record serialization or independent binary oracle lives here.
A writer must validate its own inputs, produce its own candidate and independently
verify its own output before invoking `publish`. This never authorizes new writes.
"""
import os
import tempfile
from pathlib import Path
from .errors import PdbError
from .util import file_sha256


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
        info = self.candidate.stat(follow_symlinks=False)
        os.link(self.candidate, self.output)
        self._published_identity = (info.st_dev, info.st_ino)

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is not None and self._published_identity is not None:
                try:
                    info = self.output.stat(follow_symlinks=False)
                    if (info.st_dev, info.st_ino) == self._published_identity:
                        self.output.unlink(missing_ok=True)
                except FileNotFoundError:
                    pass
        finally:
            if self.candidate is not None:
                self.candidate.unlink(missing_ok=True)
        return False
