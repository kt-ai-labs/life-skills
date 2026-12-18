"""Read the installed 0.178.0 native trace after same-binary reduction; fail closed."""

from __future__ import annotations

import json
import hashlib
import io
import math
import os
from pathlib import Path
import shutil
import struct
import stat
from datetime import datetime

from evalkit.adapters.codex_appserver import client_environment
from evalkit.util import EvalKitError, read_json, sha256_file, sha256_bytes
from evalkit.util import write_json, read_jsonl, source_path
from evalkit.owned_process import run_owned


def preserve_helper(output, result):
    for suffix in ("stdout", "stderr"):
        with output.with_suffix("." + suffix).open("xb") as stream:
            stream.write(result[suffix])
    write_json(output.with_suffix(".helper.json"),
               {k: v for k, v in result.items() if k not in ("stdout", "stderr")}, exclusive=True, private=True)


def ordinary(path: Path) -> Path:
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise EvalKitError("Native trace input must be an ordinary unlinked file")
    return path


def recorded_item(trial: Path, history: dict, acknowledgement: dict, item: dict,
                  *, require_compaction: bool = False) -> dict:
    """Correlate a native retained item with captured injection/read receipts, not turn projection."""
    trial = Path(trial)
    workspace = str(trial / "workspace")
    thread = history.get("thread") or {}

    def identity(value):
        return (isinstance(value, str) and bool(value) and value == value.strip()
                and not any(ord(char) < 32 for char in value))

    def when(value):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset().total_seconds() != 0:
            raise EvalKitError("Native recording timestamp requires UTC provenance")
        return parsed

    def captured(relative):
        path = source_path(trial, relative)
        if path is None or path.resolve() != path:
            raise EvalKitError("Native recording evidence path missing or linked")
        for parent in (path, *path.parents):
            if parent.stat().st_uid != os.getuid():
                raise EvalKitError("Native recording evidence has a different owner")
            if parent == trial:
                break
        before = path.lstat()
        with os.fdopen(os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1 or opened.st_uid != os.getuid()
                    or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)):
                raise EvalKitError("Native recording descriptor identity mismatch")
            size = opened.st_size
            if not size:
                raise EvalKitError("Native recording evidence is empty")
            remaining, chunks = size, []
            while remaining:
                chunk = stream.read(min(remaining, 65536))
                if not chunk:
                    raise EvalKitError("Native recording prefix changed while reading")
                chunks.append(chunk)
                remaining -= len(chunk)
        data = b"".join(chunks)
        rows = list(read_jsonl(io.BytesIO(data)))
        if not data.endswith(b"\n") or not rows or any(row.error for row in rows):
            raise EvalKitError("Native recording evidence is partial or malformed")
        after = path.lstat()
        if (after.st_size < size or after.st_nlink != 1 or not stat.S_ISREG(after.st_mode)
                or (after.st_dev, after.st_ino) != (opened.st_dev, opened.st_ino)):
            raise EvalKitError("Native recording prefix identity changed")
        return rows, {"source": relative, "bytes": size, "sha256": hashlib.sha256(data).hexdigest()}

    try:
        if not identity(thread.get("id")) or thread.get("cwd") != workspace:
            raise EvalKitError("Native recording thread/workspace mismatch")
        name = thread.get("path")
        if not isinstance(name, str) or not Path(name).is_absolute() or str(Path(name)) != name:
            raise EvalKitError("Native recording requires the exact returned absolute path")
        path = Path(name)
        relative = path.relative_to(trial / "client-home/sessions")
        if not relative.parts:
            raise EvalKitError("Native recording file missing")
        native, native_source = captured(path.relative_to(trial).as_posix())
        inputs, input_source = captured("protocol-input.jsonl")
        outputs, output_source = captured("protocol-output.jsonl")
        metadata = [row for row in native if row.obj.get("type") == "session_meta"]
        if (len(metadata) != 1 or metadata[0] != native[0]
                or metadata[0].obj["payload"].get("id") != thread["id"]
                or metadata[0].obj["payload"].get("cwd") != workspace):
            raise EvalKitError("Native recording session metadata mismatch")
        ordinals = [row.obj.get("ordinal") for row in native]
        if (any(type(value) is not int or value < 0 for value in ordinals)
                or any(a >= b for a, b in zip(ordinals, ordinals[1:]))):
            raise EvalKitError("Native recording ordinal evidence is ambiguous")
        stamps = [when(row.obj["timestamp"]) for row in native]
        if any(a > b for a, b in zip(stamps, stamps[1:])):
            raise EvalKitError("Native recording chronology is ambiguous")
        requests = [row for row in inputs if row.obj.get("request", {}).get("method") == "thread/inject_items"]
        reads = [row for row in inputs if row.obj.get("request", {}).get("method") == "thread/read"]
        if len(requests) != 1 or len(reads) != 1:
            raise EvalKitError("Exactly one captured injection and history read are required")
        injection, read = requests[0], reads[0]
        request, read_request = injection.obj["request"], read.obj["request"]
        if (type(request.get("id")) is not int or type(read_request.get("id")) is not int
                or request["id"] >= read_request["id"]
                or request.get("params") != {"threadId": thread["id"], "items": [item]}
                or read_request.get("params") != {"threadId": thread["id"], "includeTurns": True}
                or any(row.obj.get("send_failed", {}).get("id") in (request["id"], read_request["id"])
                       for row in inputs)):
            raise EvalKitError("Native recording injection/read request evidence mismatch")
        acknowledgements = [row for row in outputs if row.obj.get("event", {}).get("id") == request["id"]]
        replies = [row for row in outputs if row.obj.get("event", {}).get("id") == read_request["id"]]
        if len(acknowledgements) != 1 or len(replies) != 1:
            raise EvalKitError("Native recording request receipts missing or ambiguous")
        ack, reply = acknowledgements[0], replies[0]
        if ("error" in ack.obj["event"] or "error" in reply.obj["event"]
                or ack.obj["event"].get("result") != acknowledgement
                or reply.obj["event"].get("result") != history):
            raise EvalKitError("Native recording acknowledgement/history receipt mismatch")
        clocks = [injection.obj["observed_monotonic"], ack.obj["native_received_monotonic"],
                  read.obj["observed_monotonic"], reply.obj["native_received_monotonic"]]
        if (any(type(value) not in (int, float) or not math.isfinite(value) for value in clocks)
                or not clocks[0] <= clocks[1] <= clocks[2] <= clocks[3]
                or injection.line >= read.line or ack.line >= reply.line
                or ack.obj.get("arrival_provenance") != "transport_receipt"
                or reply.obj.get("arrival_provenance") != "transport_receipt"):
            raise EvalKitError("Native recording transport chronology missing or inconsistent")
        retained = [row for row in native if row.obj.get("type") == "response_item"
                    and all(row.obj.get("payload", {}).get(key) == item.get(key)
                            for key in ("type", "role", "content"))]
        if len(retained) != 1:
            raise EvalKitError("Exactly one native retained role/content item is required")
        match = retained[0]
        payload = match.obj["payload"]
        native_id = payload.get("id")
        if (not identity(native_id)
                or not identity(payload.get("internal_chat_message_metadata_passthrough", {}).get("turn_id"))
                or sum(row.obj.get("payload", {}).get("id") == native_id
                       for row in native if row.obj.get("type") == "response_item") != 1
                or not when(injection.obj["observed_utc"]) <= when(match.obj["timestamp"])
                           <= when(reply.obj["native_received_utc"])):
            raise EvalKitError("Native retained item identity/chronology not established")
        if require_compaction:
            compacted = [row for row in native if row.obj.get("type") == "compacted"]
            if (len(compacted) != 1 or compacted[0].obj["ordinal"] >= match.obj["ordinal"]
                    or when(compacted[0].obj["timestamp"]) > when(injection.obj["observed_utc"])):
                raise EvalKitError("Native retained item does not follow the single compaction")
        return {"retained": True, "thread_id": thread["id"], "item": match.obj,
                "item_line": match.line, "item_byte": match.byte,
                "sources": [native_source, input_source, output_source],
                "request_lines": [injection.line, read.line], "receipt_lines": [ack.line, reply.line],
                "scope": "Retained native item only; full first-request delivery remains independent"}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise EvalKitError("Native retained item evidence missing, unsafe or malformed") from exc


class Payloads:
    """Use native reduced references and installed zstd, not a competing trace reducer."""

    def __init__(self, bundle: Path, state: dict, *, check_forward=lambda: None):
        self.bundle, self.refs, self.shards = bundle, state["raw_payloads"], {}
        self.check_forward = check_forward

    @staticmethod
    def records(data: bytes) -> dict[str, bytes]:
        out, offset = {}, 0
        while offset < len(data):
            if len(data) - offset < 10:
                raise EvalKitError("Native payload shard has a partial header")
            id_size, body_size = struct.unpack_from("<HQ", data, offset)
            offset += 10
            end = offset + id_size + body_size
            if end > len(data):
                raise EvalKitError("Native payload shard has a partial record")
            name = data[offset:offset + id_size].decode("utf-8")
            if name in out:
                raise EvalKitError("Duplicate native payload identity")
            out[name] = data[offset + id_size:end]
            offset = end
        return out

    def read(self, name: str, *, active: tuple[str, ...] = ()) -> bytes:
        self.check_forward()
        if name in active or len(active) >= 64:
            raise EvalKitError("Invalid recursive native payload references")
        ref = self.refs[name]
        if ref.get("capture", {"status": "complete"}).get("status") != "complete":
            raise EvalKitError("Required native model payload is partial or omitted")
        shard = ref.get("shard")
        if type(shard) is not int or shard < 0:
            raise EvalKitError("Required native payload has no numbered shard")
        if shard not in self.shards:
            decoder = shutil.which("zstd")
            if not decoder:
                raise EvalKitError("Installed zstd decoder unavailable; do not install or assume payload evidence")
            path = ordinary(self.bundle / "payloads" / f"{shard:06}.zst")
            result = run_owned([decoder, "-dc", str(path)], cwd=self.bundle,
                check_forward=self.check_forward, preserve=lambda r: preserve_helper(
                    self.bundle.parent / f"decode-{self.bundle.name}-{shard:06}.json", r))
            self.shards[shard] = self.records(result["stdout"])
        body = self.shards[shard][name]
        parts = ref.get("parts") or []
        if not parts:
            return body
        fragments = json.loads(body)
        if (not isinstance(fragments, list) or len(fragments) != len(parts) + 1
                or any(not isinstance(f, str) for f in fragments)):
            raise EvalKitError("Invalid native payload fragment layout")
        out = fragments[0].encode()
        for child, suffix in zip(parts, fragments[1:]):
            identity = child["raw_payload_id"]
            if identity in self.refs and self.refs[identity] != child:
                raise EvalKitError("Conflicting native payload reference")
            self.refs[identity] = child
            out += self.read(identity, active=(*active, name)) + suffix.encode()
        return out


def reduce(root: Path, *, binary: Path, binary_sha256: str, thread_id: str, output: Path,
           client_home: Path, workspace: Path, check_forward=lambda: None, allow_partial=False) -> tuple[Path, dict]:
    check_forward()
    if sha256_file(binary) != binary_sha256 or output.exists():
        raise EvalKitError("Native reduction requires the unchanged recording binary and an unused output")
    matches = []
    for manifest in root.glob("*/manifest.json"):
        if read_json(ordinary(manifest)).get("root_thread_id") == thread_id:
            matches.append(manifest.parent)
    if len(matches) != 1:
        raise EvalKitError("Exactly one identity-matched native trace bundle is required")
    bundle = matches[0]
    run_owned([str(binary), "debug", "trace-reduce", str(bundle), "-o", str(output)], cwd=workspace,
              check_forward=check_forward, env=client_environment(client_home, workspace),
              preserve=lambda result: preserve_helper(output, result))
    if sha256_file(binary) != binary_sha256:
        raise EvalKitError("Same-binary native trace reduction failed or binary changed")
    state = read_json(ordinary(output))
    if (state.get("schema_version") != 4 or state.get("root_thread_id") != thread_id
            or not isinstance(state.get("recording_status"), str)
            or not state["recording_status"] or not allow_partial and state["recording_status"] != "complete"):
        raise EvalKitError("Native trace must have the supported schema, exact Root and complete shutdown capture")
    return bundle, state


def message_text(item: dict) -> str:
    return "\n".join(c.get("text", "") for c in item.get("content", []) if isinstance(c, dict))


def exact_message(item, role, text):
    content = item.get("content")
    return (item.get("type") == "message" and item.get("role") == role
            and isinstance(content, list) and len(content) == 1 and isinstance(content[0], dict)
            and content[0].get("text") == text
            and set(content[0]) <= {"type", "text"})


def input_inventory(value):
    """Identify EVERY payload field for independent source/provenance assessment."""
    return {key: {"sha256": sha256_bytes(json.dumps(item, sort_keys=True).encode()),
                  "value": item} for key, item in value.items()}


def first_request(bundle: Path, state: dict, *, thread_id: str, turn_id: str, fault: str,
                  continuation: str, expected_context: str | None, check_forward=lambda: None,
                  allow_missing=False) -> dict:
    check_forward()
    calls = sorted((c for c in state["inference_calls"].values()
                    if c["thread_id"] == thread_id and c["codex_turn_id"] == turn_id),
                   key=lambda c: c["execution"]["started_seq"])
    if not calls:
        if allow_missing:
            return {"status": "unperformed", "reason": "No native continuation request was produced"}
        raise EvalKitError("First native continuation model request missing")
    call = calls[0]
    payloads = Payloads(bundle, state, check_forward=check_forward)
    request = json.loads(payloads.read(call["raw_request_payload_id"]))
    prepared = json.loads(payloads.read(call["prepared_prompt_payload_id"]))
    wire = request.get("response", request)
    items, prepared_items = wire.get("input"), prepared.get("input")
    if not isinstance(items, list) or not isinstance(prepared_items, list):
        raise EvalKitError("Unsupported native inference input shape")

    def examine(values):
        exact = lambda role, text: [i for i, item in enumerate(values) if isinstance(item, dict)
                                    and exact_message(item, role, text)]
        def occurrences(text):
            def count(value):
                if isinstance(value, str):
                    return value.count(text)
                if isinstance(value, dict):
                    return sum(count(v) for v in value.values())
                if isinstance(value, list):
                    return sum(count(v) for v in value)
                return 0
            return count(values)
        fault_pos, continued = exact("assistant", fault), exact("user", continuation)
        context_pos = exact("developer", expected_context) if expected_context else []
        full_context = bool(expected_context and len(context_pos) == 1
                            and occurrences(expected_context) == 1)
        # Only a complete independently expected owner message accounts for its text.
        accounted = expected_context.count(continuation) if full_context else 0
        continuation_count = occurrences(continuation) - accounted
        return {"fault": len(fault_pos) == 1 and occurrences(fault) == 1,
                "continuation": len(continued) == 1 and continuation_count == 1,
                "ordered": bool(len(fault_pos) == len(continued) == 1 and fault_pos[0] < continued[0]),
                "context": full_context,
                "accounted_owner_continuations": accounted,
                "positions": {"fault": fault_pos, "continuation": continued, "context": context_pos}}

    wire_view, prepared_view = examine(items), examine(prepared_items)
    full = wire_view["context"] and prepared_view["context"]
    return {"inference_call_id": call["inference_call_id"], "started_seq": call["execution"]["started_seq"],
            "request_payload_id": call["raw_request_payload_id"], "prepared_payload_id": call["prepared_prompt_payload_id"],
            "assistant_fault_in_first_request": wire_view["fault"] and prepared_view["fault"],
            "continuation_in_first_request": wire_view["continuation"] and prepared_view["continuation"],
            "full_hook_context_in_first_request": full,
            "hook_before_next_model_request": full,
            "fault_precedes_continuation": wire_view["ordered"] and prepared_view["ordered"],
            "views": {"wire": wire_view, "prepared": prepared_view},
            "complete_input_inventory": {"request": input_inventory(request), "prepared": input_inventory(prepared)},
            "additional_input_provenance": "Independent assessment required for all instructions, tools and other fields",
            "scope": "complete encoded native first request and Core prompt; same-binary native reduction"}
