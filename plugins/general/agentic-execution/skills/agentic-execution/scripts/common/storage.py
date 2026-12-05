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


def darwin_library():
    import ctypes
    return ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)


def extended_attributes(path):
    if hasattr(os, "listxattr"):
        return os.listxattr(path)
    if sys.platform == "darwin":
        import ctypes
        api = darwin_library().listxattr
        api.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
        api.restype = ctypes.c_ssize_t
        size = api(os.fsencode(path), None, 0, 0)
        if size < 0:
            raise RecordError("cannot establish extended metadata", "unsupported_metadata")
        if not size:
            return []
        buffer = ctypes.create_string_buffer(size)
        actual = api(os.fsencode(path), buffer, size, 0)
        if actual < 0:
            raise RecordError("cannot read extended metadata", "unsupported_metadata")
        return buffer.raw[:actual].split(b"\0")[:-1]
    if os.name == "nt":
        return []
    raise RecordError("extended metadata inspection unavailable", "unsupported_metadata")


def unsupported_extended_attributes(path):
    # Provenance attribution is handled separately; other xattrs can carry
    # security labels, quarantine state or resource data we cannot preserve.
    allowed = ("com.apple.provenance", b"com.apple.provenance") if sys.platform == "darwin" else ()
    return any(name not in allowed for name in extended_attributes(path))


def provenance(path, create=None):
    """Read macOS attribution, or create it without overwriting OS attribution."""
    if sys.platform != "darwin":
        return None
    import ctypes
    library = darwin_library()
    name, path = b"com.apple.provenance", os.fsencode(path)
    if create is not None:
        setter = library.setxattr
        setter.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p,
                           ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int]
        setter.restype = ctypes.c_int
        # XATTR_NOFOLLOW | XATTR_CREATE: never overwrite newly assigned metadata.
        if setter(path, name, create, len(create), 0, 3) != 0:
            raise RecordError("cannot retain provenance attribution", "unsupported_metadata")
    getter = library.getxattr
    getter.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p,
                      ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int]
    getter.restype = ctypes.c_ssize_t
    size = getter(path, name, None, 0, 0, 1)
    if size < 0:
        if ctypes.get_errno() in (getattr(errno, "ENOATTR", None), getattr(errno, "ENODATA", None)):
            return None
        raise RecordError("cannot read provenance attribution", "unsupported_metadata")
    if not size:
        return b""
    buffer = ctypes.create_string_buffer(size)
    actual = getter(path, name, buffer, size, 0, 1)
    if actual < 0:
        raise RecordError("cannot read provenance attribution", "unsupported_metadata")
    return buffer.raw[:actual]


def security(path):
    if sys.platform == "darwin":
        import ctypes
        library = darwin_library()
        library.acl_get_file.argtypes = [ctypes.c_char_p, ctypes.c_int]
        library.acl_get_file.restype = ctypes.c_void_p
        library.acl_to_text.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ssize_t)]
        library.acl_to_text.restype = ctypes.c_void_p
        library.acl_free.argtypes = [ctypes.c_void_p]
        library.acl_free.restype = ctypes.c_int
        ctypes.set_errno(0)
        acl = library.acl_get_file(os.fsencode(path), 0x100)
        if not acl:
            # Darwin uses ENOENT for an existing file without an extended ACL.
            if ctypes.get_errno() == errno.ENOENT and Path(path).is_file():
                return b""
            raise RecordError("cannot establish macOS ACL", "unsupported_metadata")
        text = None
        try:
            size = ctypes.c_ssize_t()
            text = library.acl_to_text(acl, ctypes.byref(size))
            if not text:
                raise RecordError("cannot read macOS ACL", "unsupported_metadata")
            return ctypes.string_at(text, size.value)
        finally:
            if text:
                library.acl_free(text)
            library.acl_free(acl)
    if os.name != "nt":
        return None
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
        if unsupported_extended_attributes(snapshot.path) or getattr(info, "st_flags", 0):
            raise RecordError("replacement cannot preserve extended metadata", "unsupported_metadata")
        if os.name == "nt" and getattr(info, "st_file_attributes", 0) & ~(stat.FILE_ATTRIBUTE_ARCHIVE | stat.FILE_ATTRIBUTE_NORMAL):
            raise RecordError("replacement cannot preserve special file attributes", "unsupported_metadata")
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
        original_provenance = provenance(snapshot.path)
        fd, name = tempfile.mkstemp(prefix=".ae-", dir=snapshot.path.parent)
        temporary = Path(name)
        with os.fdopen(fd, "wb") as stream:
            info = os.fstat(stream.fileno())
            if (info.st_uid, info.st_gid) != (snapshot.info.st_uid, snapshot.info.st_gid):
                raise RecordError("replacement ownership differs", "unsupported_metadata")
            if unsupported_extended_attributes(temporary):
                raise RecordError("replacement has extended metadata", "unsupported_metadata")
            if stream.write(after) != len(after):
                raise OSError("partial temporary write")
            stream.flush()
            os.chmod(temporary, mode)
            replacement_provenance = provenance(temporary)
            if replacement_provenance is None and original_provenance is not None:
                replacement_provenance = provenance(temporary, create=original_provenance)
                if replacement_provenance != original_provenance:
                    raise RecordError("replacement provenance differs", "unsupported_metadata")
            os.fsync(stream.fileno())
            info = os.fstat(stream.fileno())
        if stat.S_IMODE(info.st_mode) != mode or security(temporary) != snapshot.permissions:
            raise RecordError("replacement permissions differ", "unsupported_metadata")
        check(snapshot)
        if (provenance(snapshot.path) != original_provenance
                or provenance(temporary) != replacement_provenance):
            raise RecordError("provenance changed before replacement", "conflict")
        state = "uncertain"
        os.replace(temporary, snapshot.path)
        check(Snapshot(snapshot.path, info, after, snapshot.permissions))
        if provenance(snapshot.path) != replacement_provenance:
            raise RecordError("replacement provenance differs", "conflict")
    except (OSError, ValueError) as exc:
        raise persistence_error(exc, state) from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError as exc:
                raise persistence_error(exc, state) from exc
