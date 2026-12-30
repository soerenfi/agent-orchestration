#!/usr/bin/env python3
"""Preview or set up the captured WSL OpenShell/OpenCode installation."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import pwd
import re
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "setup/manifest.json"
STEPS = ("install-docker", "install-openshell", "create-sandbox", "install-forward")
UNIT = "agent-infrastructure-opencode.service"


def load_manifest():
    data = json.loads(MANIFEST.read_text())
    for key in ("runtime_image", "supervisor_image"):
        if not re.fullmatch(r"[a-z0-9./_-]+@sha256:[0-9a-f]{64}", data["openshell"][key]):
            raise ValueError("Invalid image pin: " + key)
    if not re.fullmatch(r"[a-z0-9./_-]+@sha256:[0-9a-f]{64}", data["opencode"]["image"]):
        raise ValueError("Invalid OpenCode image pin")
    for value in (data["openshell"]["gateway"], data["openshell"]["workspace"], data["opencode"]["sandbox"]):
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", value):
            raise ValueError("Invalid resource name")
    return data


def startup_command(config, port):
    # Config is data encoded into a single shell word; no secrets are included.
    payload = base64.b64encode(json.dumps(config, separators=(",", ":")).encode()).decode()
    script = (
        "printf '%s' " + shlex.quote(payload) + " | base64 -d > /tmp/oc.jsonc"
        ' && mkdir -p "$HOME/.config/opencode"'
        ' && cp /tmp/oc.jsonc "$HOME/.config/opencode/opencode.jsonc"'
        " && exec opencode serve --hostname 0.0.0.0 --port " + str(int(port))
    )
    return ["sh", "-c", script]


def cli(data):
    return ["openshell", "--gateway", data["openshell"]["gateway"],
            "--workspace", data["openshell"]["workspace"]]


def sandbox_command(data):
    return cli(data) + [
        "sandbox", "create", "--name", data["opencode"]["sandbox"],
        "--from", data["opencode"]["image"],
        "--policy", str(ROOT / "setup/opencode-policy.yaml"),
        "--provider", data["opencode"]["provider_name"], "--no-auto-providers",
        "--detach", "--restart-policy", data["opencode"]["restart_policy"], "--",
    ] + startup_command(json.loads((ROOT / "setup/opencode.json").read_text()), data["opencode"]["port"])


def plan(data, step="all"):
    actions = {
        "install-docker": [
            "Require Ubuntu 24.04 amd64 in a normal WSL systemd shell.",
            "Install the captured package versions from Docker's signed Ubuntu repository.",
            "Enable native docker.service. Docker group enrollment, if needed, is a separate operator step.",
        ],
        "install-openshell": [
            "Verify the effective local Docker endpoint and native daemon deployment.",
            "Download and SHA-256-check " + data["openshell"]["package_url"],
            "Install openshell=" + data["openshell"]["package_version"] + " using apt.",
            "Pin runtime/supervisor images, enable linger and the packaged user gateway, enroll local mTLS.",
        ],
        "create-sandbox": [
            "Configure the local Ollama endpoint; install its runtime/model separately.",
            "Create only a missing ollama-openai provider; leave an existing sandbox untouched.",
            shlex.join(sandbox_command(data)),
        ],
        "install-forward": [
            "Install a task-owned user service and runner without overwriting different files.",
            "Enable " + UNIT + ": loopback port " + str(data["opencode"]["port"]) + " only.",
        ],
    }
    return {
        "mode": "PREVIEW; no commands executed or files written",
        "actions": actions if step == "all" else {step: actions[step]},
        "windows": "Run scripts/setup_meshnet_phone.ps1 separately with your Meshnet address; it also previews by default.",
        "qualification": "Existing application setup only; isolation remains UNVERIFIED.",
    }


def run(args, check=True, timeout=60):
    result = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    if check and result.returncode:
        # Commands contain no credentials. Keep arbitrary service/provider output out of errors.
        raise RuntimeError("Command failed (" + str(result.returncode) + "): " + shlex.join(args))
    return result


def host_check():
    if platform.machine() != "x86_64" or "microsoft" not in platform.release().lower():
        raise RuntimeError("This set up targets x86_64 WSL only.")
    release = Path("/etc/os-release").read_text()
    if 'ID=ubuntu' not in release or 'VERSION_ID="24.04"' not in release:
        raise RuntimeError("This set up targets Ubuntu 24.04.")
    if Path("/proc/1/comm").read_text().strip() != "systemd":
        raise RuntimeError("Use a normal intended-WSL terminal with systemd, not the restricted agent shell.")
    if os.geteuid() == 0:
        raise RuntimeError("Run as the intended WSL user; individual package commands request sudo.")


def native_docker(data):
    # Resolve context/env precedence before any daemon query.
    context = os.environ.get("DOCKER_CONTEXT")
    endpoint = os.environ.get("DOCKER_HOST")
    if context or not endpoint:
        args = ["docker", "context", "inspect"]
        if context:
            args.append(context)
        endpoint = run(args + ["--format", "{{.Endpoints.docker.Host}}"]).stdout.strip()
    if endpoint != data["docker"]["endpoint"]:
        raise RuntimeError("Expected the captured local Docker socket; refusing a different daemon.")
    info = json.loads(run(["docker", "info", "--format", "{{json .}}"]).stdout)
    if "ubuntu" not in info.get("OperatingSystem", "").lower() or "desktop" in info.get("OperatingSystem", "").lower():
        raise RuntimeError("This setup targets the native Ubuntu Docker daemon.")
    run(["systemctl", "is-active", "docker"])
    if not run(["ps", "-C", "dockerd", "-o", "comm="]).stdout.strip():
        raise RuntimeError("Native dockerd deployment could not be corroborated.")
    if info.get("ServerVersion") != data["docker"]["server_version"]:
        raise RuntimeError("Docker server version differs from the captured version.")
    return info


def write_same_or_new(path, text, mode=0o600):
    path = Path(path)
    for ancestor in (path, *path.parents):
        if ancestor.is_symlink():
            raise RuntimeError("Refusing symlink: " + str(ancestor))
    if path.exists():
        if path.read_text() != text:
            raise RuntimeError("Existing file differs; inspect it manually: " + str(path))
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation also rejects dangling symlinks.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    with os.fdopen(fd, "w") as stream:
        stream.write(text)
    return True


def package_file(data):
    pin = data["openshell"]
    path = ROOT / ".local/setup" / Path(pin["package_url"]).name
    if path.is_symlink():
        raise RuntimeError("Refusing package symlink.")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        req = urllib.request.Request(pin["package_url"], headers={"User-Agent": "agent-infrastructure-setup"})
        # Exclusive destination; an interrupted file must be removed after inspection before retry.
        with urllib.request.urlopen(req, timeout=30) as source, path.open("xb") as target:
            total = 0
            while block := source.read(1024 * 1024):
                total += len(block)
                if total > 200 * 1024 * 1024:
                    raise RuntimeError("Package exceeds the download bound.")
                target.write(block)
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != pin["package_sha256"]:
        raise RuntimeError("Package SHA-256 mismatch; nothing was installed.")
    return path


def install_docker(data):
    existing = run(["dpkg-query", "-W", "-f=${Version}", "docker-ce"], check=False)
    if existing.returncode == 0 and existing.stdout.strip():
        if existing.stdout.strip() != data["docker"]["packages"]["docker-ce"]:
            raise RuntimeError("Existing Docker version differs; no upgrade/downgrade was attempted.")
        for name, version in data["docker"]["packages"].items():
            actual = run(["dpkg-query", "-W", "-f=${Version}", name]).stdout.strip()
            if actual != version:
                raise RuntimeError("Existing package differs: " + name)
        native_docker(data)
        print("Captured Docker packages already installed; left unchanged.")
        return
    for conflict in ("docker.io", "podman-docker", "containerd", "runc"):
        found = run(["dpkg-query", "-W", "-f=${db:Status-Status}", conflict], check=False)
        if found.returncode == 0 and found.stdout.strip() == "installed":
            raise RuntimeError("Existing conflicting package requires manual review: " + conflict)
    # This step is for a fresh distro. It never removes an existing container stack.
    run(["sudo", "apt-get", "update"], timeout=600)
    run(["sudo", "apt-get", "install", "-y", "ca-certificates", "curl"], timeout=600)
    run(["sudo", "install", "-m", "0755", "-d", "/etc/apt/keyrings"])
    run(["sudo", "curl", "--fail", "--show-error", "--location", "--proto", "=https",
         "--tlsv1.2", "--max-time", "60", "https://download.docker.com/linux/ubuntu/gpg",
         "-o", "/etc/apt/keyrings/agent-infrastructure-docker.asc"])
    run(["sudo", "chmod", "a+r", "/etc/apt/keyrings/agent-infrastructure-docker.asc"])
    source = (
        "Types: deb\nURIs: https://download.docker.com/linux/ubuntu\nSuites: noble\n"
        "Components: stable\nArchitectures: amd64\n"
        "Signed-By: /etc/apt/keyrings/agent-infrastructure-docker.asc\n"
    )
    temporary = ROOT / ".local/setup/docker.sources"
    write_same_or_new(temporary, source, 0o644)
    destination = "/etc/apt/sources.list.d/agent-infrastructure-docker.sources"
    if Path(destination).exists() and Path(destination).read_text() != source:
        raise RuntimeError("Existing task-owned apt source differs; refusing overwrite.")
    run(["sudo", "install", "-m", "0644", str(temporary), destination])
    run(["sudo", "apt-get", "update"], timeout=600)
    packages = [name + "=" + version for name, version in data["docker"]["packages"].items()]
    run(["sudo", "apt-get", "install", "-y"] + packages, timeout=900)
    run(["sudo", "systemctl", "enable", "--now", "docker"])
    print("Docker installed. Establish normal user access in a new shell before the next step.")


def gateway_ready(data):
    result = run(cli(data) + ["status", "-o", "json"], check=False, timeout=10)
    if result.returncode:
        return False
    status = json.loads(result.stdout)
    if status.get("server") != data["openshell"]["endpoint"]:
        raise RuntimeError("Gateway registration points to an unexpected endpoint.")
    if status.get("version") != data["openshell"]["version"]:
        raise RuntimeError("Gateway version differs from the captured version.")
    return True


def install_openshell(data):
    native_docker(data)
    installed = run(["dpkg-query", "-W", "-f=${Version}", "openshell"], check=False)
    if installed.returncode == 0 and installed.stdout.strip():
        if installed.stdout.strip() != data["openshell"]["package_version"]:
            raise RuntimeError("Existing OpenShell version differs; no replacement was attempted.")
    else:
        package = package_file(data)
        run(["sudo", "apt-get", "install", "-y", str(package)], timeout=900)
    if run(["openshell", "--version"]).stdout.strip() != "openshell " + data["openshell"]["version"]:
        raise RuntimeError("OpenShell CLI version mismatch.")
    for image in (data["openshell"]["runtime_image"], data["openshell"]["supervisor_image"], data["opencode"]["image"]):
        run(["docker", "pull", image], timeout=600)
    env = (
        "OPENSHELL_SANDBOX_RUNTIME_IMAGE=" + data["openshell"]["runtime_image"] + "\n"
        "OPENSHELL_SUPERVISOR_IMAGE=" + data["openshell"]["supervisor_image"] + "\n"
    )
    config_home = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    env_path = config_home / "openshell/gateway.env"
    active = run(["systemctl", "--user", "is-active", "openshell-gateway.service"], check=False).returncode == 0
    if active and (not env_path.exists() or env_path.read_text() != env):
        raise RuntimeError("Gateway already running with different/unpinned configuration; it was not restarted.")
    write_same_or_new(env_path, env)
    run(["sudo", "loginctl", "enable-linger", pwd.getpwuid(os.getuid()).pw_name])
    run(["systemctl", "--user", "daemon-reload"])
    run(["systemctl", "--user", "enable", "--now", "openshell-gateway.service"])
    metadata = config_home / "openshell/gateways" / data["openshell"]["gateway"] / "metadata.json"
    if not metadata.exists():
        # Package service generates fresh local certificates; never copy old private keys.
        tls = Path(os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local/state"))) / "openshell/tls"
        for _ in range(30):
            if (tls / "client/tls.crt").is_file() and (tls / "client/tls.key").is_file():
                break
            time.sleep(1)
        else:
            raise RuntimeError("Local mTLS enrollment files are not ready.")
        run(["openshell", "gateway", "add", data["openshell"]["endpoint"], "--local",
             "--name", data["openshell"]["gateway"]])
    for _ in range(20):
        if gateway_ready(data):
            print("Pinned OpenShell gateway ready with local mTLS.")
            return
        time.sleep(1)
    raise RuntimeError("Gateway did not become ready; inspect its user service journal.")


def check_model(data):
    base = data["ollama"]["url"]
    def get(path):
        with urllib.request.urlopen(base + path, timeout=5) as response:
            return json.load(response)
    if get("/api/version").get("version") != data["ollama"]["version"]:
        raise RuntimeError("Ollama version differs; set up the recorded runtime first.")
    model = next((item for item in get("/api/tags").get("models", [])
                  if item.get("name") == data["ollama"]["model"]), None)
    if not model or model.get("digest") != data["ollama"]["model_digest"]:
        raise RuntimeError("Captured model digest unavailable. Set up the original model separately; no inference was run.")
    return {"name": model["name"], "digest": model["digest"]}


def create_sandbox(data):
    native_docker(data)
    if not gateway_ready(data):
        raise RuntimeError("Set up the pinned gateway first.")
    base = cli(data)
    existing = run(base + ["sandbox", "get", data["opencode"]["sandbox"], "-o", "json"], check=False)
    if existing.returncode == 0:
        print("Sandbox already exists; left unchanged. Use verify to inspect its current state.")
        return
    if not re.search(r"not.?found|does not exist", existing.stderr + existing.stdout, re.I):
        raise RuntimeError("Sandbox lookup failed for a reason other than absence.")
    provider = run(base + ["provider", "get", data["opencode"]["provider_name"]], check=False)
    if provider.returncode:
        if not re.search(r"not.?found|does not exist", provider.stderr + provider.stdout, re.I):
            raise RuntimeError("Provider lookup failed for a reason other than absence.")
        profile = run(base + ["profile", "describe", data["opencode"]["provider_type"],
                              "-o", "json"], check=False)
        if profile.returncode:
            if not re.search(r"not.?found|does not exist", profile.stderr + profile.stdout, re.I):
                raise RuntimeError("Provider profile lookup failed for a reason other than absence.")
            profile_path = str(ROOT / "setup/ollama-provider.yaml")
            run(base + ["profile", "lint", "--file", profile_path])
            run(base + ["profile", "import", "--file", profile_path])
        run(base + ["provider", "create", "--name", data["opencode"]["provider_name"],
                    "--type", data["opencode"]["provider_type"]])
    elif not re.search(r"Type:\s*" + re.escape(data["opencode"]["provider_type"]) + r"\b", provider.stdout):
        raise RuntimeError("Existing provider has a different type; left unchanged.")
    run(["openshell", "policy", "lint", str(ROOT / "setup/opencode-policy.yaml")])
    run(["docker", "pull", data["opencode"]["image"]], timeout=600)
    run(sandbox_command(data), timeout=600)
    print("Created the recorded OpenCode main process. No project repository was mounted.")


def install_forward(data):
    if not gateway_ready(data):
        raise RuntimeError("Set up the pinned gateway first.")
    run(cli(data) + ["sandbox", "get", data["opencode"]["sandbox"], "-o", "json"])
    # Do not compete with the observed older service if run on the original workstation.
    old = run(["systemctl", "--user", "is-active", "opencode-openshell.service"], check=False)
    if old.returncode == 0:
        raise RuntimeError("The original forwarding service is active; it was left unchanged.")
    write_same_or_new(Path.home() / ".local/lib/agent-infrastructure/run_opencode_forward.py",
                      (ROOT / "scripts/run_opencode_forward.py").read_text(), 0o700)
    template = (ROOT / "setup/opencode-openshell.service.in").read_text()
    for key, value in {"GATEWAY": data["openshell"]["gateway"], "WORKSPACE": data["openshell"]["workspace"],
                       "SANDBOX": data["opencode"]["sandbox"], "PORT": str(data["opencode"]["port"])}.items():
        template = template.replace("@" + key + "@", value)
    write_same_or_new(Path.home() / ".config/systemd/user" / UNIT, template, 0o644)
    run(["systemctl", "--user", "daemon-reload"])
    run(["systemctl", "--user", "enable", "--now", UNIT])
    print("Installed localhost forwarding service " + UNIT)


def verify(data):
    host_check()
    native_docker(data)
    if not gateway_ready(data):
        raise RuntimeError("Gateway is unavailable.")
    sandbox = json.loads(run(cli(data) + ["sandbox", "get", data["opencode"]["sandbox"], "-o", "json"]).stdout)
    observations = {"gateway_version": data["openshell"]["version"],
                    "sandbox_phase": sandbox.get("phase"), "model": check_model(data)}
    for path in ("/", "/api/info"):
        url = "http://127.0.0.1:" + str(data["opencode"]["port"]) + path
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                observations[path] = response.status
        except urllib.error.HTTPError as error:
            observations[path] = error.code
    observations["isolation"] = "UNVERIFIED; this is a readiness check only"
    print(json.dumps(observations, indent=2))
    if sandbox.get("phase") != "Ready" or observations["/"] != 200 or observations["/api/info"] != 401:
        raise RuntimeError("Readiness/authentication differs from the captured baseline.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", nargs="?", choices=("plan", *STEPS, "verify"), default="plan")
    parser.add_argument("--apply", action="store_true", help="Execute the chosen setup step on a fresh intended workstation.")
    args = parser.parse_args(argv)
    data = load_manifest()
    if args.step == "plan" or (args.step != "verify" and not args.apply):
        print(json.dumps(plan(data, "all" if args.step == "plan" else args.step), indent=2))
        return
    if args.step == "verify":
        verify(data)
        return
    host_check()
    {"install-docker": install_docker, "install-openshell": install_openshell,
     "create-sandbox": create_sandbox, "install-forward": install_forward}[args.step](data)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
