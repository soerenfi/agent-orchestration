#!/usr/bin/env python3
"""Generate a fail-closed preflight report; never launch workloads or declare isolation PASS."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path

from inventory import write_new

ROOT = Path(__file__).resolve().parents[1]


def evaluate(inventory):
    blockers = []
    docker = inventory.get("docker", {})
    if not docker.get("daemon_accessible"):
        blockers.append("Docker daemon API unavailable; effective deployment and limits unverified")
    if not inventory.get("tools_present", {}).get("openshell"):
        blockers.append("OpenShell CLI not installed in the calling session")
    abi = inventory.get("landlock_query", {}).get("abi")
    if not isinstance(abi, int) or abi < 3:
        blockers.append("Landlock ABI >= 3 query unavailable or insufficient in collector session")
    blockers.extend([
        "Workstation identity, Windows WSL version and daemon deployment require host corroboration",
        "OpenShell workload runtime qualification has not been executed",
        "No disposable sandbox or pinned workload/supervisor/runtime image digests established",
        "CPU, RAM, disk, pids, time and log limits have not been enforced and behaviorally checked",
        "Live controlled network fixtures, host canaries and clean-reset runs have not been established",
        "Behavioral isolation driver is not implemented; this program performs preflight only",
    ])
    cases = json.loads((ROOT / "tests/isolation/cases.json").read_text())
    results = []
    for case in cases:
        results.append({**case, "status": "UNVERIFIED",
                        "observed": "Not exercised in an OpenShell workload; no enforcement claim.",
                        "evidence": "Inventory records preflight only; see blockers."})
    return {"schema_version": 1, "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "phase": 1, "scope": inventory.get("operator_scope_label", "unknown"),
            "decision": "BLOCKED", "phase2_recommendation": "DO NOT PROCEED",
            "unattended_allowed": False, "blockers": blockers, "tests": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    raw = Path(args.inventory).read_bytes()
    result = evaluate(json.loads(raw))
    result["inventory_sha256"] = hashlib.sha256(raw).hexdigest()
    result["policy_sha256"] = hashlib.sha256((ROOT / "sandbox/policy-v1.yaml").read_bytes()).hexdigest()
    write_new(args.output, result)
    print("BLOCKED: 7 required isolation boundaries UNVERIFIED. No workload launched.")
    raise SystemExit(2)


if __name__ == "__main__":
    main()
