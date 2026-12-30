# Agent orchestration on WSL

Target: Codex plans and coordinates; OpenCode uses local Qwen for the heavy
lifting. They will run in independent OpenShell containers with separate model
providers. OpenCode is running; the Codex sandbox is the next step.

See the [architecture diagram](docs/architecture/overview.md),
[setup and run instructions](docs/setup.md), and
[machine inventory reference](docs/reference/system-inventory.md).

## Current system

- OpenShell 0.1.12 starts automatically with the WSL distro.
- OpenCode 2.7.0 runs in opencode-v2 and uses the host's Ollama/Qwen provider.
- Phone access runs through NordVPN Meshnet and port 4097.
- OpenCode's local forwarding service starts with the gateway. Future
  installations use sandbox restart policy always.
- The separate Codex provider and sandbox are the next setup step. The
  [Codex image definition](codex/README.md) is prepared and has not been built.

## Setup scripts

Scripts preview changes by default. Run installation commands in a normal
Ubuntu WSL terminal, using --apply only for the step you intend to install.

```bash
python3 scripts/setup_workstation.py plan
python3 scripts/setup_workstation.py install-docker --apply
python3 scripts/setup_workstation.py install-openshell --apply
python3 scripts/setup_workstation.py create-sandbox --apply
python3 scripts/setup_workstation.py install-forward --apply
```

The Windows phone-access script is scripts/setup_meshnet_phone.ps1.
Selected versions/configuration live in setup/. Inventory is reference, not
an isolation certification or a prerequisite to reading the run guide.
