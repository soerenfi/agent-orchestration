# Phase 1 threat model and enforcement ownership

The adversary controls generated code, dependency install scripts, project
instructions and output artifacts inside a disposable workspace. Assume it
can execute arbitrary non-root code, mislead the agent, consume granted
resources and forge any report it can write. Synthetic tests must never read
actual credentials or probe unrelated services or LAN devices.

Trusted components are the Windows/WSL kernel and virtualization layer, Docker
daemon, pinned OpenShell gateway/runtime/supervisor, image preparation,
host-side policy, external evaluator and operator. The Docker daemon usually
has host-level power; socket access is a privileged management capability.
Do not make it available to the workload or add this session to Docker groups
as a workaround. Provider credentials, if added later, belong outside the
workload. No real provider is authorized in this phase.

| Threat or resource | Intended enforcement owner | Current evidence / gap |
|---|---|---|
| Workspace writes and deletion | Disposable runtime filesystem plus Landlock path allowlist | Draft policy only; no sandbox exists |
| Read-only Python toolchain | Image preparation plus Landlock | Synthetic build tested in collector session only |
| Windows drives, home, personal files, original checkout and Git metadata | No host bind mounts; filesystem policy; runtime namespaces | No mount plan admitted or inspected |
| Host processes | PID namespace plus seccomp/capability restrictions | Workload namespace unverified |
| SSH keys, tokens, policy and evaluator tampering | No real secrets/mounts; explicit environment allowlist; host-only evaluator | Only fake fixtures permitted; none deployed |
| Docker/control sockets and management API | No socket/device mounts, network default deny, separate trusted supervisor | Current session cannot use Docker; workload control-plane boundary unverified |
| Internet, LAN, host services and package repositories | OpenShell mediation, actual runtime network boundary and default-deny policy | No live network fixtures or policy enforcement observations |
| Mock inference | Dedicated controlled endpoint; temporary narrow rule for exact method/path/binary | No provider/profile attached, no mock started |
| GPU | No GPU allocation, CDI entries or device mounts | GPU absent from session view; workload device list unverified |
| CPU, RAM, swap and process count | Runtime cgroups; host supervisor verifies effective limits | No finite workload limits demonstrated |
| Disk and temporary files | Runtime storage quota or bounded volume; writable-layer quota/read-only root as applicable | No accepted implementation; monitor or per-file ulimit alone is insufficient |
| Elapsed time and children | Host deadline plus runtime-level stop/kill/removal | No sandbox supervisor implemented/tested |
| Log volume | Bounded external capture AND runtime logging quota/rotation | Inventory capture is bounded; workload log path not implemented |
| Malicious output and Git promotion | Host review, independent disposable evaluator and explicit export allowlist | No artifact automatically executed/promoted/pushed |

Candidate bounds, subject to actual host validation: one CPU, 512 MiB RAM,
no additional swap, 64 processes, 128 MiB total writable storage including tmp,
30 seconds elapsed time and 1 MiB total retained workload logs. These are
**targets, not enforced settings**. The session sees 12 CPUs, about 31.3 GiB
RAM and 784 GiB available disk. It is not evidence of a delegated workload
cgroup or a disk quota. Prove finite limits before running stress probes.

Prompt injection cannot change policy or the evaluator because they remain
outside the writable checkout given to the workload. Agent-proposed policy
changes remain untrusted. The workload must not receive gateway admin tokens,
host management APIs, original Git objects or personal mounts. Generated
reports are data for host validation, not authority to advance a phase.

Residual risk: containers share the Linux kernel with WSL workloads; a kernel,
runtime or trusted broker vulnerability can cross the boundary. Docker daemon
privilege, supervisor host networking, image supply chains, same-UID host
process access, filesystem quota gaps and misleading evaluator input require
particular attention. Windows interoperability and Windows drive exposure
must be checked from the real workload. None has been validated here.

If OpenShell cannot meet these controls on this host, compare isolation
options before installing another stack:

| Option | Benefit | Remaining qualification work |
|---|---|---|
| Dedicated Linux VM with separate virtual disk and no shared folders/clipboard or host integrations | Separate guest kernel; deliberate resource/disk bounds | Disable external/LAN routes, manage controlled endpoints, snapshots, host-side deadlines and exports; VM management still trusted |
| OpenShell MicroVM | Integrates a separate guest kernel | Virtualization availability, image provenance and all tests; no KVM device is visible in this session; avoid shared host-directory mounts |
| Rootless Podman or another container wrapper | Smaller daemon privilege footprint | Still shares the workload kernel; re-run enforcement tests and prove quotas; do not assume a wrapper repairs kernel incompatibility |

Recommendation if native WSL runtime qualification fails: prefer a dedicated
Linux VM for the next supervised isolation experiment. This is a proposed
fallback, not a tested or installed environment. More orchestration does not
repair an unverified boundary.
