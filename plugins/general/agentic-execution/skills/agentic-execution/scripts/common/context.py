"""Read working definition documents and pointer without storage or authority inference."""

from pathlib import Path

from common import records, storage
from common.markdown import Markdown


def context(task_dir, brief=None, plan=None, ledger=None):
    root = Path(task_dir).absolute()
    if not root.is_dir():
        raise storage.RecordError("Task Directory must already exist", "unsafe_target")
    items = {}
    for key, mapping, default, title in (
            ("brief", brief, "01-task/task-brief.md", "Task Brief"),
            ("plan", plan, "01-task/task-plan.md", "Task Plan"),
            ("pointer", ledger, "task-ledger.md", "Task Ledger")):
        path = Path(mapping or default)
        path = path if path.is_absolute() else root / path
        item = {"artifact": records.locator(path, root), "authority": "not_evaluated", "source": "working_copy"}
        try:
            snapshot = storage.load(path)
            if key == "pointer":
                doc, _, _ = records.parse(snapshot.data, "ledger")
                markdown = doc.record(doc.section("Current Recovery Pointer", 2))
            else:
                doc = Markdown(snapshot.data)
                if (not doc.headings or doc.headings[0].level != 1 or doc.headings[0].start != 0
                        or doc.headings[0].title != title or sum(h.level == 1 for h in doc.headings) != 1):
                    raise storage.RecordError("unexpected document title", "invalid_structure")
                markdown = snapshot.data.decode("utf-8")
            item.update(status="read", markdown=markdown)
        except FileNotFoundError:
            item["status"] = "missing"
        except (OSError, ValueError) as exc:
            item.update(status="error", error={"code": getattr(exc, "code", "io_error"),
                                               "message": "source could not be safely retrieved"})
        items[key] = item
    failed = any(item["status"] == "error" for item in items.values())
    complete = all(item["status"] == "read" for item in items.values())
    return {"status": "error" if failed else "read", "operation": "context", "items": items,
            "coverage": "complete" if complete else "partial", "atomic_snapshot": False,
            "authority": "not_evaluated"}
