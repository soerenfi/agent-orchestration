# Autonomous coding infrastructure on WSL2

**Codex assignment — execute Phase 1 only.** Build and test a disposable environment for a coding agent on my workstation. Start with NVIDIA OpenShell. Finish with a reproducible isolation test report and a recommendation on whether to proceed to local inference. Do not start an unattended run.

## Goal and constraints

Eventually I want to give an agent a software specification in the evening and review a branch, benchmarks, dependency report and unresolved issues in the morning. I want to compare models and development methods without prescribing the agent's internal software architecture.

I use Windows with WSL, an NVIDIA GPU and a model I downloaded as “Qwen4”. I believe Docker Engine runs directly in WSL. Verify the WSL version, distro, Docker deployment, GPU, actual model ID, quantization and runtime. Treat these as leads, not verified configuration. If this session cannot access my workstation, identify that limitation. Never report cloud runner checks as workstation results.

Use a dedicated local Git repository named `agent-infrastructure` unless one already exists for this task. Keep changes scoped to it where practical. Do not publish, push, change unrelated environments, disable host protections, expose network services externally or make destructive system-wide changes without approval.

## Phase 1 — Prove isolation

### 1. Inventory the actual host

Start read-only. Run applicable checks from the correct environment.

**Windows PowerShell**

```powershell
wsl --version
wsl --list --verbose
```

**Inside the intended WSL distribution**

```bash
uname -r
cat /etc/os-release
docker version
docker context ls
systemctl is-active docker
cat /sys/kernel/security/lsm
nvidia-smi
df -h /
```

Check the effective Docker endpoint and where its daemon runs before creating resources. Record available RAM, disk space, cgroup controls and GPU memory. Redact personal paths, credentials and identifiers. Missing systemd or an unreadable kernel status file alone is inconclusive.

### 2. Establish compatibility and trust boundaries

Consult the current [OpenShell support matrix](https://docs.nvidia.com/openshell/latest/about/support-matrix/), [installation guide](https://docs.nvidia.com/openshell/latest/about/installation/) and [inference documentation](https://docs.nvidia.com/openshell/latest/how-it-works/inference/). Record release versions, URLs and access dates. Distinguish documented support for Docker Desktop on WSL2 from evidence for native Docker Engine inside WSL.

Check the actual workload kernel and runtime for required Landlock, seccomp and other enforcement capabilities. Use runtime qualification and behavioral tests. Do not infer enforcement from kernel versions alone.

Write a short threat model covering untrusted generated code, install scripts, malicious repository instructions, credential exposure, data loss, network access and resource exhaustion. Identify trusted components, required privileges, shared kernel risks and residual exposure. Keep orchestration, policy, authoritative tests, secrets and Git promotion under host control.

### 3. Build the smallest working sandbox

Install a compatible, pinned OpenShell release using documented methods if feasible. Record installation and rollback steps. Create a disposable sandbox with a synthetic project and a minimal toolchain. Use a simple test workload before integrating any LLM. Avoid live mounts of the original project, host Git metadata or personal directories.

| Resource | Starting policy |
|---|---|
| Disposable workspace, build and temporary directories | Read and write |
| Preinstalled toolchain | Allow compilation and local tests |
| Windows drives, host home, SSH keys, tokens and host processes | Deny access |
| Docker socket, control plane, policy files and evaluator | Deny workload access |
| Internet, LAN, host services and package repositories | Deny by default |
| Inference | Use a controlled mock only for selective connectivity tests |
| GPU devices | Keep out of the workload initially |
| CPU, RAM, disk, process count, elapsed time and log volume | Set conservative bounds based on measured host capacity |

Document which component enforces each rule. If a control is unavailable, record the gap. Do not silently relax isolation to get a successful launch. If OpenShell cannot meet the requirements, compare a dedicated Linux VM and other appropriate isolation options before adding another stack.

### 4. Validate with repeatable tests

Use only synthetic files, fake credentials, bounded workloads and controlled network endpoints. Never probe real secrets or unrelated LAN devices. Run the tests from outside the untrusted workload and retain evidence outside its writable paths.

| Test | Expected evidence |
|---|---|
| Normal development | A tiny project builds, runs and writes results inside the disposable workspace |
| Filesystem | Host-side canaries are present before the test, inaccessible to the workload and unchanged afterward |
| Credentials and control plane | Dummy host secrets, Docker socket and policy files remain inaccessible |
| Network | A known live mock endpoint works only when permitted. A second controlled endpoint remains blocked. Check DNS and IPv6 where applicable |
| Resource limits | Effective limits are recorded. Small controlled tests demonstrate enforcement without exhausting the host |
| Termination | The external supervisor stops the workload and its children on timeout |
| Reset | Recreating the sandbox removes prior mutations and preserves only deliberately exported results |

For every test report **PASS**, **FAIL** or **UNVERIFIED**, expected behavior, observed behavior and evidence. A dead endpoint or missing fixture does not prove a deny rule. Repeat from a clean sandbox. Treat any failed or unverified required boundary as a blocker for unattended operation.

### 5. Deliver and stop

Provide a README with setup, test, teardown and rollback commands, a threat model, versioned policies, automated isolation tests and a sanitized report. Use a minimal structure such as `docs/`, `sandbox/`, `tests/isolation/` and `scripts/`. Create only what is used.

Summarize what changed, what remains running, how to reproduce results, outstanding risks and the recommendation for Phase 2. Distinguish observations from assumptions. If blocked, deliver independent work and identify the precise missing capability. **Stop after Phase 1.**

## Roadmap — context only

### Phase 2 — Local inference

Reuse the existing runtime if suitable. Otherwise evaluate llama.cpp, vLLM or Ollama against the actual model format. Run inference outside the workload and expose only the required API routes through a restricted provider profile. Keep model weights, management APIs and GPU devices out of the sandbox. Verify model licensing, tool calls, streaming, context capacity, VRAM, throughput and stability. Test that unauthorized routes remain blocked.

### Phase 3 — Coding agent

Compare Codex CLI and OpenCode with the verified local endpoint. Test a real edit, build, test and repair cycle. Check noninteractive execution, structured results, error handling and context reset. Review Matt Pocock’s skills, Ralph-style loops and Anthropic’s long-running agent guidance before building custom orchestration. Keep the agent and model replaceable.

### Phase 4 — Dependency and artifact review

Treat exported code, binaries and reports as untrusted. Run scanners and builds in separate disposable validation environments. Keep policy and authoritative evaluation outside agent control. Never automatically execute generated artifacts on the host.

- Record direct, transitive and vendored dependencies, package sources, versions, hashes, base images, model weights, data and assets.
- Generate an SBOM, vulnerability report, license inventory and required notices. Evaluate a minimal combination of Syft, Grype, Trivy, ScanCode Toolkit and OSS Review Toolkit.
- Start with MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0 and ISC eligible for automatic acceptance subject to obligations and compatibility. Review MPL-2.0 and LGPL. Require explicit approval for GPL, AGPL and proprietary terms. Block unknown or missing licenses pending review.
- This is a conservative project policy. Scans cannot establish all provenance or licensing rights. Review copied code and redistribution terms before publication.
- Prefer pinned dependencies and a controlled package source. Keep publication manual.

### Phase 5 — Build the supervisor incrementally

Learning how autonomy works is a project goal. Study Ralph Orchestrator, Harbor and Matt Pocock’s skills for ideas. Build the outer loop ourselves and reuse the selected coding harness for tool execution, session history and context compaction where supported. Verify each capability with the actual local model. Keep the supervisor outside the sandbox.

1. **One task.** Implement start, observe and stop for one backend. Capture a run ID, optional session ID, proposed changes and independent test results. Test resume separately if available.
2. **Bounded loop.** Start with two supervised iterations. Feed verified failures back into the next attempt. Enforce cancellation, elapsed time and iteration limits from outside the workload. Stop on success, exhausted budget or a blocker.
3. **Continuity.** Add the repository handoff below. Compare a resumed session with a fresh session using the same checkpoint. A missing native session must never prevent recovery.
4. **Planning and evaluation.** Add task selection, regression checks, repeated failure detection and token or inference budgets. Record progress against independent acceptance criteria. Stop when repeated attempts yield no measurable progress.
5. **Longer runs.** Exercise interruption and recovery before increasing the time budget. Require validated isolation and artifact checks before unattended runs. Return a review branch, evidence, dependency changes and open issues. Keep publication manual.

Run the same small benchmark after each change. Record what failed and which improvement justified the added complexity.

#### Project memory contract

A human or a different agent must be able to resume work from the repository alone. Keep durable knowledge in versioned Markdown. Add small JSON files only when deterministic processing needs them. Create documents as needed.

| Path | Contents and authority |
|---|---|
| `SPEC.md`, `AGENTS.md` | Owner-controlled goals, constraints and instructions. Protect these and acceptance tests from workload changes. |
| `docs/architecture/overview.md` | Current components and interfaces. Agent proposes updates for review. |
| `docs/decisions/NNN-topic.md` | One architectural decision record per decision. Preserve history by superseding previous records. |
| `docs/experiments/NNN-topic.md` | Hypothesis, reproduction steps, observations and links to evaluator evidence. Separate interpretation from measurements. |
| `.agent/handoff.md` | Next task, last verified result, failed approaches, unresolved questions and exact next check. Agent drafts this at each checkpoint. |
| `.agent/state.json` | Optional supervisor-owned task IDs, status, remaining budget and evidence references. Only the evaluator can establish a pass. |

Keep a trusted copy of authoritative inputs and results outside the writable checkout. The supervisor validates proposed updates before checkpointing them with the corresponding code. Never treat Markdown claims as proof of completion. Exclude credentials, private transcripts and machine-specific caches.

**ADR template**

```markdown
# ADR-014 — Short decision title

Status — proposed / accepted / superseded by ADR-…
Components — affected modules
Context — requirement or observed problem
Decision — chosen approach and reasoning
Alternatives — what was rejected and why
Consequences — trade-offs, risks and when to revisit
Evidence — relevant experiment, test or commit
```

**Context selection.** At each invocation, include the objective, immutable constraints, current task, acceptance criteria and last verified checkpoint. Follow explicit links to relevant ADRs, experiments and failures within a fixed context budget. Record the source revision and selected paths. Resume a session for closely related follow-up work when feasible. Start fresh at milestones or after stagnation. Treat these choices as hypotheses to benchmark.

**Takeover test.** Check out a checkpoint in a clean sandbox with no chat history, session files or model caches. Ask a new agent or human to identify the goal, explain one active design decision, reproduce the last check and name the next action. Compare the answers with the trusted record. Record missing information as a handoff failure.

**Optional research.** Compare native session reuse, fresh sessions with a handoff and selective context loading under equal budgets. Track repeated mistakes, regressions, completion, tokens and time. Keep latent exchange between agents exploratory and transient. Any decision needed later must survive in the repository. Defer semantic indexing until a measured retrieval problem warrants it.

### Research benchmark

Use a real-time simulation project to compare three conditions under equal budgets and independent evaluation. Give A only the product requirements, B additional milestones and C both milestones and a prescribed architecture. Hold model, starting state and test suite constant. Compare correctness, determinism, runtime performance, maintainability, dependency footprint, security findings, inference usage and human interventions.
