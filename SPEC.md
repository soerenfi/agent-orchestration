# Phase 1: disposable coding environment

Owner requirements: execute Phase 1 only, starting with NVIDIA OpenShell.
Verify the actual workstation and Docker endpoint before creating resources.
Use synthetic inputs, fake secrets, bounded workloads and controlled endpoints.
Do not run unattended, integrate an LLM, expose services externally, publish,
push, change unrelated environments, disable host protections or perform
destructive system-wide changes. Report missing evidence as UNVERIFIED.

Required boundaries: normal development, filesystem, credentials and control
plane, network, resource limits, termination, reset. Each requires a repeat
from a clean sandbox and evidence retained outside workload-writable storage.
A FAIL or UNVERIFIED boundary blocks unattended operation and Phase 2.

This repository is trusted host-side infrastructure, never a workload mount.
Keep policy, evaluator, secrets, original Git metadata and promotion decisions
under host control. Copy only the synthetic project into a future sandbox.
