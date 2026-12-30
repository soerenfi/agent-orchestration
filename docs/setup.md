# Set up and run the system

## Prerequisites

Use Ubuntu 24.04 on WSL 2, with systemd enabled in /etc/wsl.conf.
The current workstation uses WSL NAT networking and localhost forwarding.
Install NordVPN on Windows and your phone, sign in, enable Meshnet and allow
the phone to access the workstation. Installation and account pairing are
interactive; no credentials are stored in this repository.

The [inventory](reference/system-inventory.md) records the current machine.
[setup/manifest.json](../setup/manifest.json) selects installer versions.
The scripts use only Python's standard library.

## Install Docker, OpenShell and OpenCode

Run from the repository root in a normal WSL terminal:

```bash
python3 scripts/setup_workstation.py plan
python3 scripts/setup_workstation.py install-docker --apply
```

Establish normal Docker access for the intended user, then open a new shell.
Use Docker's official post-install procedure; do not change the restricted
agent session's permissions.

```bash
python3 scripts/setup_workstation.py install-openshell --apply
python3 scripts/setup_workstation.py create-sandbox --apply
python3 scripts/setup_workstation.py install-forward --apply
```

The OpenShell stage verifies its pinned Debian package before installation,
pins runtime images, enables the user gateway and enrolls local mTLS.
The OpenCode stage imports the local Ollama profile when missing, then creates
only a missing provider/sandbox. Existing differing
configuration is left for review. The installer targets a fresh setup; it
refuses to compete with the original working forwarding service.

Have Ollama serving at 127.0.0.1:11434 with the model named in
[opencode.json](../setup/opencode.json) before asking OpenCode to generate code.
Ollama, GPU drivers and model weights are installed separately. The model's
original import/download source is not recorded here.

## Start and use OpenCode

```bash
systemctl --user start openshell-gateway.service
openshell sandbox list
```

On this workstation, opencode-openshell.service starts with the gateway.
A new installation uses agent-infrastructure-opencode.service instead.
The existing sandbox retains its create-time native restart policy never;
the user service starts it when needed. New setups request always.

From Windows or WSL, open http://127.0.0.1:4097 and complete OpenCode pairing.
Gateway management remains at https://127.0.0.1:17670 with local mTLS.

## Phone access

Copy scripts/setup_meshnet_phone.ps1 to a trusted Windows directory.
In elevated PowerShell, substitute the actual workstation Meshnet IPv4:

```powershell
.\setup_meshnet_phone.ps1 -MeshnetAddress 100.64.0.10 -Distro Ubuntu-24.04
.\setup_meshnet_phone.ps1 -MeshnetAddress 100.64.0.10 -Distro Ubuntu-24.04 -Apply
```

The example IP is a placeholder. The first command previews. The second adds
a Meshnet-address-only portproxy/firewall route and named startup tasks.
Optionally pass -PhoneAddress with the phone's Meshnet IP to narrow the rule.
The default remote scope is Any, matching the inspected rule; other NordVPN
rules and peer permissions also affect access.

Open http://WORKSTATION-MESHNET-IP:4097 on the phone and pair the app.
Windows forwards to localhost, WSL forwards to its loopback SSH tunnel, and
OpenShell forwards into OpenCode. A Windows user-logon task starts WSL; a
separate SYSTEM boot task waits for Meshnet and refreshes the route.
Those new Windows tasks have not been installed on the current workstation.
The script refuses the original existing forwarding task to preserve it.

## Codex

The [architecture](architecture/overview.md) shows the next step: a separate
Codex container and a Codex provider backed by ChatGPT subscription sign-in.
Subscription access uses gateway-held credentials and sandbox placeholders.
Codex-to-OpenCode task dispatch will be connected after Codex starts.

## Boundaries

Keep model credentials, policy and the Docker socket outside workloads.
Do not mount this infrastructure checkout inside a sandbox. The application
policy is not a completed isolation qualification. Use supervised sessions;
automatic coding loops and publication remain outside the current task.

To stop only the application forward, stop its exact user-service name.
Never reset all Windows proxies, prune Docker globally or delete another
service's resources. Full workstation installation and reboot setup have not
been exercised on a fresh machine; existing setup scripts have preview and
basic validation coverage.
