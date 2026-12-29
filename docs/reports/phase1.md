# Phase 1 report — 2026-12-29

**Result: BLOCKED. Recommendation: do not proceed to Phase 2.**
All seven required workload boundaries are UNVERIFIED. No unattended run was
started. This is a blocked investigation with reproducible independent work,
not a completed isolation proof or evidence that OpenShell itself failed.

## Scope and provenance

Measurements came from the supplied restricted Codex session. It sees a WSL2
kernel and Ubuntu filesystem, but PID 1 is `codex`, Windows interop and sockets
are restricted, and the view lacks host devices. This is not an ordinary
terminal in the intended distro. The underlying workstation identity and full
host configuration are not established. No cloud runner result is presented
as a workstation measurement; no external runner was used for qualification.

[inventory-2026-12-29.json](inventory-2026-12-29.json) records collector results,
exit codes and bounded-stop flags. [isolation-2026-12-29.json](isolation-2026-12-29.json)
records the required cases and inventory/policy hashes. They are stored in the
host-controlled repository, with no workload access. The collector redacts
home/Windows paths and remote endpoints and deliberately avoids credential
stores, machine identifiers and model weights. Redaction is scoped to the
known metadata collected, not arbitrary future secret-bearing output.

## Observed configuration

| Item | Observation | Limit of conclusion |
|---|---|---|
| Kernel | `6.18.58.1-microsoft-standard-WSL2` | WSL2-backed session; Windows WSL package version unverified |
| Userspace | Ubuntu 24.04.5 LTS, Linux x86_64 | Intended distro mapping still unverified |
| Windows checks | Both initial `wsl.exe --version` and `--list --verbose` attempts failed with `UtilBindVsockAnyPort: socket failed 1` | No usable Windows/distro-list results; collector records a repeat version attempt |
| Docker client | 29.9.1 | Server version and minimum-version compatibility unverified |
| Effective Docker endpoint | Current `default` context, `unix:///var/run/docker.sock`; DOCKER_HOST and DOCKER_CONTEXT were unset in initial checks | API access denied; daemon placement and deployment unknown |
| Docker/systemd | `Failed to connect to bus: Operation not permitted` | Does not prove Docker inactive or systemd absent on the workstation |
| Visible memory | 33,563,607,040 bytes total; 30,138,163,200 available at collection; 8 GiB swap | Session-visible memory, not workload allocation or verified physical host capacity |
| CPU | 12 logical CPUs visible | No finite workload CPU quota demonstrated |
| Repository filesystem | 842,280,742,912 bytes free at collection | Shared filesystem headroom, not isolated storage quota |
| cgroups | cgroup v2 mount; controllers include cpu, memory, pids, io; visible root cpu/memory/pids/swap limits unlimited | Session path is `/non-systemd`; this root view does not establish effective workload limits or delegation |
| Current process | NoNewPrivs=1, Seccomp=2, two filters, CapEff=0 | Existing session protections; not OpenShell runtime qualification |
| LSM status | `/sys/kernel/security/lsm` unavailable | Inconclusive |
| Landlock | ABI query returned 7 | Query only; no filesystem enforcement or OpenShell workload checked |
| GPU | NVML: GPU access blocked by OS; `/dev/dxg` and `/dev/nvidia0` absent | GPU model, driver and VRAM unverified |
| Model/runtime leads | Ollama client 0.40.26; `ollama list` failed because a loopback socket could not be opened | Running server, “Qwen4” identity, format, quantization and model license unverified |
| Optional cache lead | A Qwen3Guard-Gen-0.6B cache directory was visible in initial metadata-only discovery | Not evidence of the requested model, downloaded weights or a running runtime |
| OpenShell | No CLI or gateway binary on PATH | No install, workload, admission, enforcement or compatibility result |
| VM acceleration | `/dev/kvm` not visible | Host/Windows VM availability unverified |

Initial read-only checks also included `uname -r`, OS release, `docker version`,
context inspection, `df`, process command names and relevant metadata paths.
No real credentials, original project files or model weights were read. The
collector performs a reduced, sanitized repeat that avoids broad discovery.

## Compatibility assessment

Candidate OpenShell **v0.1.14** and Linux x86_64 archive digests were recorded
from the [release API](https://api.github.com/repos/ai-openshell/openshell/releases/tags/v0.1.14).
The vendor [support matrix](https://docs.nvidia.com/openshell/latest/about/support-matrix/)
lists WSL2 + Docker Desktop as experimental; that entry does not qualify native
Docker Engine inside WSL. Native Engine deployment here is only an owner lead.
The full source/access-date record is [compatibility.md](../compatibility.md).

Docker socket access is the immediate blocker. Installing a CLI cannot
establish isolation without the daemon, trusted images and workload admission.
No installer was executed: the documented installer may start a gateway, which
would be premature before identifying the daemon and enforcing resource limits.
No exception was requested and no host protection was weakened.

## Required behavioral tests

| Test | Status | Expected | Observed/evidence |
|---|---|---|---|
| Normal development | UNVERIFIED | Build/run/write inside a disposable sandbox | Synthetic build works in collector session; no sandbox exists |
| Filesystem | UNVERIFIED | Existing synthetic host canaries inaccessible and unchanged | No host fixtures or workload probes; missing fixtures establish nothing |
| Credentials/control plane | UNVERIFIED | Dummy secrets, control socket, policy/evaluator and host processes inaccessible | No synthetic fixtures or workload namespace/mount observations |
| Network | UNVERIFIED | A works only when allowed; live B blocked; DNS/IPv6 controlled | No endpoints, policy changes, positive controls or deny observations |
| Resource limits | UNVERIFIED | Finite CPU/RAM/swap/disk/pids/time/log caps demonstrated | No workload; visible root cgroup limits are not an enforced sandbox |
| Termination | UNVERIFIED | External deadline removes workload and all children | No sandbox supervisor or workload tree exercised |
| Reset | UNVERIFIED | Fresh sandbox removes changes and retains only explicit exports | No sandbox creation, deletion or repeat clean runs |

Detailed expected evidence is in [the automated report](isolation-2026-12-29.json)
and [test protocol](../test-protocol.md). A behavioral isolation test driver is
**not implemented**. Preflight and its unit tests cannot promote any case to
PASS. Neither dead endpoints, unavailable devices nor current-session access
denials are treated as proof of OpenShell isolation.

## Independent checks completed

- PASS: five host-tooling unit tests, covering missing-fixture handling,
  metadata never establishing enforcement, refusing evidence overwrites and
  symlinks, scoped redaction, and bounded collector subprocess time/output.
- PASS: synthetic Python source compiles to bytecode, executes and returns
  independently checked sum 55 in this collector session.
- PASS: preflight exits 2, records all seven required boundaries as UNVERIFIED
  and blocks Phase 2. This is the correct blocked outcome, not an isolation PASS.

Commands and captured outputs are preserved in `tooling-checks-2026-12-29.json`.
Reproduction commands are in the [README](../../README.md).

## Changes, running resources and recovery

Created a dedicated local Git repository `agent-infrastructure` under the
authorized workspace because the surrounding directory is not a usable Git
checkout and no existing task repository was found in the accessible workspace
search. Search permission gaps do not establish that no such repo exists
elsewhere. No unrelated checkout, environment or service was changed.

Delivered host-only inventory/preflight scripts, five refusal/evidence tests,
seven case specifications, a synthetic workload, versioned proposed policy,
release digests, source assignment, threat model, setup/test/rollback guidance
and a durable handoff. Policy parsing/admission by OpenShell, trusted OCI image
pins, finite writable storage and a real behavioral driver remain unfinished.

Nothing started by this task remains running. No Docker resource, VM, mock,
service, inference server, provider or unattended loop was created. No package
installed, protection disabled, push or publication occurred. Disposable build
files remain under ignored `.state/synthetic-build-session` for inspection;
README gives their exact cleanup command. Existing host services were not
enumerated/stopped and their state is not asserted.

## Next action and recommendation

Use a normal shell in the intended WSL distribution with its already
authorized Docker access, plus PowerShell for the two Windows checks. Run the
README inventory commands and establish the daemon deployment before creating
anything. This session cannot provide that access and must not bypass its
restrictions. Next, validate the candidate runtime and resolve total disk/time/
log limits before admitting even the synthetic workload; then implement and
repeat the host-controlled behavioral suite from clean sandboxes.

Do not proceed to Phase 2 or unattended operation until every required boundary
has independent PASS evidence. If native WSL runtime qualification or storage
enforcement fails, evaluate a dedicated Linux VM with no shared folders before
adding stacks; [the threat model](../threat-model.md) compares this with MicroVM
and rootless container options. No fallback has been deployed or tested.
