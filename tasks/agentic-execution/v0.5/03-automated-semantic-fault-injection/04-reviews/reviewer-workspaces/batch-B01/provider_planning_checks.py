"""Model-free observations of the submitted provider implementation, not O01 acceptance."""

from copy import deepcopy
import json
from pathlib import Path

from evalkit import config
from evalkit.util import EvalKitError


TASK = Path(__file__).resolve().parents[3]
PRIVATE = TASK / "private-evidence/reviewer-workspaces/batch-B01"
RUN = PRIVATE / "provider-checks-r01"
SECRET = "SYNTHETIC-SECRET"


def selected(mode, settings, case):
    home = RUN / case / mode
    home.mkdir(parents=True)
    raw = {"codex_home": str(home), "provider": {"id": "fictional"}}
    if mode == "direct":
        raw["provider"]["settings"] = settings
    else:
        lines = ["[unrelated]", 'private = "synthetic unrelated field"',
                 "[model_providers.fictional]"]
        lines.extend(f"{key} = {json.dumps(value)}" for key, value in settings.items())
        (home / "config.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return config._codex_import(raw, home)["provider"]["settings"]


def observe(mode, settings, case):
    try:
        result = selected(mode, settings, case)
    except Exception as exc:
        return {"accepted": False, "error_type": type(exc).__name__,
                "nonsecret": SECRET not in str(exc)}
    return {"accepted": True, "unchanged": result == settings}


def experiment(home):
    return {
        "schema": config.SCHEMA,
        "experiment": {"name": "synthetic-review", "scenario": "light-tool-library",
                       "output_root": str(home / "output")},
        "runtime": {"harness": "codex", "codex_home": str(home),
                    "provider": {"id": "fictional",
                                 "settings": {"base_url": "https://inference.example.invalid/v1"}}},
        "profiles": {"executor": {"model": "fictional-model", "effort": "high"},
                     "reviewer": {"model": "fictional-model", "effort": "max"}},
        "conditions": {"base": {"snapshot": {"type": "directory", "path": str(home)}}},
    }


def rejected(raw, base):
    try:
        config.validate(raw, base=base)
    except EvalKitError as exc:
        assert SECRET not in str(exc)
        return True
    return False


def main():
    RUN.mkdir()
    matrix = []
    groups = {
        "https_valid": (
            "https://inference.example.invalid/v1", "HTTPS://example.invalid",
            "https://localhost:8443", "https://127.0.0.1:8443", "https://[::1]:8443",
        ),
        "http_loopback_planned_positive": (
            "http://localhost", "http://LOCALHOST:8080/v1", "http://127.0.0.1",
            "http://127.12.34.56:8080/v1", "http://127.255.255.255", "http://[::1]:8080/v1",
        ),
        "http_planned_negative": (
            "http://inference.example.invalid", "http://10.0.0.1", "http://169.254.1.1",
            "http://0.0.0.0", "http://[::]", "http://[::ffff:127.0.0.1]",
            "http://[::1%25lo0]", "http://127.1", "http://2130706433",
            "http://localhost.", "http://localhost.example.invalid", "http://%6cocalhost",
        ),
        "https_authority_planned_negative": (
            "https://@example.invalid", "https://:@example.invalid",
            "https://example.invalid:not-a-port", "https://example.invalid:65536",
            " https://example.invalid", "https://example.invalid\\path",
            "https://[::1]example.invalid", "https://example.invalid?", "https://example.invalid#",
        ),
        "nonsecret_planned_negative": (
            f"https://user:{SECRET}@example.invalid", f"https://example.invalid?{SECRET}=value",
            f"https://example.invalid#{SECRET}", f"https://[{SECRET}]",
        ),
    }
    index = 0
    for group, endpoints in groups.items():
        for endpoint in endpoints:
            index += 1
            for mode in ("direct", "imported"):
                result = observe(mode, {"base_url": endpoint}, f"endpoint-{index:03}")
                matrix.append({"group": group, "mode": mode, "endpoint": endpoint, **result})
                if group == "https_valid":
                    assert result == {"accepted": True, "unchanged": True}
                if group in ("http_loopback_planned_positive", "http_planned_negative"):
                    assert result == {"accepted": False, "error_type": "EvalKitError", "nonsecret": True}

    valid = {"name": "Fictional", "wire_api": "responses", "requires_openai_auth": False,
             "supports_websockets": True, "request_max_retries": 0,
             "stream_max_retries": 1, "stream_idle_timeout_ms": 1000}
    invalid = (
        {"base_url": 1}, {"name": True}, {"wire_api": "chat"},
        {"request_max_retries": -1}, {"stream_max_retries": -1}, {"stream_idle_timeout_ms": -1},
        {"request_max_retries": True}, {"stream_max_retries": True}, {"stream_idle_timeout_ms": True},
        {"requires_openai_auth": "true"}, {"supports_websockets": "true"}, {"env_key": SECRET},
    )
    settings_checks = 0
    for mode in ("direct", "imported"):
        for number, settings in enumerate(({}, valid)):
            assert selected(mode, settings, f"valid-settings-{number}") == settings
            settings_checks += 1
        for number, settings in enumerate(invalid):
            result = observe(mode, settings, f"invalid-settings-{number}")
            assert result == {"accepted": False, "error_type": "EvalKitError", "nonsecret": True}
            settings_checks += 1

    home = RUN / "catalog-and-auth"
    home.mkdir()
    (home / "config.toml").write_text(
        'model_catalog_json = "catalog.json"\n[unrelated]\nprivate = "synthetic unrelated field"\n'
        '[model_providers.fictional]\nbase_url = "https://inference.example.invalid/v1"\n'
        '[model_providers.unselected]\nbase_url = "http://public.example.invalid"\n', encoding="utf-8")
    raw = experiment(home)
    raw["runtime"]["provider"].pop("settings")
    raw["runtime"]["catalog_from_codex"] = True
    imported = config.validate(raw, base=home)
    assert imported["catalog"] == str(home / "catalog.json")
    assert imported["runtime"]["provider"]["settings"] == {
        "base_url": "https://inference.example.invalid/v1"}
    assert "unselected" not in json.dumps(imported) and "unrelated" not in json.dumps(imported)
    explicit_catalog = deepcopy(raw)
    explicit_catalog["catalog"] = "explicit.json"
    assert rejected(explicit_catalog, home)
    invalid_catalog_flag = deepcopy(raw)
    invalid_catalog_flag["runtime"]["catalog_from_codex"] = "true"
    assert rejected(invalid_catalog_flag, home)
    missing_provider = deepcopy(raw)
    missing_provider["runtime"]["provider"]["id"] = "missing"
    assert rejected(missing_provider, home)
    for mode in ("direct", "imported"):
        auth = experiment(home)
        if mode == "direct":
            auth["runtime"]["provider"]["settings"]["requires_openai_auth"] = True
        else:
            auth["runtime"]["provider"].pop("settings")
            with (home / "config.toml").open("a", encoding="utf-8") as stream:
                stream.write('\n[model_providers.auth]\nbase_url = "https://inference.example.invalid"\n'
                             'requires_openai_auth = true\n')
            auth["runtime"]["provider"]["id"] = "auth"
        assert rejected(auth, home)
        auth["runtime"]["isolation"] = {"credentials": {"mode": "copy-file"}}
        result = config.validate(auth, base=home)
        assert result["runtime"]["isolation"]["credentials"]["source"] == str(home / "auth.json")
    no_endpoint = experiment(home)
    no_endpoint["runtime"]["provider"] = {"id": "openai", "settings": {}}
    assert config.validate(no_endpoint, base=home)["runtime"]["provider"]["settings"] == {}

    summary = {
        "scope": "Current submitted baseline only; not implemented O01 or native proof",
        "endpoint_observations": len(matrix), "preserved_setting_checks": settings_checks,
        "auth_catalog_selection_checks": 9,
        "baseline_loopback_http_rejections": sum(
            row["group"] == "http_loopback_planned_positive" and not row["accepted"] for row in matrix),
        "baseline_malformed_https_acceptances": sum(
            row["group"] == "https_authority_planned_negative" and row["accepted"] for row in matrix),
        "baseline_untyped_or_secret_parser_errors": sum(
            row["group"] == "nonsecret_planned_negative" and not row["accepted"]
            and (row["error_type"] != "EvalKitError" or not row["nonsecret"]) for row in matrix),
    }
    with (RUN / "results.json").open("x", encoding="utf-8") as stream:
        json.dump({"summary": summary, "endpoint_matrix": matrix}, stream, indent=2)
        stream.write("\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
