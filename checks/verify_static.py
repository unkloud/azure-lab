#!/usr/bin/env python3
"""Deterministic static checks for AutoLab repo artifacts."""
from __future__ import annotations
import json
import py_compile
import re
import sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
errors: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        errors.append(msg)


def main() -> int:
    # workflows parse and security properties
    wf_dir = ROOT / ".github" / "workflows"
    wfs = sorted(wf_dir.glob("*.yml")) + sorted(wf_dir.glob("*.yaml"))
    check(len(wfs) >= 2, "expected fabric-ci.yml and cost-report.yml")
    for wf in wfs:
        text = wf.read_text(encoding="utf-8")
        try:
            data = yaml.safe_load(text)
            check(isinstance(data, dict) and "jobs" in data, f"{wf.name}: invalid workflow")
        except Exception as exc:
            errors.append(f"{wf.name}: YAML parse error: {exc}")
        check("id-token: write" in text, f"{wf.name}: missing id-token: write")
        check("secrets." not in text, f"{wf.name}: workflow must not reference secrets")
        check("client-secret" not in text.lower(), f"{wf.name}: no client secret allowed")
    ci = (wf_dir / "fabric-ci.yml").read_text(encoding="utf-8") if (wf_dir / "fabric-ci.yml").exists() else ""
    check("azure/login@v2" in ci, "fabric-ci.yml must use azure/login@v2 OIDC")
    check("allow-no-subscriptions: true" in ci, "fabric-ci.yml must set allow-no-subscriptions: true")
    check("promote-test" in ci, "fabric-ci.yml must run labctl promote-test")
    check("verify cicd" in ci, "fabric-ci.yml must run labctl verify cicd")

    # parameter files: names only, no GUID hardcoding
    guid_re = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
    cfg_dir = ROOT / "fabric" / "autolab" / "config"
    cfgs = sorted(cfg_dir.glob("*.json"))
    check(len(cfgs) >= 2, "expected dev/test parameter files")
    for cfg in cfgs:
        try:
            data = json.loads(cfg.read_text())
            check(isinstance(data, dict) and data.get("workspace"), f"{cfg.name}: workspace name missing")
            check(not guid_re.search(cfg.read_text()), f"{cfg.name}: hardcoded GUID found")
        except Exception as exc:
            errors.append(f"{cfg.name}: invalid JSON: {exc}")

    # secret-like pattern scan over agent-authored files (not third-party sample data)
    scan_roots = [ROOT / "labctl", ROOT / "docs", ROOT / "notes", ROOT / "checks", ROOT / "fabric", ROOT / ".github" / "workflows"]
    patterns = [
        re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
        re.compile(r"(?i)(client_secret|clientsecret|password)\s*[:=]\s*[\"'][^\"']{8,}[\"']"),
    ]
    for root in scan_roots:
        files = [root] if root.is_file() else [p for p in root.rglob("*") if p.is_file()]
        for f in files:
            if f.suffix.lower() in {".png", ".jpg", ".pyc", ".parquet"}:
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for pat in patterns:
                for m in pat.finditer(text):
                    # allow obvious documentation placeholders like <...> or {env:...}
                    val = m.group(0)
                    if "<" in val or "{env:" in val or "example" in val.lower():
                        continue
                    errors.append(f"{f.relative_to(ROOT)}: secret-like pattern: {val[:80]}")

    # syntax compile labctl and checks
    for py in [ROOT / "labctl"] + list((ROOT / "checks").glob("*.py")):
        try:
            py_compile.compile(str(py), doraise=True)
        except Exception as exc:
            errors.append(f"{py.name}: compile error: {exc}")

    if errors:
        print(json.dumps({"status": "FAIL", "errors": errors}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps({"status": "PASS", "checks": ["workflows", "parameter_files", "no_secrets", "python_compile"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
