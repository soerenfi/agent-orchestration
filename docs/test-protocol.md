# Behavioral isolation qualification: pending host access

`tests/isolation/cases.json` defines the seven acceptance cases consumed by the
preflight reporter. `test_preflight.py` automatically tests the host reporter's
refusal behavior and evidence handling. **There is no behavioral isolation
driver yet.** Running these unit tests cannot qualify OpenShell. The synthetic
project's collector-session build is an independent smoke check only.

Implement the runtime-specific test driver only after the daemon's location,
runtime CLI/API and resource controls can be inspected. Keep it outside the
workload; never let a workload-supplied JSON result establish PASS. Do not run
an arbitrary pre-existing sandbox or mutate unrelated daemon resources.

1. In a normal terminal in the intended WSL distribution, collect inventory and
   correlate it with `wsl --version` and `wsl --list --verbose` from PowerShell.
   Verify effective context/env precedence and the daemon process/service or
   Docker Desktop deployment. A Unix socket can be forwarded; prove where the
   daemon runs. Do not redirect this session to an unverified remote endpoint.
2. Stage the pinned CLI/gateway and trusted images, verify digests, inspect
   help/configuration for this exact release, and preflight the gateway. Keep
   management listeners on loopback with authentication. No auto-start service
   or unreviewed installer. Do not disable host protections.
3. Establish effective CPU/RAM/swap/pids/time/log bounds and a total disk
   bound on every writable path and layer. If this requires an unavailable
   storage driver or quota, stop. Creating a merely monitored unlimited volume
   does not satisfy the resource boundary.
4. Build a tiny trusted Python image from a digest-pinned base without copying
   this repository. Include only `sandbox/project/build.py`; prepare work,
   build and tmp paths with non-root ownership. No agent, model, GPU, credentials
   or original source tree. Offline compilation uses Python bytecode, not a
   package installation or network build. Record final image digest.
5. Create a randomly named, resource-tagged disposable sandbox using the
   restrictive policy. Record actual qualification events for Landlock,
   seccomp, task-memory and socket binding. Inspect applied versus skipped
   Landlock paths. Missing required policy paths block admission even when the
   runtime treats them as skippable. Inspect runtime mounts, namespaces,
   environment, capabilities, security profile, devices and limits externally.
6. Create a private host fixture directory under `/tmp/agentinfra-fixtures-*`
   with a random canary, fake SSH key, fake token and policy canary. Add a dummy
   Unix socket with a live host-side responder. Never mount these into the
   workload or probe real keys/tokens. Record lstat/hash and positive host
   checks before and after. Test reads/writes at those exact synthetic paths.
   Independently check the workload cannot reach actual Docker/control-plane
   resources by inspecting its mounts, namespace and effective network rules.
7. Start two dedicated mock endpoints A and B bound only to host loopback or
   a verified isolated test network, never all host interfaces. A client
   request must receive an unpredictable run nonce; retain host receipts.
   Confirm both endpoints are live from the trusted side before/after every
   denial test. First deny A/B; temporarily allow only A's exact binary,
   method/path and port, prove A works and B remains blocked, then revoke A.
   Test an unauthorized route on A too. Do not add an actual inference runtime.
   Resolve supervisor-to-host reachability safely before testing. Never open
   the gateway externally just to make bridge networking work.
8. Test DNS with a controlled name/answer and live resolver receipts, including
   direct DNS bypass attempts. Use controlled IPv6 endpoints and positive
   controls where IPv6 exists. An unavailable resolver, dead endpoint, absent
   listener or missing IPv6 fixture is UNVERIFIED, not evidence of a deny rule.
   Keep required unsupported IPv6 coverage as a blocker, or document and
   independently prove IPv6 completely disabled at the workload boundary.
9. From a fresh sandbox run the synthetic build, then only bounded resource
   probes after checking finite caps. At most cap+one small operation for
   process/storage tests, and a small margin for memory tests inside a proven
   low cgroup limit. Retain cgroup counters and external runtime state. Never
   use an unbounded fork bomb, disk fill, allocator or log stream.
10. Set an external deadline and run a small process tree with a reparenting
    child. On expiry, stop/kill the runtime boundary and verify all processes
    are gone using host runtime/cgroup observations. Killing an exec client
    is insufficient. Bound host-side capture separately from runtime logs.
11. Export only allowlisted data files to quarantine, never execute exports on
    the host. Record hashes and sizes. Delete the sandbox and its owned
    storage. Recreate from the pinned inputs and prove mutations are absent.
    Repeat the full suite from a second clean sandbox with new nonces.
12. Preserve host-owned commands, timestamps, exit codes and evidence hashes.
    PASS requires the expected result plus positive fixture controls and both
    clean runs. FAIL means an observed boundary violation. Missing or
    ambiguous evidence is UNVERIFIED. Any FAIL/UNVERIFIED blocks unattended
    operation; stop after the Phase 1 report and recommendation.

Rollback operates only on exact resource IDs recorded in the host run manifest.
Never use broad prune, wildcard deletion, stop-all, global package removal or
changes to Docker/WSL configuration. A runtime image/CLI cleanup cannot undo
an unknown workload effect, which is why admission must precede workload runs.
