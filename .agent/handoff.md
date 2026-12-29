# Phase 1 checkpoint

Goal: prove a disposable coding workload's isolation on the owner's WSL2
workstation, starting with OpenShell. Stop after Phase 1. See SPEC.md and
docs/assignment.md for authority; do not integrate inference or run unattended.

Last verified state: BLOCKED; seven required boundaries UNVERIFIED.
Read docs/reports/phase1.md and its linked JSON evidence. Five host-tooling
tests passed; synthetic Python bytecode build returned 55 in the restricted
collector session. These are not sandbox isolation results.

Candidate: OpenShell v0.1.14, digest metadata in sandbox/openshell-release.json.
No binaries/images installed, sandbox created or provider attached. Draft
sandbox/policy-v1.yaml is not runtime qualified. Missing implementation:
gateway/workload configuration with pinned OCI images, finite storage/time/log
controls, behavioral isolation test driver and two clean qualifying runs.

Access findings: WSL2 kernel, Ubuntu 24.04.5 filesystem, PID 1 codex. Docker API
permission denied on current-context unix:///var/run/docker.sock. systemd bus
and Windows vsock denied. GPU access denied. Landlock ABI query returns 7,
but no runtime qualification. Ollama client exists; local list request cannot
open its socket. Actual GPU, Docker daemon deployment, Windows WSL version,
model ID/format/quantization/runtime are unverified. Do not reinterpret this
restricted session as a full workstation inventory.

Exact next check: normal intended-WSL terminal, from this repository:

```bash
python3 scripts/inventory.py --scope intended-wsl-host --output .state/host-inventory.json
```

Also run `wsl --version` and `wsl --list --verbose` in Windows PowerShell. Then
corroborate effective Docker context/environment and daemon location using
README commands. Do not create resources until identified. Do not alter socket
permissions/groups, use privilege escalation or disable protections to bypass
this session's limits. Previous read-only attempts failed for access reasons,
not evidence of a missing daemon, absent GPU or incompatible OpenShell.

Reproduce last checks using README. The preflight intentionally exits 2 and
can never declare a behavioral PASS. Follow docs/test-protocol.md only after
host capabilities and enforced bounds are established. Keep this repository,
policy, evaluator and evidence outside any writable workload checkout.

No task-started process remains running. Ignored .state/synthetic-build-session
contains the smoke-build output only. No install rollback needed. Do not push.
Use the local phase1 branch checkpoint and `git log -1` to identify the source
revision; reports record hashes for their evaluated inventory and policy.
