"""Review identity, conventional workspace names and bounded helper targets."""

from pathlib import Path, PureWindowsPath
import re
import stat

from common.markdown import single
from common.storage import RecordError

IDENTITY_FIELDS = ("Task", "Role", "Scope", "Lineage", "Skill Revision")
ROLES = ("discovery-batch", "final-task-definition", "combined-execution-batch",
         "final-substantive", "final-completeness")
SPEC = ("RE", "Review Ledger", "Review Events", "review-ledger.md",
        ("Round", "Submitted Versions"), ("Event",))


def identity(values):
    if set(values) != set(IDENTITY_FIELDS):
        raise RecordError("review identity requires Task/Role/Scope/Lineage/Skill Revision", "invalid_structure")
    values = {key: single(values[key]) for key in IDENTITY_FIELDS}
    workspace_name(values["Role"], values["Scope"], values["Lineage"])
    return values


def workspace_name(role, scope, lineage):
    if role not in ROLES or not re.fullmatch(r"reviewer-(?:0[1-9]|[1-9][0-9]+)", lineage, re.ASCII):
        raise RecordError("invalid Reviewer role or independent lineage")
    if role in ("discovery-batch", "final-task-definition"):
        if not re.fullmatch(r"C(?:0[1-9]|[1-9][0-9]+)", scope, re.ASCII):
            raise RecordError("definition review requires an existing C cycle identity")
        name = scope + "-discovery" if role == "discovery-batch" else (
            ("" if scope == "C01" else scope + "-") + role)
    elif role == "combined-execution-batch":
        if not re.fullmatch(r"B(?:0[1-9]|[1-9][0-9]+)", scope, re.ASCII):
            raise RecordError("execution review requires an existing B batch identity")
        name = "batch-" + scope
    else:
        if scope != "Task":
            raise RecordError("final review scope must be Task")
        name = role
    return name + ("" if lineage == "reviewer-01" else "-" + lineage)


def directory(root):
    root = Path(root).absolute()
    info = root.lstat()
    if (not stat.S_ISDIR(info.st_mode) or root.is_symlink()
            or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
        raise RecordError("authorized workspace root must be an existing nonlinked directory", "unsafe_target")
    return root.resolve(strict=True)


def target(workspace, override=None):
    root = directory(workspace)
    relative = Path(override) if override is not None else Path(SPEC[3])
    # Reject alternate-platform escape syntax too; this is argument validation,
    # not caller authentication or confinement against concurrent path swaps.
    unsafe_component = any(
        part.endswith((".", " ")) or re.fullmatch(
            r"(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9\u00b9\u00b2\u00b3]|LPT[1-9\u00b9\u00b2\u00b3])(?:\..*)?",
            part, re.IGNORECASE)
        for part in relative.parts)
    if (relative.is_absolute() or PureWindowsPath(str(relative)).drive
            or any(c in str(relative) for c in '\\:<>"|?*')
            or ".." in relative.parts or not relative.name or unsafe_component):
        raise RecordError("Review Ledger path must be workspace-relative without traversal", "unsafe_target")
    path = root / relative
    for parent in relative.parents:
        directory(root / parent)
    if path.is_symlink() or (path.exists() and path.resolve() != path):
        raise RecordError("linked Review Ledger target", "unsafe_target")
    return path


def allocate(root, role, scope, lineage):
    path = directory(root) / workspace_name(role, scope, lineage)
    state = "not_written"
    try:
        path.mkdir(mode=0o700)
        state = "uncertain"
        directory(path)
    except (OSError, ValueError) as exc:
        error = RecordError("workspace creation failed; reconcile existing directory before retry",
                            getattr(exc, "code", "io_error"), state)
        error.artifact = str(path)
        raise error from exc
    return {"status": "created", "operation": "workspace", "artifact": str(path),
            "identity": {"Role": role, "Scope": scope, "Lineage": lineage},
            "verification": {"directory_exists": True, "exclusive_creation": True},
            "boundary": "helper_path_validation_only"}
