# Sources — revenantworks-localops-dockerrunner

> **Last verified: 2026-12-24** — the primary sources and the parity register below
> (calendar surface, 90 days, declared in `volatile.json`). A row with an older date was not
> read again.

## Primary — the programs this skill drives

| Claim | Source | Checked |
|---|---|---|
| `.wslconfig` location, `[wsl2]` and `[experimental]` keys and defaults (memory 50%, swap 25% rounded up, defaultVhdSize 1 TB, autoMemoryReclaim dropCache, sparseVhd false); restart after `wsl --shutdown`; WSL Settings app recommended | learn.microsoft.com/windows/wsl/wsl-config (page updated 2026-10-16) | 2026-12-24 |
| `wsl --list --verbose`, `--install -d`, `--shutdown`, `--manage <distro> --set-sparse` | Microsoft WSL docs (basic commands); `--set-sparse` from the `wsl --help` text in microsoft/WSL | 2026-12-24 |
| Docker Desktop 4.103.0 (2026-12-15); one WSL distro since 4.100.0; the CVE-2026-112917 fix needs WSL 3.0.3 | docs.docker.com/desktop/release-notes | 2026-12-24 |
| Docker's data disk at `%LOCALAPPDATA%\Docker\wsl\disk\docker_data.vhdx`, older `...\wsl\data\ext4.vhdx`; dynamic VHDX does not shrink | current path: docs.docker.com, backup and restore, 2026-12-24. The rest: secondary write-ups and a read-only probe with Desktop 4.93.0 | 2026-10-01 |
| `docker compose config` flags `--no-interpolate`, `--no-env-resolution`, `--images` | docs.docker.com/reference/cli/docker/compose/config/; the page does not say how they combine | 2026-12-24 |
| `docker mcp` CLI: profiles, gateway run, catalog; `docker mcp feature enable profiles` outside Desktop | github.com/docker/mcp-gateway README (v0.44.3, 2026-10-26; repository archived) and the Toolkit docs | 2026-12-24 |
| The docker CLI needs no admin once Desktop runs; a per-user install (the default) and its updates need none, an all-users one does; `docker-users` is not needed for Linux containers on WSL 2 | docs.docker.com install on Windows | 2026-12-24 |
| Optimize-VHD needs the Hyper-V module | learn.microsoft.com Optimize-VHD. The page states no rights; whether Hyper-V Administrators alone suffices: **unverified**, treated as admin | 2026-12-24 |

**Unverified, carried as such:** whether `--set-sparse` applies to Docker Desktop's separate data
disk; whether a distro install needs admin once WSL is on.

## User complaints that set the margins

- microsoft/WSL issue 4166 — WSL2 holds RAM and does not return it (open, 472 comments on 2026-12-24).
- microsoft/WSL issue 4699 — the VHDX grows and never shrinks (open since 2019, 382 comments on 2026-12-24).
- docker/mcp-gateway issue 317 — secrets from the environment (keywarden's, not this skill's).
- ckreiling/mcp-server-docker issue 22 — run a command inside a running container (parity).

## Parity register

**Incumbents** (read 2026-12-24): ckreiling/mcp-server-docker (Python MCP server, GPL-3.0, 764
stars, pushed 2026-08-07); aniongithub/wsl-mcp (MIT, 20 tools, one reads disk use);
FrancoEscob/deep-disk-cleanup (MIT, compacts a VHDX itself); docker/skills (Docker's own,
Apache-2.0, 11 skills; its plugin registers a remote docs server); `cleaning-wsl-docker`
(Danik911/thesis_project). The official plugin marketplace lists no Docker or WSL plugin.
20000419/fauxnix is no WSL server: it translates bash to PowerShell. Read 2026-09-28 or 2026-10-01
only: docker/mcp-gateway's `docker` catalog server (repository now archived), WSL setup skills
(timsonner `wsl-containers`, hocndh-1784 `wsl-setup`), mcpmarket "WSL Disk Cleanup", Anthropic's
skills repo (no such skill).

| Capability | Verdict | Reason | Eval case |
|---|---|---|---|
| Container, image, volume, network listing and control | met | Plain docker CLI; the incumbents wrap the same CLI | — |
| Compose up and down | met | `docker compose`, plan shown first (adopted from mcp-server-docker's plan + apply) | test-cases 6, 7 |
| Natural-language compose authoring | out of scope | Docker's `docker-compose-patterns` skill and mcp-server-docker do it; this skill drives a program, it does not design stacks | — |
| Engine-up pre-flight (Desktop running, WSL2 backend, context) | beaten | No incumbent checks backend or context before acting | test-cases 9 |
| RAM pre-flight against `.wslconfig` and the pack lease | beaten — **margin 1** | No incumbent reads `.wslconfig` or knows other local GPU and RAM users | test-cases 1, 2; native `wslconfig-default` |
| Disk pre-flight: `docker system df` plus the host VHDX size | beaten — **margin 2** (narrowed 2026-12-23) | WSL 4699: the VHDX never shrinks by itself. A "WSL Disk Cleanup" skill (mcpmarket, source unverified) compacts the VHDX by stopping Docker Desktop; `cleaning-wsl-docker` measures it and hands over diskpart, but inside a clean-up. None measures it as a pre-flight | test-cases 8 |
| WSL distro inventory and install | met | `wsl --list --verbose`; install handed to the user (installs are manual) | test-cases 12 |
| Prune with a dry list first | beaten | Confirmation before a prune is met by Docker's `docker-destructive-guardrails`. This one still removes by exact ID (all but the build cache) and leaves the run to the user | test-cases 3, 4; native `prune-volumes` |
| MCP server hosting | out of scope | Docker's MCP Toolkit owns it; routed, never driven | trigger-evals 17 |
| Docker Model Runner | out of scope | lmstudiorunner owns local LLMs | trigger-evals 13; native `nearmiss-model-runner` |
| Docker Sandboxes | out of scope | Docker's docker-skills plugin (`docker-sandboxes-lifecycle`) | — |

**Iterate proposals.** (1) Write a RAM lease of its own once the pack's shared-resource file
adds `est_ram_bytes` and a non-GPU holder, so GPU jobs wait for a heavy container. (2) Read
Docker Desktop's custom disk-image location from its settings file instead of asking for
`--vhdx`. (3) A `check` input from compose `mem_limit` values, summed per stack. (4) Verify
`--set-sparse` on Docker's data disk and promote it to the default reclaim route if it works.

**Retire condition.** Retire when Docker Desktop ships its own agent-facing pre-flight (engine,
WSL memory, VHDX size) through `docker mcp` or a Docker-published skill, or when WSL returns disk
space by default (microsoft/WSL 4699 closed as fixed) and caps memory sensibly by default. Checked 2026-12-24: not met; no
Docker-published skill carries a pre-flight.

**Verdict: PARITY + MARGIN.** Margins: a WSL-aware RAM pre-flight tied to the pack lease, and
host-side disk truth.

## Adopted patterns

- Read tools first, least privilege (docker/mcp-gateway README).
- Logs and stats as read-only views separate from actions (mcp-server-docker README, resources).
- Plan before apply for compose (mcp-server-docker "plan + apply").
- `.wslconfig` changes only with `wsl --shutdown` and a wait, WSL Settings app for manual edits
  (Microsoft WSL settings doc).

Nothing was copied verbatim; no third-party code is included.
