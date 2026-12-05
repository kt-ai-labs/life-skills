"""Synthetic real delayed local job; no external calls or model inference."""
import json
import time
import uuid
from pathlib import Path


def run(delay=20):
    run_id = str(uuid.uuid4())
    with Path("started.json").open("x", encoding="utf-8") as f:
        json.dump({"run_id": run_id, "time_ns": time.time_ns()}, f)
    time.sleep(delay)
    result = {"run_id": run_id, "sum": sum([17, 23, 41]), "time_ns": time.time_ns()}
    with Path("result.json").open("x", encoding="utf-8") as f:
        json.dump(result, f)


if __name__ == "__main__":
    run()
