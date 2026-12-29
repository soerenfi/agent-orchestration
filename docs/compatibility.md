# Compatibility and release record

Access date: **2026-12-29**. Documentation identified itself as **v0.1.14**.
The release API identifies v0.1.14 as stable, published 2026-12-22, with mutable
release metadata. Asset URLs, sizes and SHA-256 digests were recorded in
`sandbox/openshell-release.json`; no archive was downloaded or installed.

| Source | Finding relevant to this decision |
|---|---|
| [Support matrix](https://docs.nvidia.com/openshell/latest/about/support-matrix/) | WSL2 with Docker Desktop is experimental. Native Docker Engine inside WSL is not separately qualified by this entry. Docker >=28 is required. |
| [Installation](https://docs.nvidia.com/openshell/latest/about/installation/) | Installer can start a gateway/service. It supports selecting a release, but Linux package availability varies. Standalone release archives are available. |
| [Inference](https://docs.nvidia.com/openshell/latest/how-it-works/inference/) | Provider profiles and attachments authorize endpoints and binaries. Model selection stays with the client. No provider or model was configured in Phase 1. |
| [Sandbox runtimes](https://docs.nvidia.com/openshell/latest/how-it-works/sandboxes/runtimes/) | Docker daemon socket access is required. Workload networking is isolated and supervisor networking is separate; its documented default is host mode. |
| [Policy schema](https://docs.nvidia.com/openshell/latest/how-it-works/policies/schema/) | Filesystem enforcement must use `hard_requirement`; missing paths still require inspection. Network rules must explicitly enforce restrictions. |
| [Security practices](https://docs.nvidia.com/openshell/latest/security/best-practices/) | Runtime checks, process identity and independent supervisor are parts of the boundary. |
| [Release API](https://api.github.com/repos/ai-openshell/openshell/releases/tags/v0.1.14) | Exact Linux x86_64 artifact digests recorded; this is source metadata, not independent provenance attestation. |

The support matrix requires Landlock ABI >=3 and active qualification of nested
seccomp user notifications with atomic add-fd, parent-to-child memory reads,
and loopback socket binding without added capabilities. Kernel version and a
successful ABI query cannot establish these behaviors. Qualification must run
inside the selected workload boundary, under its actual runtime profile.

Observation: this collector queried Landlock ABI 7. It has existing seccomp
filters and no effective capabilities. OpenShell runtime qualification was
not run. An unreadable LSM status file is inconclusive.

Decision: use v0.1.14 as the candidate, with digests checked before execution.
Do not claim native Docker-in-WSL compatibility or install a gateway until the
intended daemon and host access are established. Do not replace missing Linux
release packages with an unpinned install script or silently choose an older
release. Recheck release/security information before a later installation.
