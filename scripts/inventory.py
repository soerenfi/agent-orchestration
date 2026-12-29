#!/usr/bin/env python3
"""Read-only, bounded inventory. Results describe the calling environment only."""
import argparse
import ctypes
import datetime as dt
import json
import os
from pathlib import Path
import platform
import re
import selectors
import shutil
import signal
import subprocess
import time


def sanitize(value):
    text = str(value)
    text = re.sub(r"/home/[^/\s\"']+", "/home/<user>", text)
    text = re.sub(r"/mnt/[a-zA-Z]/[^\s\"']*", "<windows-path>", text)
    text = re.sub(r"[A-Za-z]:\\[^\r\n\"']*", "<windows-path>", text)
    text = re.sub(r"(https?|ssh|tcp)://[^\s\"']+", r"\1://<redacted-endpoint>", text)
    # Restrict collection to known metadata; this is additional redaction,
    # not a general-purpose guarantee for arbitrary secret-bearing input.
    return text


def run(argv, seconds=8, cap=32768):
    started = time.monotonic()
    try:
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                start_new_session=True)
    except OSError as exc:
        return {"exit_code": None, "output": sanitize(exc), "bounded_stop": False}
    chunks = bytearray()
    stopped = False
    with selectors.DefaultSelector() as selector:
        selector.register(proc.stdout, selectors.EVENT_READ)
        while selector.get_map():
            remaining = seconds - (time.monotonic() - started)
            if remaining <= 0 or len(chunks) >= cap:
                stopped = True
                break
            for key, _ in selector.select(min(remaining, 0.1)):
                block = os.read(key.fileobj.fileno(), min(4096, cap - len(chunks)))
                if block:
                    chunks.extend(block)
                else:
                    selector.unregister(key.fileobj)
    if not stopped:
        try:
            proc.wait(timeout=max(0.01, seconds - (time.monotonic() - started)))
        except subprocess.TimeoutExpired:
            stopped = True
    if stopped:
        try:
            # Also stop descendants that inherited the output pipe.
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    proc.wait()
    proc.stdout.close()
    return {"exit_code": proc.returncode,
            "output": sanitize(chunks.decode("utf-8", errors="replace").replace("\x00", "")),
            "bounded_stop": stopped}


def read(path):
    try:
        return {"value": sanitize(Path(path).read_text()[:32768].strip())}
    except OSError as exc:
        return {"error": sanitize(exc)}


def landlock_abi():
    if platform.system() != "Linux" or platform.machine() not in ("x86_64", "aarch64"):
        return {"abi": None, "note": "ABI syscall number not qualified for this architecture"}
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    ctypes.set_errno(0)
    result = libc.syscall(444, 0, 0, 1)  # query only; does not install a ruleset
    return {"abi": result if result >= 0 else None, "errno": ctypes.get_errno(),
            "scope": "collector process only; not runtime enforcement qualification"}


def docker_inventory():
    out = {"client": run(["docker", "--version"]),
           "contexts": run(["docker", "context", "ls", "--format", "{{.DockerEndpoint}} {{.Current}}"])}
    selected_context = os.environ.get("DOCKER_CONTEXT")
    explicit_host = os.environ.get("DOCKER_HOST")
    if selected_context:
        query = ["docker", "context", "inspect", selected_context,
                 "--format", "{{.Endpoints.docker.Host}}"]
        endpoint_result = run(query)
        endpoint = endpoint_result["output"].strip() if endpoint_result["exit_code"] == 0 else None
        origin = "DOCKER_CONTEXT (takes precedence over DOCKER_HOST)"
    elif explicit_host:
        endpoint = explicit_host
        endpoint_result = {"exit_code": 0, "output": sanitize(endpoint), "bounded_stop": False}
        origin = "DOCKER_HOST"
    else:
        endpoint_result = run(["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"])
        endpoint = endpoint_result["output"].strip() if endpoint_result["exit_code"] == 0 else None
        origin = "current Docker context"
    out.update(endpoint_source=origin, endpoint=endpoint_result)
    # No connection to an unqualified remote daemon or arbitrary SSH endpoint.
    if not endpoint or not endpoint.startswith("unix:///"):
        out.update(daemon_accessible=False,
                   daemon_note="No qualified local Unix socket; daemon queries skipped")
        return out
    out["version"] = run(["docker", "version", "--format",
                          'client={{.Client.Version}} server={{if .Server}}{{.Server.Version}}{{end}}'])
    out["daemon_accessible"] = out["version"]["exit_code"] == 0
    if out["daemon_accessible"]:
        out["info"] = run(["docker", "info", "--format",
            'server={{.ServerVersion}} os={{.OperatingSystem}} kernel={{.KernelVersion}} '
            'cgroup={{.CgroupVersion}} driver={{.CgroupDriver}} '
            'cpus={{.NCPU}} memory={{.MemTotal}} security={{json .SecurityOptions}}'])
    out["daemon_note"] = "Socket location does not prove daemon deployment; corroborate on workstation"
    return out


def collect(scope):
    stamp = dt.datetime.now(dt.timezone.utc).isoformat()
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        if key in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree"):
            memory[key + "_bytes"] = int(value.strip().split()[0]) * 1024
    disk = shutil.disk_usage(".")
    status = read("/proc/self/status")
    security = [line for line in status.get("value", "").splitlines()
                if line.startswith(("Seccomp:", "Seccomp_filters:", "NoNewPrivs:", "CapEff:"))]
    cgroups = {name: read("/sys/fs/cgroup/" + name) for name in
               ("cgroup.controllers", "cgroup.subtree_control", "memory.max", "memory.swap.max",
                "pids.max", "cpu.max")}
    tools = {name: bool(shutil.which(name)) for name in
             ("docker", "openshell", "openshell-gateway", "nvidia-smi", "ollama", "llama-server", "vllm")}
    return {
        "schema_version": 1, "collected_at": stamp, "operator_scope_label": scope,
        "scope_warning": "Observations apply only to this calling session; label is not proof of host access.",
        "kernel": run(["uname", "-sr"]), "os_release": read("/etc/os-release"),
        "pid1_comm": read("/proc/1/comm"), "self_cgroup": read("/proc/self/cgroup"),
        "session_security": security, "lsm": read("/sys/kernel/security/lsm"),
        "landlock_query": landlock_abi(), "logical_cpus_visible": os.cpu_count(),
        "memory": memory, "repository_filesystem_bytes": dict(zip(("total", "used", "free"), disk)),
        "cgroup_root_view": cgroups, "tools_present": tools, "docker": docker_inventory(),
        "docker_systemd": run(["systemctl", "is-active", "docker"]),
        "windows_wsl_version": run(["wsl.exe", "--version"]),
        # Distro names can identify the owner; collect just running/version columns later in PowerShell.
        "windows_wsl_list": {"note": "Run wsl --list --verbose in PowerShell; redact distro labels before sharing"},
        "gpu": run(["nvidia-smi", "--query-gpu=name,memory.total,memory.free,driver_version",
                    "--format=csv,noheader"]),
        "devices_visible": {name: Path(name).exists() for name in ("/dev/dxg", "/dev/nvidia0", "/dev/kvm")},
        "ollama_client": run(["ollama", "--version"]),
        "model_identity": {"status": "UNVERIFIED", "note":
            "No model API queried by collector and no weights or credential directories read. "
            "Client presence does not identify a running server, model or quantization."},
        "runtime_qualification": "UNVERIFIED",
    }


def write_new(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Refuse overwriting evidence, including a symlink to another destination.
    with path.open("x") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", default="restricted-session")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    write_new(args.output, collect(args.scope))
    print("Inventory saved; it does not qualify sandbox isolation.")


if __name__ == "__main__":
    main()
