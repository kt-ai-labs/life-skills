"""Retain the complete old experiment privately without removal or inference."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import stat
import subprocess


def inventory(root):
    rows = {}
    for path in [root, *sorted(root.rglob("*"))]:
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
            raise ValueError("History contains an unsupported path type; nothing may be removed")
        if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
            raise ValueError("History contains a hard-linked file; nothing may be removed")
        row = {"type": "directory" if path.is_dir() else "file", "mode": stat.S_IMODE(info.st_mode)}
        if path.is_file():
            row.update(bytes=info.st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        rows[path.relative_to(root).as_posix()] = row
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()
    task = Path(__file__).resolve().parent.parent
    repo = task.parents[3]
    old = repo / "experiments/codex-compaction-hook"
    destination = task / "private-evidence/execution-workspaces/B04/retained-history"
    tracked = subprocess.check_output(["git", "ls-files", "--", str(old)], cwd=repo, text=True).splitlines()
    expected = {"README.md", "activate.py", "hook.py", "identifiers.py", "live.py", "manual.py",
                "observe.py", "runtime.py", "test_experiment.py"}
    if {Path(p).name for p in tracked} != expected:
        raise ValueError("Old tracked inventory changed; reconcile before retention/removal")
    subprocess.run(["git", "diff", "--exit-code", "d44a1c30475d112080214dd79984431fdc96cc86", "--", str(old)],
                   cwd=repo, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["git", "check-ignore", "--", str(destination)], cwd=repo, check=True,
                   stdout=subprocess.DEVNULL)
    if subprocess.check_output(["git", "ls-files", "--", str(task / "private-evidence")], cwd=repo):
        raise ValueError("Private storage contains tracked files")
    before = inventory(old)
    for rel in before:
        if rel != "." and Path(rel).parts[0] not in expected | {"private-evidence", "__pycache__"}:
            raise ValueError("Unrelated old-directory material; nothing may be removed")
    if args.remove:
        record = json.loads((destination / "retention.json").read_text())
        copy = destination / "old-experiment"
        replacement = repo / "plugins/general/agentic-execution/evals/experiments/codex-compaction-hook"
        if (record["source"] != str(old) or record["retained"] != str(copy)
                or not record["retention_byte_mode_type_identical"]
                or before != record["inventory"] or before != inventory(copy)
                or any(not (replacement / name).is_file() or (replacement / name).is_symlink()
                       for name in ("README.md", "controller.py", "native_trace.py"))):
            raise ValueError("Retention/current inventory or replacement mismatch; nothing may be removed")
        receipt = destination / "removal.json"
        with receipt.open("x", encoding="utf-8") as output:
            json.dump({"intent": "Remove only the unchanged obsolete experiment after exact retention verification",
                       "source": str(old), "retained": str(copy), "inventory": before}, output, indent=2)
            output.write("\n")
        if inventory(old) != before:
            raise ValueError("Old directory changed immediately before removal")
        shutil.rmtree(old)
        if old.exists() or inventory(copy) != before:
            raise ValueError("Removal or retained-history verification failed; preserve existing receipt")
        with (destination / "removal-verified.json").open("x", encoding="utf-8") as output:
            json.dump({"removed": True, "retained_unchanged": True, "intent": str(receipt)}, output)
            output.write("\n")
        print(json.dumps({"verified": True, "removed": True, "retained_unchanged": True}))
        return
    destination.mkdir(parents=True, exist_ok=False, mode=0o700)
    copy = destination / "old-experiment"
    shutil.copytree(old, copy)
    after, retained = inventory(old), inventory(copy)
    if before != after or before != retained:
        raise ValueError("History retention mismatch; preserve both locations and block removal")
    record = {"source": str(old), "retained": str(copy), "original_revision":
              "d44a1c30475d112080214dd79984431fdc96cc86", "inventory": before,
              "source_unchanged": True, "retention_byte_mode_type_identical": True,
              "embedded_locators": "Unchanged old absolute paths refer to the source above; map their relative suffix beneath retained.",
              "removal": "Unperformed; requires replacement and immediately refreshed inventory."}
    with (destination / "retention.json").open("x", encoding="utf-8") as output:
        json.dump(record, output, indent=2)
        output.write("\n")
    print(json.dumps({"verified": True, "removed": False, "record": str(destination / "retention.json")}))


if __name__ == "__main__":
    main()
