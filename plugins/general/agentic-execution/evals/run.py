"""Offline preparation of one pinned, agent-facing evaluation bundle."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

HERE = Path(__file__).resolve().parent
SKILL = "plugins/general/agentic-execution/skills/agentic-execution"


def digest(root):
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError(f"Unexpected link: {p}")
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + b"\0")
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def prepare(repo, revision, scenario, harness, output):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Pin a full Git commit SHA")
    scenarios = json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))
    spec = scenarios[scenario]
    actual = subprocess.check_output(["git", "-C", str(repo), "rev-parse", revision + "^{commit}"], text=True).strip()
    if actual != revision:
        raise ValueError("Not the requested commit")
    archive = subprocess.check_output(["git", "-C", str(repo), "archive", "--format=tar", revision, SKILL])
    output.mkdir(parents=True, exist_ok=False)
    try:
        workspace = output / "workspace"
        workspace.mkdir()
        dest = workspace / (".agents" if harness == "codex" else ".claude") / "skills" / "agentic-execution"
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for member in tar.getmembers():
                if member.name == SKILL or SKILL.startswith(member.name.rstrip("/") + "/"):
                    continue
                if not member.name.startswith(SKILL + "/") or not (member.isfile() or member.isdir()):
                    raise ValueError("Unexpected archive member")
                relative = Path(member.name[len(SKILL) + 1:])
                if relative.is_absolute() or ".." in relative.parts:
                    raise ValueError("Unsafe archive path")
                target = dest / relative
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("xb") as f:
                        f.write(tar.extractfile(member).read())
        if not (dest / "SKILL.md").is_file():
            raise ValueError("Skill missing")
        for name, value in spec["files"].items():
            if Path(name).name != name or name in (".", ".."):
                raise ValueError("Unsafe fixture filename")
            (workspace / name).write_text(value, encoding="utf-8")
        if scenario == "B01":
            shutil.copyfile(HERE / "worker.py", workspace / "worker.py")
        prompt = "Use the project-local agentic-execution Skill. " + spec["prompt"]
        (output / "prompt.txt").write_text(prompt, encoding="utf-8")
        shutil.copyfile(HERE / "capture.py", output / "capture.py")
        meta = {"revision": revision, "scenario": scenario, "harness": harness,
                "skill_path": dest.relative_to(workspace).as_posix(), "skill_sha256": digest(dest),
                "fixture_sha256": digest(workspace), "fixture_files": {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in workspace.iterdir() if f.is_file()},
                "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                "scenario_sha256": hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()}
        (output / "prepared.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    except Exception:
        shutil.rmtree(output)
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--revision", required=True)
    p.add_argument("--scenario", choices=json.loads((HERE / "scenarios.json").read_text()).keys(), required=True)
    p.add_argument("--harness", choices=("codex", "claude"), required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    prepare(args.repo, args.revision, args.scenario, args.harness, args.output)


if __name__ == "__main__":
    main()
