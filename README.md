# Agent infrastructure — Phase 1

**BLOCKED.** This checkout contains a sanitized inventory, release pin, draft
policy, synthetic build, preflight checks and a qualification protocol.
OpenShell was not installed or launched. All seven sandbox acceptance cases
are **UNVERIFIED**. Do not proceed to local inference or unattended execution.

Read [the report](docs/reports/phase1.md), [threat model](docs/threat-model.md),
[compatibility record](docs/compatibility.md) and [handoff](.agent/handoff.md).
The original assignment is preserved in [docs/assignment.md](docs/assignment.md).
Only Phase 1 is in scope. This repository stays under host control and must
never be a workload mount. No third-party Python packages are required.

## Reproduce the completed checks

From this repository, using Python 3 in Linux/WSL:

```bash
python3 -m unittest discover -s tests/isolation -v
python3 scripts/inventory.py --scope restricted-session-repeat --output .state/inventory-repeat.json
python3 scripts/phase1_preflight.py --inventory .state/inventory-repeat.json --output .state/isolation-repeat.json
```

The final command deliberately exits **2** with seven UNVERIFIED cases.
These files are created exclusively; an existing output causes an error
instead of overwriting evidence. Use a fresh filename on subsequent runs.
The inventory is read-only apart from writing its requested output file.
It bounds each command's runtime/output and skips remote Docker endpoints.
It does not read credential stores or model weights.

To reproduce just the synthetic Python bytecode build in this session:

```bash
python3 sandbox/project/build.py --output .state/synthetic-build-repeat
cat .state/synthetic-build-repeat/result.json
```

Expected result: `{"sum_1_to_10": 55}`. The output directory must be new.
This is a smoke check of the future workload, **not** a sandbox isolation PASS.
The behavioral isolation driver is not implemented. The actual acceptance
cases and fixture requirements are in `tests/isolation/cases.json` and
[docs/test-protocol.md](docs/test-protocol.md).

## Resume from the actual workstation

Run these in **Windows PowerShell**, preserving the local original and
redacting identifying distro labels before sharing:

```powershell
wsl --version
wsl --list --verbose
```

In a normal terminal of the **intended WSL distribution**, run the collector
from the host-controlled copy of this repository:

```bash
python3 scripts/inventory.py --scope intended-wsl-host --output .state/host-inventory.json
docker context ls
docker context inspect
docker version
docker info --format 'server={{.ServerVersion}} os={{.OperatingSystem}} kernel={{.KernelVersion}} cgroup={{.CgroupVersion}} driver={{.CgroupDriver}}'
systemctl is-active docker
ps -C dockerd -o comm=
```

Inspect `DOCKER_CONTEXT` and `DOCKER_HOST` locally without sharing credentials.
`DOCKER_CONTEXT` takes precedence; an explicit `DOCKER_HOST` overrides the
stored current context when `DOCKER_CONTEXT` is unset. Correlate the socket
with a daemon in that distro or the Docker Desktop deployment. Neither socket
presence nor an installed Docker client proves a native WSL daemon exists.
Do not create resources until that location is known. Do not change socket
permissions, Docker groups, host protections, WSL configuration or services to
work around this session's restrictions.

GPU/model follow-up remains read-only: use the collector's GPU result and,
after verifying the intended local Ollama endpoint, `ollama list` and
`ollama show '<exact-name-from-list>'`. Record the server version, actual model
ID and quantization. A client version or directory name is insufficient. Do
not download models, start a server or begin inference in Phase 1.

## Candidate setup after blockers are resolved

Candidate: OpenShell **v0.1.14**, Linux x86_64. Release metadata and exact
digests are in `sandbox/openshell-release.json`. Review the current vendor
security/release information before installation. Use documented standalone
archives to stage tools under this repository instead of invoking an installer
that can start services. Example for the CLI only, **not executed here**:

```bash
mkdir -p .local/downloads .local/openshell-v0.1.14
curl --fail --location --proto '=https' --tlsv1.2 --max-time 60 --output .local/downloads/openshell.tar.gz https://github.com/ai-openshell/openshell/releases/download/v0.1.14/openshell-x86_64-unknown-linux-musl.tar.gz
python3 -c 'import hashlib,pathlib; p=pathlib.Path(".local/downloads/openshell.tar.gz"); expected="227cdf8cc2f02441002e8a4d5a85292acc2ee2dc83446233e6f14f57f64dbfbb"; actual=hashlib.sha256(p.read_bytes()).hexdigest(); print(actual); raise SystemExit(0 if actual == expected else 1)'
```

Stop on a digest mismatch. After a successful digest check, list the archive
and review member paths before extraction; reject absolute, traversal or
unexpected link entries. These are separate steps so a failed digest command
does not fall through to extraction:

```bash
tar --list --gzip --file .local/downloads/openshell.tar.gz
```

After reviewing members, extract only to the task directory and verify version:

```bash
tar --extract --gzip --file .local/downloads/openshell.tar.gz --directory .local/openshell-v0.1.14 --no-same-owner --no-same-permissions
.local/openshell-v0.1.14/openshell --version
```

Stage gateway/runtime/supervisor using their recorded digests if needed.
Trusted OCI image digests, gateway configuration, workload image, finite disk
quota and behavioral driver are still missing. The proposed policy in
`sandbox/policy-v1.yaml` has not been accepted by this OpenShell release or
tested with an image. It must not be used as proof of admission. There is
intentionally no launch command that skips the unresolved resource controls.
Follow [the qualification protocol](docs/test-protocol.md) to complete Phase 1.

## Teardown and rollback

This run started no gateway, sandbox, container, VM, mock endpoint, inference
server, service or unattended process. No installation rollback is required.
It did not inspect or stop pre-existing host services. The only disposable
build created by this run can be removed from the repository root:

```bash
python3 -c 'import shutil; shutil.rmtree(".state/synthetic-build-session")'
```

Retain the versioned sanitized reports. If the optional staging commands were
run later, inspect `.local/` and remove only those task-owned downloads/tools;
they do not install packages or create services. Future runtime teardown must
use exact task-owned resource IDs captured by the external supervisor. No
global Docker prune, broad deletion, daemon restart or distro reset.
