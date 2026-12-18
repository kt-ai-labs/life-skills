"""Single-writer persistence with explicit uncertain-write failures."""

from dataclasses import dataclass
import errno
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile


class RecordError(ValueError):
    def __init__(self, message, code="invalid_input", write_state="not_written"):
        super().__init__(message)
        self.code = code
        self.write_state = write_state


def digest(data):
    return hashlib.sha256(data).hexdigest()


def ordinary(info):
    return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and not (getattr(info, "st_file_attributes", 0)
                     & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)))


def file_flags(info):
    ordinary_attributes = (getattr(stat, "FILE_ATTRIBUTE_ARCHIVE", 0)
                           | getattr(stat, "FILE_ATTRIBUTE_NORMAL", 0))
    return (getattr(info, "st_flags", 0),
            getattr(info, "st_file_attributes", 0) & ~ordinary_attributes)


def security(path):
    if sys.platform in ("darwin", "linux"):
        import ctypes
        if sys.platform == "darwin":
            library = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
            acl_type = 0x100
        else:
            from ctypes.util import find_library
            name = find_library("acl")
            if not name:
                raise RecordError("POSIX ACL inspection unavailable", "unsupported_metadata")
            try:
                library = ctypes.CDLL(name, use_errno=True)
            except OSError as exc:
                raise RecordError("POSIX ACL inspection unavailable", "unsupported_metadata") from exc
            acl_type = 0x8000
        library.acl_get_file.argtypes = [ctypes.c_char_p, ctypes.c_int]
        library.acl_get_file.restype = ctypes.c_void_p
        library.acl_to_text.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ssize_t)]
        library.acl_to_text.restype = ctypes.c_void_p
        library.acl_free.argtypes = [ctypes.c_void_p]
        library.acl_free.restype = ctypes.c_int
        ctypes.set_errno(0)
        acl = library.acl_get_file(os.fsencode(path), acl_type)
        if not acl:
            # Darwin uses ENOENT for an existing file without an extended ACL.
            if sys.platform == "darwin" and ctypes.get_errno() == errno.ENOENT and Path(path).is_file():
                return b""
            if sys.platform == "linux" and ctypes.get_errno() == errno.ENOTSUP:
                return None
            raise RecordError("cannot establish file ACL", "unsupported_metadata")
        text = None
        try:
            if sys.platform == "linux":
                # Mode-only ACLs are already covered by the ordinary mode checks.
                library.acl_equiv_mode.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
                library.acl_equiv_mode.restype = ctypes.c_int
                equivalent = library.acl_equiv_mode(acl, None)
                if equivalent < 0:
                    raise RecordError("cannot inspect POSIX ACL", "unsupported_metadata")
                if equivalent == 0:
                    return None
            size = ctypes.c_ssize_t()
            text = library.acl_to_text(acl, ctypes.byref(size))
            if not text:
                raise RecordError("cannot read file ACL", "unsupported_metadata")
            return ctypes.string_at(text, size.value)
        finally:
            if text:
                library.acl_free(text)
            library.acl_free(acl)
    if os.name != "nt":
        raise RecordError("file access-control inspection unavailable", "unsupported_metadata")
    # Compare actual Windows owner/group/DACL; mode bits do not describe ACLs.
    import ctypes
    from ctypes import wintypes
    api = ctypes.WinDLL("advapi32", use_last_error=True).GetFileSecurityW
    api.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.LPVOID,
                    wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    api.restype = wintypes.BOOL
    size = wintypes.DWORD()
    api(str(path), 7, None, 0, ctypes.byref(size))
    if not size.value:
        raise RecordError("cannot establish Windows file security", "unsupported_metadata")
    buffer = ctypes.create_string_buffer(size.value)
    if not api(str(path), 7, buffer, size.value, ctypes.byref(size)):
        raise RecordError("cannot read Windows file security", "unsupported_metadata")
    return buffer.raw[:size.value]


@dataclass
class Snapshot:
    path: Path
    info: os.stat_result
    data: bytes
    permissions: bytes | None


def check(snapshot, expected=None):
    path, original = snapshot.path, snapshot.info
    current = path.lstat()
    if (not ordinary(current) or not os.path.samestat(original, current)
            or (current.st_mode, current.st_uid, current.st_gid)
            != (original.st_mode, original.st_uid, original.st_gid)
            or file_flags(current) != file_flags(original)
            or security(path) != snapshot.permissions
            or path.read_bytes() != (snapshot.data if expected is None else expected)):
        raise RecordError("target changed; reconcile before writing again", "conflict")


def load(path):
    path = Path(path)
    info = path.lstat()
    if not ordinary(info):
        raise RecordError("expected a regular, nonlinked file", "unsafe_target")
    try:
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            if not os.path.samestat(info, os.fstat(stream.fileno())):
                raise RecordError("target replaced during read", "conflict")
            data = stream.read()
        snapshot = Snapshot(path, info, data, security(path))
        check(snapshot)
    except FileNotFoundError as exc:
        raise RecordError("target disappeared during read; reconcile", "conflict") from exc
    return snapshot


def writable(snapshot, replacing=False):
    info = snapshot.info
    mode = stat.S_IMODE(info.st_mode)
    if not mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
        raise RecordError("read-only target", "unsafe_target")
    if mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX):
        raise RecordError("special file mode is unsupported", "unsupported_metadata")
    if replacing:
        if hasattr(os, "geteuid") and info.st_uid != os.geteuid():
            raise RecordError("replacement requires the existing owner", "unsupported_metadata")
        if any(file_flags(info)):
            raise RecordError("replacement cannot preserve file flags", "unsupported_metadata")
    return mode


def persistence_error(exc, state):
    message = str(exc) if isinstance(exc, RecordError) else "persistence operation failed"
    return RecordError(message, getattr(exc, "code", "io_error"), state)


def create(path, data):
    state = "not_written"
    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        fd = os.open(path, flags, 0o600)
        state = "uncertain"
        with os.fdopen(fd, "wb", buffering=0) as stream:
            info = os.fstat(stream.fileno())
            if stream.write(data) != len(data):
                raise OSError("partial initialization")
            os.fsync(stream.fileno())
        check(Snapshot(Path(path), info, data, security(path)))
    except (OSError, ValueError) as exc:
        raise persistence_error(exc, state) from exc


def append(snapshot, suffix):
    state = "not_written"
    try:
        writable(snapshot)
        check(snapshot)
        flags = os.O_RDWR | os.O_APPEND | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with os.fdopen(os.open(snapshot.path, flags), "r+b", buffering=0) as stream:
            if not os.path.samestat(snapshot.info, os.fstat(stream.fileno())):
                raise RecordError("target replaced before append", "conflict")
            check(snapshot)
            state = "uncertain"
            if stream.write(suffix) != len(suffix):
                raise OSError("partial append")
            os.fsync(stream.fileno())
            check(snapshot, snapshot.data + suffix)
    except (OSError, ValueError) as exc:
        raise persistence_error(exc, state) from exc


def replace(snapshot, after):
    state, temporary = "not_written", None
    try:
        mode = writable(snapshot, replacing=True)
        check(snapshot)
        flags = os.O_RDWR | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with os.fdopen(os.open(snapshot.path, flags), "r+b") as stream:
            if not os.path.samestat(snapshot.info, os.fstat(stream.fileno())):
                raise RecordError("target replaced before update", "conflict")
        fd, name = tempfile.mkstemp(prefix=".ae-", dir=snapshot.path.parent)
        temporary = Path(name)
        with os.fdopen(fd, "wb") as stream:
            info = os.fstat(stream.fileno())
            if (info.st_uid, info.st_gid) != (snapshot.info.st_uid, snapshot.info.st_gid):
                raise RecordError("replacement ownership differs", "unsupported_metadata")
            if file_flags(info) != file_flags(snapshot.info) or security(temporary) != snapshot.permissions:
                raise RecordError("replacement access controls or file flags differ", "unsupported_metadata")
            if stream.write(after) != len(after):
                raise OSError("partial temporary write")
            if os.name == "nt":
                os.chmod(temporary, mode)
            else:
                os.fchmod(stream.fileno(), mode)
            stream.flush()
            os.fsync(stream.fileno())
            info = os.fstat(stream.fileno())
        if (stat.S_IMODE(info.st_mode) != mode
                or (info.st_uid, info.st_gid) != (snapshot.info.st_uid, snapshot.info.st_gid)
                or file_flags(info) != file_flags(snapshot.info)
                or security(temporary) != snapshot.permissions):
            raise RecordError("replacement permissions, ownership or file flags differ", "unsupported_metadata")
        check(snapshot)
        state = "uncertain"
        os.replace(temporary, snapshot.path)
        check(Snapshot(snapshot.path, info, after, snapshot.permissions))
    except (OSError, ValueError) as exc:
        raise persistence_error(exc, state) from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError as exc:
                raise persistence_error(exc, state) from exc
