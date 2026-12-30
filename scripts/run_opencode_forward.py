#!/usr/bin/env python3
"""Wait for the recorded sandbox, then keep its loopback SSH forward alive."""
import argparse
import json
import os
import subprocess
import sys
import time


def query(base, args):
    return subprocess.run(base + args, text=True, capture_output=True, timeout=10)


def wait_ready(base, sandbox, seconds=180, clock=time.monotonic, pause=time.sleep):
    deadline = clock() + seconds
    start_requested = False
    while clock() < deadline:
        status = query(base, ["status", "-o", "json"])
        if status.returncode:
            pause(2)
            continue
        result = query(base, ["sandbox", "get", sandbox, "-o", "json"])
        if result.returncode:
            raise RuntimeError("Sandbox unavailable; create it with the setup script first.")
        sandbox_state = json.loads(result.stdout)
        phase = sandbox_state.get("phase")
        main_failed = phase == "Error" and any(
            condition.get("reason") == "MainProcessFailed"
            for condition in sandbox_state.get("conditions", [])
        )
        if phase == "Ready":
            return
        if (phase in ("Stopped", "Completed") or main_failed) and not start_requested:
            started = query(base, ["sandbox", "start", sandbox])
            if started.returncode:
                raise RuntimeError("The recorded sandbox could not be started.")
            start_requested = True
        elif phase in ("Failed", "Error", "Deleted", "Suspended"):
            raise RuntimeError("Sandbox requires operator attention: " + str(phase))
        pause(2)
    raise RuntimeError("Gateway/sandbox did not become ready before the deadline.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway", required=True)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--sandbox", required=True)
    parser.add_argument("--port", required=True, type=int, choices=range(1024, 65536), metavar="PORT")
    parser.add_argument("--wait", type=int, default=180)
    args = parser.parse_args()
    base = ["/usr/bin/openshell", "--gateway", args.gateway, "--workspace", args.workspace]
    wait_ready(base, args.sandbox, args.wait)
    # OpenShell launches SSH in the foreground. systemd owns its whole process group.
    os.execv(base[0], base + ["forward", "start", "127.0.0.1:" + str(args.port), args.sandbox])


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
