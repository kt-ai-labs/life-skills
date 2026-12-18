"""Independent B04 source identity and production-operation verification."""

import argparse
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[7]
TASK = "tasks/agentic-execution/v0.5/01-simplify-verified-outcomes"
SOURCE = "plugins/general/agentic-execution/skills/agentic-execution"
INSTALLED = ".agents/skills/agentic-execution"
SNAPSHOT = "562148cd5f79eaaec2d06f80d3c0657235528142"
PLANNING = "b348ecaefdcbe2b276059d72b0ca33656a52d0ed"
GOVERNING = "99bc92ff02bd5da78ea4dcb134dd99d0cef0df83"
C04 = "7679d62d5b365aeb729ab93d2e173720856bce49"
COMPANION = ROOT / TASK / "private-evidence/reviewer-workspaces/batch-B04"
WORKSPACE = Path(__file__).resolve().parent
SCRIPTS = ROOT / SOURCE / "scripts"
TESTS = ROOT / SOURCE / "tests"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def blob(revision, path):
    return git("show", f"{revision}:{path}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tree_paths(revision, root):
    return git("ls-tree", "-r", "--name-only", revision, "--", root).decode().splitlines()


def source_identity():
    assert git("rev-parse", "HEAD").decode().strip() == SNAPSHOT
    canonical = tree_paths(SNAPSHOT, SOURCE)
    for path in canonical:
        assert (ROOT / path).read_bytes() == blob(SNAPSHOT, path), path
    assert not git("ls-files", "--others", "--exclude-standard", "--", SOURCE)
    installed = tree_paths(GOVERNING, SOURCE)
    for path in installed:
        target = ROOT / (INSTALLED + path[len(SOURCE):])
        assert target.read_bytes() == blob(GOVERNING, path), str(target)
    assert {str(p.relative_to(ROOT / INSTALLED)) for p in (ROOT / INSTALLED).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts} == {p[len(SOURCE) + 1:] for p in installed}
    manifest_path = f"{TASK}/05-results/evidence/B04/source-inputs.sha256"
    manifest = blob(SNAPSHOT, manifest_path)
    assert (ROOT / manifest_path).read_bytes() == manifest
    inputs = dict(line.split("  ", 1)[::-1] for line in manifest.decode().splitlines())
    assert len(inputs) == 17
    changed = git("diff", "--name-only", PLANNING, SNAPSHOT, "--", SOURCE).decode().splitlines()
    assert set(changed) == set(inputs)
    for path, checksum in inputs.items():
        assert digest(blob(SNAPSHOT, path)) == digest((ROOT / path).read_bytes()) == checksum, path
    relative_companion = str(COMPANION.relative_to(ROOT))
    ignore = git("check-ignore", "-v", relative_companion + "/fixture").decode().strip()
    assert "private-evidence/" in ignore
    assert not git("ls-files", "--stage", "--", relative_companion)
    original = f"{TASK}/04-reviews/02-execution/batches/B04-planning-r01.md"
    assert digest((ROOT / original).read_bytes()) == "7a1b1a7176f30fe067bb1e62c282b5c2e67ccf05e00300a89054659e94ec7d81"
    assert digest((WORKSPACE / "check_submission.py").read_bytes()) == "371b510e459e07c16115e878d3fd4bbc16fd5b1d07fd75211aaffee3d81a01a2"
    preserved = []
    for batch, checkpoint in (("B01", "444b5f2153e9603f9696a787b7f50cdd478151e4"),
                              ("B02", "6066ac705f0a87eaa741361beb83653b649fd267"),
                              ("B03", "9a45346d2bb9028b8838031f2f74421d56ff5d5c")):
        git("merge-base", "--is-ancestor", checkpoint, SNAPSHOT)
        for path in (f"{TASK}/04-reviews/02-execution/batches/{batch}-execution-r01.md",
                     f"{TASK}/05-results/evidence/{batch}/README.md",
                     f"{TASK}/05-results/evidence/{batch}/source-inputs.sha256"):
            assert blob(SNAPSHOT, path) == blob(checkpoint, path) == (ROOT / path).read_bytes(), path
        preserved.append({"batch": batch, "checkpoint": checkpoint})
    md = [p for p in canonical if p.endswith(".md")]
    assert md == [p for p in installed if p.endswith(".md")]
    operational = [p for p in md if not p.startswith(SOURCE + "/references/examples/")]
    current = sum(len(blob(SNAPSHOT, p)) for p in operational)
    baseline = sum(len(blob(GOVERNING, p)) for p in operational)
    return {"canonical_files": len(canonical), "canonical_tree": git("rev-parse", f"{SNAPSHOT}:{SOURCE}").decode().strip(),
            "installed_files": len(installed), "manifest_inputs": inputs,
            "changed_paths": changed, "preserved_prerequisites": preserved,
            "companion_exclusion": ignore, "companion_index_empty": True,
            "planning_original_preserved": True,
            "sizes": {"entrypoint": len(blob(SNAPSHOT, SOURCE + "/SKILL.md")),
                      "operational_files": len(operational), "operational_bytes": current,
                      "baseline_bytes": baseline, "open_excess": current - baseline,
                      "all_markdown_files": len(md), "all_markdown_bytes": sum(len(blob(SNAPSHOT, p)) for p in md)}}


sys.dont_write_bytecode = True
sys.path[:0] = [str(SCRIPTS), str(TESTS)]
from common import documents, preflight, profiles, records, storage
from test_document_cli import BRIEF, PLAN
from test_profiles import DEFAULTS

FIELDS = {"Time": "2026-12-04 12:00:00Z", "Time Basis": "captured", "Actor": "Human",
          "Scope": "Fictional composite scope", "Disposition": "Recorded"}
DECISION = "#### Decision\n\nFictional choice, conditional on a separate event.\n\n#### Basis\n\nSynthetic instruction only.\n"
AUDIT = {"allowed": None, "opened": set()}


def audit_open(event, args):
    if event != "open" or AUDIT["allowed"] is None or isinstance(args[0], int):
        return
    path = Path(os.fsdecode(args[0])).resolve()
    mode, flags = args[1:3]
    assert path in AUDIT["allowed"], "unselected file open: " + str(path)
    assert not (isinstance(mode, str) and any(c in mode for c in "wax+")), "write during preflight"
    assert flags & os.O_ACCMODE == os.O_RDONLY, "write flags during preflight"
    AUDIT["opened"].add(path)


sys.addaudithook(audit_open)


def history_identity():
    result = {}
    for kind, filename, count in (("human", "human-decisions.md", 23), ("agentic", "agentic-decisions.md", 15),
                                   ("risk", "risk-tripwires.md", 3), ("ledger", "task-ledger.md", 98)):
        path = f"{TASK}/{filename}"
        submitted = blob(SNAPSHOT, path)
        live = (ROOT / path).read_bytes()
        old_doc, old_items, _ = records.parse(submitted, kind)
        new_doc, new_items, _ = records.parse(live, kind)
        assert len(old_items) == count
        for identity, item in old_items.items():
            assert old_doc.record(item.heading) == new_doc.record(new_items[identity].heading), identity
        if kind != "ledger":
            assert submitted == live
        result[kind] = {"submitted_records": count, "prefix_preserved": True,
                        "later_records": list(new_items)[count:]}
    for kind in ("brief", "plan"):
        path = f"{TASK}/01-task/task-{kind}.md"
        assert (ROOT / path).read_bytes() == blob(SNAPSHOT, path) == blob(PLANNING, path)
        old_doc, _, old, _, _ = documents.parse(blob(C04, path), kind)
        new_doc, _, new, _, _ = documents.parse(blob(SNAPSHOT, path), kind)
        assert list(old) == list(new) == ["O01", "O02", "O03", "O04"]
        assert all(old_doc.record(old[i]) == new_doc.record(new[i]) for i in old)
    for relative in ("01-task/request.md", "03-execution/execution-plan.md", "05-results/evidence/B04/README.md"):
        assert (ROOT / TASK / relative).read_bytes() == blob(SNAPSHOT, f"{TASK}/{relative}")
    changed = git("diff", "--name-only", SNAPSHOT, "--", TASK).decode().splitlines()
    assert all(path in (f"{TASK}/task-ledger.md", f"{TASK}/99-observability/observations.md")
               or path.startswith(f"{TASK}/04-reviews/reviewer-workspaces/batch-B04/") for path in changed), changed
    result["tracked_live_changes"] = changed
    result["effective_c04_objective_bodies_unchanged"] = True
    return result


class FixtureCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="b04-independent-", dir=COMPANION)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def add_hd(self, **fields):
        return records.add(self.root, "human", "Fictional decision", DECISION, {**FIELDS, **fields})

    def set_section(self, kind, name, content):
        old = documents.section(self.root, kind, "read", [name])["record"]
        return documents.section(self.root, kind, "set", [name], content, expected_version=old["version"])

    def complete(self):
        for kind in ("brief", "plan"):
            documents.initialize(self.root, kind, "fictional", "Fictional", checkpointing="git")
        (self.root / "01-task/request.md").write_text("# Request\n")
        for kind in ("human", "agentic"):
            records.initialize(self.root, kind)
        records.initialize(self.root, "ledger", "- **Phase:** Definition\n- **Focus:** Fictional\n- **Next:** Review\n")
        self.set_section("brief", "framing", "Fictional problem.")
        self.set_section("brief", "Intended Outcome", "Fictional outcome.")
        self.set_section("plan", "Reviewer Profiles", DEFAULTS)
        self.set_section("plan", "Overall strategy", "Fictional strategy.")
        documents.objective(self.root, "brief", "add", title="Result", content=BRIEF)
        documents.objective(self.root, "plan", "add", "O01", content=PLAN)
        for kind in ("brief", "plan"):
            self.set_section(kind, "References", "### Authoritative\n\nFictional source.\n\n### Context\n\nFictional context.\n")

    def cli(self, relative, *args, content=""):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / relative), str(self.root), *args],
                                input=content.encode(), capture_output=True, cwd=self.root)
        self.assertFalse(result.stderr, result.stderr)
        return result.returncode, json.loads(result.stdout)

    def files(self):
        return {str(p.relative_to(self.root)): digest(p.read_bytes()) for p in self.root.rglob("*") if p.is_file()}

    def check_audited(self, mappings=None, witnesses=None):
        selected = {name: (self.root / path).resolve() for name, path in {**preflight.DEFAULTS, **(mappings or {})}.items()}
        before = self.files()
        AUDIT["allowed"], AUDIT["opened"] = set(selected.values()), set()
        try:
            result = preflight.check(self.root, mappings, witnesses)
        finally:
            AUDIT["allowed"] = None
        self.assertEqual(before, self.files())
        self.assertTrue(AUDIT["opened"] <= set(selected.values()))
        return result


class RelationshipEdges(FixtureCase):
    def setUp(self):
        super().setUp()
        records.initialize(self.root, "human")

    def test_deep_forks_and_common_resolution(self):
        self.add_hd()
        self.add_hd(Supersedes="HD001")
        self.add_hd(Supersedes="HD001")
        self.add_hd(Supersedes="HD002")
        view = records.read(self.root, "human", effective=True)
        self.assertEqual([i["id"] for i in view["records"]], ["HD001", "HD003", "HD004"])
        self.assertEqual(view["coverage"]["warnings"][0]["alternatives"], ["HD003", "HD004"])
        self.add_hd(Supersedes="HD003 HD004")
        view = records.read(self.root, "human", effective=True)
        self.assertEqual([i["id"] for i in view["records"]], ["HD005"])
        self.assertFalse(view["coverage"]["warnings"])
        self.assertTrue(all(i["witnesses"] for i in view["coverage"]["excluded"]))

    def test_revoked_replacement_never_restores_earlier_authority(self):
        self.add_hd()
        self.add_hd(Supersedes="HD001")
        self.add_hd(Revokes="HD002")
        view = records.read(self.root, "human", effective=True)
        self.assertEqual([i["id"] for i in view["records"]], ["HD003"])
        self.assertEqual(view["coverage"]["authority"], "not_evaluated")

    def test_unresolved_conflict_survives_separate_replacements(self):
        self.add_hd()
        self.add_hd(**{"Conflicts With": "HD001"})
        self.add_hd(Supersedes="HD001")
        self.add_hd(Supersedes="HD002")
        view = records.read(self.root, "human", effective=True)
        self.assertEqual(len(view["records"]), 4)
        self.assertEqual(view["coverage"]["warnings"][0]["kind"], "declared_conflict")
        self.add_hd(Supersedes="HD003 HD004")
        self.assertEqual([i["id"] for i in records.read(self.root, "human", effective=True)["records"]], ["HD005"])

    def test_refinement_legacy_conditions_and_old_selectors(self):
        self.add_hd(Expiry="2020", Fulfilled="yes")
        first = records.read(self.root, "human", all_records=True)["records"][0]
        self.add_hd(Refines="HD001")
        self.add_hd()
        view = records.read(self.root, "human", effective=True)
        self.assertEqual(len(view["records"]), 3)
        self.assertEqual(view["records"][0], first)
        self.assertEqual(records.read(self.root, "human", identities=("HD001",))["records"][0], first)
        self.assertEqual(records.read(self.root, "human", last=1)["records"][0]["id"], "HD003")
        self.assertEqual(len(records.read(self.root, "human", listing=True)["records"]), 3)
        self.assertEqual(records.read(self.root, "human", contains="conditional", limit=1)["records"][0], first)

    def test_malformed_late_source_blocks_every_read_and_append(self):
        self.add_hd()
        path = self.root / "human-decisions.md"
        path.write_bytes(path.read_bytes() + b"\n### HD002 | Partial\n\n- **Time:** unknown\n")
        before = path.read_bytes()
        for selector in ({"effective": True}, {"all_records": True}, {"identities": ("HD001",)},
                         {"contains": "conditional", "limit": 1}, {"listing": True}):
            with self.subTest(selector=selector), self.assertRaises(storage.RecordError):
                records.read(self.root, "human", **selector)
        with self.assertRaises(storage.RecordError):
            self.add_hd(Supersedes="HD001")
        self.assertEqual(path.read_bytes(), before)

    def test_stale_append_and_uncertain_partial_append_are_not_retried(self):
        self.add_hd()
        path = self.root / "human-decisions.md"
        append = storage.append

        def changed(snapshot, suffix):
            path.write_bytes(snapshot.data + b"\n")
            return append(snapshot, suffix)

        with patch.object(storage, "append", side_effect=changed), self.assertRaises(storage.RecordError) as error:
            self.add_hd(Supersedes="HD001")
        self.assertEqual(error.exception.write_state, "not_written")
        self.assertEqual(len(records.read(self.root, "human", all_records=True)["records"]), 1)

        def partial(snapshot, suffix):
            path.write_bytes(snapshot.data + suffix[:-1])
            raise storage.RecordError("synthetic partial append", write_state="uncertain")

        with patch.object(storage, "append", side_effect=partial) as operation, self.assertRaises(storage.RecordError) as error:
            self.add_hd(Supersedes="HD001")
        self.assertEqual(operation.call_count, 1)
        self.assertEqual((error.exception.write_state, error.exception.candidate_id), ("uncertain", "HD002"))
        with self.assertRaises(storage.RecordError):
            records.read(self.root, "human", effective=True)


class ProfileEdges(FixtureCase):
    def test_every_gate_override_is_complete_and_isolated(self):
        for gate, role in profiles.GATES.items():
            config = profiles.parse(DEFAULTS + f"\n### Gate Overrides\n\n- **{gate}:**\n  - Codex: Fictional Model High\n")
            for selected in profiles.GATES:
                result = profiles.resolve(config, selected, "Codex")
                self.assertEqual(result["source"], "override" if selected == gate else "default")
                self.assertEqual(result["model"], "Fictional Model" if selected == gate else "Sol")
                self.assertEqual(result["role"], profiles.GATES[selected])
                self.assertEqual(profiles.resolve(config, selected, "Claude Code")["model"], "Opus")

    def test_invalid_unselected_override_also_blocks_selection(self):
        self.complete()
        for invalid in ("  - Codex: Fictional\n", "  - Codex: Fictional Guess\n", "  - Other: Fictional High\n",
                        "  - Codex: Fictional High\n  - Codex: Another Max\n"):
            self.set_section("plan", "Reviewer Profiles", DEFAULTS + "\n### Gate Overrides\n\n- **Final Execution Completeness:**\n" + invalid)
            before = self.files()
            code, result = self.cli("plan/profiles.py", "--gate", "Discovery Batch", "--harness", "Codex")
            self.assertEqual(code, 1)
            self.assertEqual(result["error"]["code"], "invalid_profile")
            self.assertEqual(before, self.files())

    def test_unconfirmed_or_unavailable_labels_never_become_certification(self):
        config = profiles.parse(DEFAULTS.replace("Confirmed by human.", "Proposed, no authority.").replace("Sol Max", "Unavailable Fictional Model Max"))
        result = profiles.resolve(config, "Discovery Batch", "Codex")
        self.assertEqual(result["model"], "Unavailable Fictional Model")
        for key in ("confirmation", "installed_support", "effective_runtime"):
            self.assertEqual(result[key], "not_evaluated")
        for gate, harness in (("Batch", "Codex"), ("Discovery Batch", "codex"), ("Discovery Batch", "Unknown")):
            with self.assertRaises(storage.RecordError):
                profiles.resolve(config, gate, harness)

    def test_addressed_override_preserves_status_and_unrelated_bytes(self):
        self.complete()
        path = self.root / "01-task/task-plan.md"
        path.write_bytes(path.read_bytes().replace(b"Status:** Draft", b"Status:** Approved"))
        before = path.read_bytes().split(b"## Checkpointing", 1)[1]
        result = self.set_section("plan", "Reviewer Profiles", DEFAULTS + "\n### Gate Overrides\n\n- **Discovery Batch:**\n  - Codex: Sol High\n")
        self.assertTrue(result["verification"]["document_status_preserved"])
        self.assertEqual(documents.parse(path.read_bytes(), "plan")[1]["Status"], "Approved")
        self.assertEqual(path.read_bytes().split(b"## Checkpointing", 1)[1], before)
        self.assertEqual(profiles.read(self.root, "Discovery Batch", "Codex")["selection"]["effort"], "high")
        self.assertEqual(profiles.read(self.root, "Execution Batch Acceptance", "Codex")["selection"]["effort"], "max")


class PreflightEdges(FixtureCase):
    def setUp(self):
        super().setUp()
        self.complete()

    def test_real_cli_checked_invalid_and_partial_exits(self):
        before = self.files()
        code, result = self.cli("task/check.py")
        self.assertEqual((code, result["exit_code"], result["status"]), (0, 0, "checked"))
        self.assertEqual(self.files(), before)
        code, result = self.cli("task/check.py", "--request-path", "absent-request.md")
        self.assertEqual((code, result["exit_code"], result["status"]), (2, 2, "partial"))
        path = self.root / "human-decisions.md"
        path.write_bytes(path.read_bytes() + b"\n### HD001 | Incomplete\n")
        before = self.files()
        code, result = self.cli("task/check.py")
        self.assertEqual((code, result["exit_code"], result["status"]), (1, 1, "invalid"))
        self.assertEqual(self.files(), before)

    def test_mapped_pairs_do_not_read_default_or_unselected_targets(self):
        mappings = {}
        for name in ("request", "brief", "plan", "human", "agentic", "ledger"):
            old = self.root / preflight.DEFAULTS[name]
            new = self.root / "mapped" / old.name
            new.parent.mkdir(exist_ok=True)
            old.rename(new)
            mappings[name] = new.relative_to(self.root)
        self.assertEqual(self.check_audited(mappings)["exit_code"], 0)
        (self.root / "01-task/task-plan.md").write_text("Do not read this unselected default.\n")
        (self.root / "unselected.md").write_text("Synthetic private sentinel.\n")
        request = self.root / mappings["request"]
        request.write_text("# Request\n\n[Plan](task-plan.md#reviewer-profiles)\n[Other](../unselected.md)\n[Remote](https://example.invalid/no-request)\n")
        result = self.check_audited(mappings)
        self.assertEqual(result["exit_code"], 2)
        self.assertFalse(result["findings"])
        self.assertTrue(result["unsupported"])

    def test_selected_duplicate_anchors_and_unsupported_reference_syntax(self):
        request = self.root / "01-task/request.md"
        request.write_text("# Request\n\n## Repeated\n\nOne.\n\n## Repeated\n\nTwo.\n")
        self.set_section("brief", "Intended Outcome", "[Request](request.md#repeated-1)")
        self.assertEqual(self.check_audited()["exit_code"], 0)
        self.set_section("brief", "Intended Outcome", "[Request](request.md#repeated-2)")
        self.assertEqual(self.check_audited()["exit_code"], 1)
        self.set_section("brief", "Intended Outcome", "[Request][ref]\n\n[ref]: request.md#repeated")
        self.assertEqual(self.check_audited()["exit_code"], 2)

    def test_conditional_absence_and_explicit_missing_risk_are_not_equal(self):
        result = self.check_audited()
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(sum(i["state"] == "conditional_absent" for i in result["checked"]), 2)
        result = self.check_audited({"risk": "missing-risk.md"})
        self.assertEqual(result["exit_code"], 2)
        self.assertTrue(any(i["artifact"] == "risk" and i["state"] == "missing" for i in result["findings"]))

    def test_paired_groups_and_global_dependencies(self):
        documents.objective(self.root, "brief", "add", title="Second", content=BRIEF)
        documents.objective(self.root, "plan", "add", "O02", content=PLAN)
        specification = [{"title": "First", "objectives": ["O01"]}, {"title": "Second", "objectives": ["O02"]}]
        token = documents.group(self.root, "brief", "read")["record"]["version"]
        documents.group(self.root, "brief", "regroup", content=json.dumps(specification), expected_version=token)
        self.assertEqual(self.check_audited()["exit_code"], 1)
        token = documents.group(self.root, "plan", "read")["record"]["version"]
        documents.group(self.root, "plan", "regroup", content=json.dumps([{"id": "G01", "objectives": ["O01"]}, {"id": "G02", "objectives": ["O02"]}]), expected_version=token)
        self.assertEqual(self.check_audited()["exit_code"], 0)
        for identity, dependency in (("O01", "O02"), ("O02", "O01")):
            token = documents.objective(self.root, "brief", "read", identity, block="Dependencies")["record"]["version"]
            documents.objective(self.root, "brief", "update", identity, content="- " + dependency + "\n", block="Dependencies", expected_version=token)
        result = self.check_audited()
        self.assertEqual(result["exit_code"], 1)
        self.assertTrue(any("dependency_cycles" in str(i["reason"]) for i in result["findings"]))

    def test_request_malformed_and_pointer_anchor_are_detected_without_writes(self):
        records.set_pointer(self.root, "- **Phase:** Definition\n- **Focus:** [Plan](01-task/task-plan.md#missing)\n- **Next:** Review\n")
        self.assertEqual(self.check_audited()["exit_code"], 1)
        records.set_pointer(self.root, "- **Phase:** Definition\n- **Focus:** Fictional\n- **Next:** Review\n")
        request = self.root / "01-task/request.md"
        for content in ("# Other\n", "# Request\n\n```\n", "# Request\n\n<!-- hidden -->\n"):
            request.write_text(content)
            self.assertEqual(self.check_audited()["exit_code"], 1)

    def test_current_fields_mapping_and_recorded_status_are_structural_only(self):
        execution = self.root / "03-execution/execution-plan.md"
        execution.parent.mkdir()
        text = "# Execution Plan\n\n## Current Batch\n\n### B01 | Fictional\n\n- **Status:** Accepted, fictional label only\n- **Objectives:** O01\n\n#### E01 | Fictional\n\n- **Status:** Performed, fictional label only\n" + "".join(f"- **{key}:** {'O01' if key == 'Mapping' else 'Fictional'}\n" for key in ("Inputs", "Action", "Completion", "Evidence", "Mapping"))
        execution.write_text(text)
        result = self.check_audited()
        self.assertEqual(result["exit_code"], 0)
        self.assertIn("event truth and lifecycle", result["not_evaluated"])
        execution.write_text(text.replace("Objectives:** O01", "Objectives:** O99"))
        self.assertEqual(self.check_audited()["exit_code"], 1)
        execution.write_text(text.replace("- **Inputs:** Fictional\n", ""))
        self.assertEqual(self.check_audited()["exit_code"], 2)
        execution.write_text(text + "\n### B02 | Second current batch\n")
        self.assertEqual(self.check_audited()["exit_code"], 1)

    def test_review_identity_submission_and_flexible_original(self):
        workspace = self.root / "reviewer"
        workspace.mkdir()
        identity = {"Task": "fictional", "Role": "combined-execution-batch", "Scope": "B01", "Lineage": "reviewer-01", "Skill Revision": "synthetic"}
        records.initialize(workspace, "review", "- **Assignment:** Fictional\n- **Round:** B01-execution-r01\n- **Submitted Versions:** synthetic\n- **Focus:** Check\n- **Next:** Review\n", identity=identity)
        mapping = {"review": "reviewer/review-ledger.md"}
        self.assertEqual(self.check_audited(mapping, {"review_identity": identity, "review_submission": "synthetic"})["exit_code"], 0)
        self.assertEqual(self.check_audited(mapping, {"review_identity": {**identity, "Lineage": "reviewer-02"}})["exit_code"], 1)
        self.assertEqual(self.check_audited(mapping, {"review_submission": "different"})["exit_code"], 1)
        (self.root / "original.md").write_text("# Original\n\nAccepted, fictional unsupported prose.\n")
        result = self.check_audited({**mapping, "original": "original.md"})
        self.assertEqual(result["exit_code"], 2)
        self.assertTrue(any(i["artifact"] == "original" for i in result["unsupported"]))

    def test_digest_dispatch_witnesses_and_no_alias_guess(self):
        path = "human-decisions.md"
        checksum = digest((self.root / path).read_bytes())
        dispatch = {"gate": "Discovery Batch", "harness": "Codex", "model": "Sol", "effort": "max"}
        self.assertEqual(self.check_audited(witnesses={"artifacts": {path: checksum}, "dispatch": dispatch})["exit_code"], 0)
        self.assertEqual(self.check_audited(witnesses={"artifacts": {path: "0" * 64}})["exit_code"], 1)
        self.assertEqual(self.check_audited(witnesses={"dispatch": {**dispatch, "model": "gpt-6.1-sol"}})["exit_code"], 1)
        (self.root / "unselected.md").write_text("Synthetic sentinel.\n")
        result = self.check_audited(witnesses={"artifacts": {"unselected.md": "0" * 64}})
        self.assertEqual(result["exit_code"], 2)
        self.assertFalse(result["findings"])

    def test_invalid_witness_arguments_have_real_error_exit(self):
        for value in ([], {"artifacts": []}, {"dispatch": {"model": "Sol"}}, {"unknown": {}}):
            code, result = self.cli("task/check.py", "--witnesses", content=json.dumps(value))
            self.assertEqual(code, 1)
            self.assertEqual(result["status"], "error")
        code, result = self.cli("task/check.py", "--witnesses", content=json.dumps({"review_identity": {"Task": "fictional"}}))
        self.assertEqual((code, result["status"]), (2, "partial"))
        for mappings in ({"unknown": "missing.md"}, {"human": preflight.DEFAULTS["agentic"]}):
            with self.assertRaises(storage.RecordError):
                preflight.check(self.root, mappings)

    def test_unreadable_and_nonregular_selected_files_never_pass(self):
        with patch.object(storage, "load", side_effect=PermissionError):
            result = preflight.check(self.root)
        self.assertEqual(result["exit_code"], 1)
        self.assertTrue(all(i["state"] == "unreadable" for i in result["findings"]))
        target = self.root / "linked.md"
        target.symlink_to(self.root / "human-decisions.md")
        self.assertEqual(self.check_audited({"human": "linked.md"})["exit_code"], 1)


def actual_task_shape():
    root = ROOT / TASK
    before = {name: digest((root / path).read_bytes()) for name, path in preflight.DEFAULTS.items()}
    selection = profiles.read(root, "Execution Batch Acceptance", "Codex")["selection"]
    assert (selection["role"], selection["model"], selection["effort"], selection["source"]) == ("Batch", "Sol", "max", "default")
    AUDIT["allowed"], AUDIT["opened"] = {(root / p).resolve() for p in preflight.DEFAULTS.values()}, set()
    try:
        result = preflight.check(root)
    finally:
        AUDIT["allowed"] = None
    assert result["exit_code"] == 2 and result["status"] == "partial" and not result["findings"], result
    assert before == {name: digest((root / path).read_bytes()) for name, path in preflight.DEFAULTS.items()}
    return {"profile": selection, "preflight_status": result["status"], "preflight_exit": result["exit_code"],
            "findings": result["findings"], "unsupported": result["unsupported"],
            "opened_only_selected_files": True, "selected_input_hashes_unchanged": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", default="execution-checks-a01.json")
    args = parser.parse_args()
    destination = WORKSPACE / args.result
    assert destination.parent == WORKSPACE and not destination.exists()
    assert os.environ.get("PYTHONDONTWRITEBYTECODE") == "1"
    assert os.environ.get("NODE_DISABLE_COMPILE_CACHE") == "1"
    assert Path(os.environ["TMPDIR"]).resolve() == COMPANION.resolve()
    tempfile.tempdir = str(COMPANION)
    result = {"snapshot": SNAPSHOT, "governing": GOVERNING, "round": "B04-execution-r01",
              "runner_sha256": digest(Path(__file__).read_bytes()), "python": sys.version,
              "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(), "platform": sys.platform,
              "scope": "independent source and synthetic production verification, not empirical evaluation"}
    result["source_identity"] = source_identity()
    result["history_identity"] = history_identity()
    result["actual_task_shape"] = actual_task_shape()
    modules = ("test_decision_relationships", "test_profiles", "test_preflight", "test_record_cli", "test_record_filter")
    methods = ("test_document_cli.DocumentCliTests.test_profile_configuration_preserves_status_not_authority_or_strategic_bytes",
               "test_document_cli.DocumentCliTests.test_profile_changes_update_time_but_noop_and_invalid_updates_never_write",
               "test_document_cli.DocumentCliTests.test_profile_configuration_survives_actual_prettier_crlf_without_promoting_draft",
               "test_skill_integration.SkillIntegrationTests.test_operational_local_links_and_heading_fragments_resolve",
               "test_skill_integration.SkillIntegrationTests.test_compact_entrypoint_retains_routes_to_governing_owners",
               "test_skill_integration.SkillIntegrationTests.test_necessity_cues_reference_one_shared_test")
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite([loader.loadTestsFromName(name) for name in (*modules, *methods)])
    result["canonical_test_count"] = suite.countTestCases()
    for case in (RelationshipEdges, ProfileEdges, PreflightEdges):
        suite.addTests(loader.loadTestsFromTestCase(case))
    result["independent_edge_count"] = suite.countTestCases() - result["canonical_test_count"]
    output = io.StringIO()
    started = time.perf_counter()
    executed = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    result["tests"] = {"run": executed.testsRun, "duration_seconds": round(time.perf_counter() - started, 3),
                       "failures": [{"id": test.id(), "traceback": trace} for test, trace in executed.failures],
                       "errors": [{"id": test.id(), "traceback": trace} for test, trace in executed.errors],
                       "skipped": [{"id": test.id(), "reason": reason} for test, reason in executed.skipped],
                       "log": output.getvalue()}
    result["companion_remaining_paths"] = [str(p.relative_to(COMPANION)) for p in COMPANION.rglob("*")]
    result["status"] = "passed" if executed.wasSuccessful() else "failed"
    result["post_test_source_identity"] = source_identity()
    with destination.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({key: result[key] for key in ("status", "snapshot", "runner_sha256", "canonical_test_count", "independent_edge_count", "companion_remaining_paths")}, sort_keys=True))
    print(json.dumps({"run": executed.testsRun, "failures": len(executed.failures), "errors": len(executed.errors),
                      "skipped": len(executed.skipped), "duration_seconds": result["tests"]["duration_seconds"],
                      "result": str(destination.relative_to(ROOT)), "result_sha256": digest(destination.read_bytes())}, sort_keys=True))
    return 0 if executed.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
