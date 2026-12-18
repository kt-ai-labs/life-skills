"""Independent, model-free B01 execution checks; all generated evidence is private."""

import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tomllib
from unittest.mock import patch


SNAPSHOT = "37065f89278fa636bb7d30a3dd0c8456850c6357"
PLANNING = "6b425e1808ba7f918177cbd03446ba3abd15ca41"
TASK = Path(__file__).resolve().parent.parents[2]
REPO = TASK.parents[3]
EVALS = REPO / "plugins/general/agentic-execution/evals"
SKILL = EVALS.parent / "skills/agentic-execution"
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B01"
EXECUTOR = TASK / "private-evidence/execution-workspaces/B01"


def inventory(root):
    result = {}
    for path in sorted(root.rglob("*")):
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        assert not path.is_symlink(), f"Linked input: {path}"
        if path.is_file():
            data = path.read_bytes()
            result[path.relative_to(root).as_posix()] = {
                "sha256": hashlib.sha256(data).hexdigest(),
                "git_blob": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest(),
                "executable": bool(path.stat().st_mode & 0o111),
            }
    return result


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True).stdout


def verify_snapshot(root, files):
    prefix = root.relative_to(REPO).as_posix() + "/"
    tree = {}
    for entry in git("ls-tree", "-rz", SNAPSHOT, "--", prefix).split(b"\0"):
        if entry:
            metadata, path = entry.split(b"\t", 1)
            mode, kind, blob = metadata.decode().split()
            assert kind == "blob" and mode in ("100644", "100755")
            tree[path.decode().removeprefix(prefix)] = (blob, mode == "100755")
    assert tree == {name: (info["git_blob"], info["executable"]) for name, info in files.items()}


def audit_inputs():
    originals = {"evals": inventory(EVALS), "skill": inventory(SKILL)}
    verify_snapshot(EVALS, originals["evals"])
    verify_snapshot(SKILL, originals["skill"])
    hashes = {name: info["sha256"] for name, info in originals["evals"].items()}
    for round_id in ("r02", "r03"):
        record = json.loads((EXECUTOR / f"verification-{round_id}.json").read_text())
        assert record["file_sha256"] == hashes
        assert inventory(Path(record["copy"])) == originals["evals"]
        assert record["source_and_copy_unchanged"] is True
        assert record["exit_code"] == (1 if round_id == "r02" else 0)
        if round_id == "r03":
            assert record["legacy_exit_code"] == 0
            assert record["skill_file_sha256"] == {
                name: info["sha256"] for name, info in originals["skill"].items()
            }
            assert inventory(Path(record["skill_copy"])) == originals["skill"]
    relative = TASK.relative_to(REPO).as_posix()
    old_ledger = git("show", f"{PLANNING}:{relative}/task-ledger.md").decode().split("## Events\n", 1)[1]
    new_ledger = git("show", f"{SNAPSHOT}:{relative}/task-ledger.md").decode().split("## Events\n", 1)[1]
    assert new_ledger.split("\n### LE040 |", 1)[0] == old_ledger.rstrip("\n") + "\n"
    assert re.findall(r"^### LE(\d+) \|", new_ledger, re.M) == [f"{i:03}" for i in range(1, 50)]
    old_ad = git("show", f"{PLANNING}:{relative}/agentic-decisions.md").decode()
    new_ad = git("show", f"{SNAPSHOT}:{relative}/agentic-decisions.md").decode()
    assert new_ad.split("\n### AD013 |", 1)[0] == old_ad.rstrip("\n") + "\n"
    assert hashlib.sha256((TASK / "04-reviews/02-execution/batches/B01-planning-r01.md").read_bytes()).hexdigest() == (
        "f2c618e9637c44d2caa8e4597a3adceae48c56633e250ec03ff116fce75ff7ea"
    )
    return originals


def matrix(root, copied_evals):
    sys.path.insert(0, str(copied_evals))
    from evalkit import config, prepare, snapshot
    from evalkit.util import EvalKitError
    from tests.synth import make_skill_repo
    from tests.test_prepare import BASE

    counts = {"endpoint": 0, "settings": 0, "auth_catalog_selection": 0, "preparation": 0}
    observations = []
    home = root / "selected-home"
    home.mkdir()

    def select(mode, settings):
        provider = {"id": "fictional"}
        if mode == "direct":
            provider["settings"] = settings
        else:
            text = "[unrelated]\nprivate = 'SYNTHETIC-UNSELECTED'\n[model_providers.unselected]\nenv_key = 'SYNTHETIC-UNSELECTED'\n[model_providers.fictional]\n"
            text += "\n".join(key + " = " + json.dumps(value) for key, value in settings.items())
            (home / "config.toml").write_text(text)
        return config._codex_import({"codex_home": str(home), "provider": provider}, root)["provider"]["settings"]

    def check(mode, settings, allowed, category):
        counts[category] += 1
        try:
            result = select(mode, settings)
        except EvalKitError as error:
            assert not allowed, (mode, settings, str(error))
            assert "SYNTHETIC-SECRET" not in str(error)
            observations.append({"mode": mode, "settings": settings, "accepted": False, "error": str(error)})
        else:
            assert allowed, (mode, settings)
            assert result == settings
            observations.append({"mode": mode, "settings": settings, "accepted": True})

    positive = [
        "https://inference.example.invalid/v1", "HTTPS://EXAMPLE.INVALID", "https://10.0.0.1:443/v1",
        "https://[2001:db8::1]:65535", "https://[::ffff:127.0.0.1]", "https://localhost/path%20name",
        "http://localhost", "hTtP://LoCaLhOsT:1/v1", "http://localhost:65535/path%20name",
        "http://127.0.0.0", "http://127.0.0.1:80/v1", "http://127.128.42.0", "http://127.255.255.255",
        "http://[::1]", "http://[0:0:0:0:0:0:0:1]:8080/v1",
        "http://[0000:0000:0000:0000:0000:0000:0000:0001]:65535", "http://[0::1]:1",
    ]
    negative = ["http://" + host for host in (
        "inference.example.invalid", "10.0.0.1", "172.16.0.1", "192.168.1.1", "169.254.1.1", "0.0.0.0",
        "126.255.255.255", "128.0.0.0", "255.255.255.255", "[::]", "[::2]", "[2001:db8::1]",
        "[::ffff:127.0.0.1]", "[::ffff:7f00:1]", "[::127.0.0.1]", "[::7f00:1]", "[::1%lo0]", "[::1%25lo0]",
        "localhost.", "localhost.example.invalid", "examplelocalhost", "localhost;example.invalid", "local%68ost",
        "%31%32%37.0.0.1", "127.1", "127.0.1", "2130706433", "0177.0.0.1", "127.000.0.1", "0x7f000001",
        "127.0.0.1.", "localhost\u3002", "\uff4cocalhost",
    )]
    for scheme in ("http", "https"):
        negative += [scheme + "://" + authority for authority in (
            "", "@localhost", ":@localhost", "user@localhost", "user:SYNTHETIC-SECRET@localhost",
            "localhost:", "localhost:0", "localhost:65536", "localhost:-1", "localhost:+80", "localhost:abc",
            "localhost:80:90", "localhost:\uff18\uff10", "[::1", "::1]", "::1", "[::1]suffix", "[::1]:",
            "[::1]:0", "[::1]:65536", "[localhost]", "[SYNTHETIC-SECRET]", "[::1]SYNTHETIC-SECRET",
            "local%68ost", "[::1%25lo0]", "localhost\\example.invalid", "localhost\uff1aSYNTHETIC-SECRET",
        )]
        negative += [scheme + "://localhost" + tail for tail in (
            "?", "#", "?SYNTHETIC-SECRET=value", "#SYNTHETIC-SECRET", "\\path", " ", "/path with space",
            "\t", "\r", "\n", "\x00", "\x1f", "\x7f", "\u0085", "\u00a0",
        )]
        negative += [" " + scheme + "://localhost", scheme + ":///path", scheme + ":localhost"]
    negative += ["ftp://localhost", "//localhost", "localhost", "https://user:SYNTHETIC-SECRET@example.invalid"]
    valid_settings = {"name": "Fictional", "base_url": "http://localhost:8080/v1", "wire_api": "responses",
                      "requires_openai_auth": False, "supports_websockets": True, "request_max_retries": 0,
                      "stream_max_retries": 1, "stream_idle_timeout_ms": 1000}
    for mode in ("direct", "imported"):
        for endpoint in positive:
            check(mode, {"base_url": endpoint}, True, "endpoint")
        for endpoint in negative:
            check(mode, {"base_url": endpoint}, False, "endpoint")
        check(mode, {}, True, "settings")
        check(mode, valid_settings, True, "settings")
        for field, kind in config.PROVIDER_FIELDS.items():
            check(mode, {field: 1 if kind is str else "wrong" if kind is bool else True}, False, "settings")
        for field in ("request_max_retries", "stream_max_retries", "stream_idle_timeout_ms"):
            for value in (-1, 1.5, "1"):
                check(mode, {field: value}, False, "settings")
        for settings in ({"wire_api": "chat"}, {"env_key": "SYNTHETIC-SECRET"}, {"base_url": []}):
            check(mode, settings, False, "settings")

    raw = tomllib.loads(BASE.format(name="independent", scenario="light-tool-library"))
    assert "provider" not in config.validate(copy.deepcopy(raw), base=root)["runtime"]
    counts["auth_catalog_selection"] += 1
    direct = copy.deepcopy(raw)
    direct["runtime"].update(codex_home=str(home), provider={"id": "openai", "settings": {}})
    assert config.validate(direct, base=root)["runtime"]["provider"]["settings"] == {}
    counts["auth_catalog_selection"] += 1
    auth = copy.deepcopy(raw)
    auth["runtime"].update(codex_home=str(home), provider={"id": "fictional", "settings": {"requires_openai_auth": True}})
    try:
        config.validate(auth, base=root)
    except EvalKitError as error:
        assert "copy-file" in str(error)
    else:
        raise AssertionError("Required file authentication was bypassed")
    counts["auth_catalog_selection"] += 1
    auth["runtime"]["isolation"]["credentials"] = {"mode": "copy-file"}
    assert config.validate(auth, base=root)["runtime"]["isolation"]["credentials"]["source"] == str(home / "auth.json")
    assert not (home / "auth.json").exists()
    counts["auth_catalog_selection"] += 1
    (home / "config.toml").write_text('model_catalog_json = "catalog.json"\n[model_providers.openai]\n')
    imported = copy.deepcopy(raw)
    imported["runtime"].update(codex_home=str(home), provider={"id": "openai"}, catalog_from_codex=True)
    assert config.validate(imported, base=root)["catalog"] == str(home / "catalog.json")
    counts["auth_catalog_selection"] += 1
    for mutation in ({"catalog": "explicit.json"}, {"runtime": {**imported["runtime"], "catalog_from_codex": "true"}},
                     {"runtime": {**imported["runtime"], "provider": {"id": "missing"}}}):
        invalid = {**copy.deepcopy(imported), **mutation}
        try:
            config.validate(invalid, base=root)
        except EvalKitError:
            pass
        else:
            raise AssertionError("Catalog/import rejection was bypassed")
        counts["auth_catalog_selection"] += 1

    make_skill_repo(root)
    for mode in ("direct", "imported"):
        for index, endpoint in enumerate(("http://127.0.0.1:8080/v1", "http://[0000:0000:0000:0000:0000:0000:0000:0001]:8080/v1")):
            settings = {**valid_settings, "base_url": endpoint}
            select(mode, settings)
            prepared_raw = tomllib.loads(BASE.format(name=f"independent-{mode}-{index}", scenario="light-tool-library"))
            provider = {"id": "fictional", **({"settings": settings} if mode == "direct" else {})}
            prepared_raw["runtime"].update(codex_home=str(home), provider=provider)
            conf = config.validate(prepared_raw, base=root)
            assert prepare.preflight(conf)["ok"]
            prepare.prepare_experiment(conf)
            experiment = root / "out" / prepared_raw["experiment"]["name"]
            assert prepare.verify_prepared(experiment)["ok"]
            for condition in ("base", "cand"):
                rendered = tomllib.loads((experiment / f"controller/{condition}.client-config.toml").read_text())
                assert rendered["model_providers"]["fictional"] == settings
                assert "SYNTHETIC-UNSELECTED" not in json.dumps(rendered)
                metadata = json.loads((experiment / f"trials/{condition}/prepared.json").read_text())
                assert metadata["runtime"]["credentials_mode"] == "none"
                assert metadata["runtime"]["provider_fingerprint"]
            counts["preparation"] += 1
    return {"counts": counts, "observations": observations, "all_passed": True}


def main():
    assert PRIVATE.is_dir() and not PRIVATE.is_symlink()
    run = PRIVATE / "execution-checks-r01"
    run.mkdir()
    originals = audit_inputs()
    copied_evals = run / "source/evals"
    copied_skill = run / "source/skills/agentic-execution"
    for source, destination, key in ((EVALS, copied_evals, "evals"), (SKILL, copied_skill, "skill")):
        shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        assert inventory(destination) == originals[key]
    scratch = run / "tmp"
    scratch.mkdir()
    home = run / "empty-home"
    home.mkdir()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(scratch), HOME=str(home),
               CODEX_HOME=str(home / "codex"), GIT_CONFIG_GLOBAL=os.devnull, GIT_CEILING_DIRECTORIES=str(PRIVATE))
    env.pop("AE_REPLAY_CONFIG", None)
    env.pop("PYTHONPATH", None)
    print(json.dumps({"stage": "inputs_and_copies_verified", "files": {k: len(v) for k, v in originals.items()}}), flush=True)
    matrix_root = run / "matrix"
    matrix_root.mkdir()
    with patch.dict(os.environ, env, clear=True), patch.object(socket, "getaddrinfo", side_effect=AssertionError("No DNS allowed")), patch.object(socket, "create_connection", side_effect=AssertionError("No transport allowed")):
        result = matrix(matrix_root, copied_evals)
    (run / "matrix.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"stage": "matrix_passed", "counts": result["counts"]}), flush=True)
    commands = {
        "full": ([sys.executable, "-B", "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py", "-v"], copied_evals),
        "historical": ([sys.executable, "-B", "-m", "unittest", "tests.test_replay_compat.LegacyCompatibilityTests.test_legacy_scenarios_and_files_are_not_modified", "-v"], EVALS),
    }
    outcomes = {}
    for name, (command, cwd) in commands.items():
        print(json.dumps({"stage": "test_start", "name": name}), flush=True)
        with (run / f"{name}.txt").open("xb") as output:
            process = subprocess.run(command, cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT)
        outcomes[name] = {"command": command, "cwd": str(cwd), "exit_code": process.returncode}
        print(json.dumps({"stage": "test_completed", "name": name, "exit_code": process.returncode}), flush=True)
    unchanged = inventory(EVALS) == originals["evals"] == inventory(copied_evals)
    unchanged = unchanged and inventory(SKILL) == originals["skill"] == inventory(copied_skill)
    record = {"snapshot": SNAPSHOT, "inputs": originals, "env_overrides": {k: env[k] for k in (
        "PYTHONDONTWRITEBYTECODE", "TMPDIR", "HOME", "CODEX_HOME", "GIT_CONFIG_GLOBAL", "GIT_CEILING_DIRECTORIES")},
        "env_unset": ["AE_REPLAY_CONFIG", "PYTHONPATH"], "matrix": result["counts"], "tests": outcomes,
        "source_and_copy_unchanged": unchanged}
    (run / "verification.json").write_text(json.dumps(record, indent=2) + "\n")
    assert unchanged
    assert all(outcome["exit_code"] == 0 for outcome in outcomes.values())
    print(json.dumps({"stage": "complete", "source_and_copy_unchanged": unchanged}), flush=True)


if __name__ == "__main__":
    main()
