# Changelog — revenantworks-localops-dockerrunner

## [1.0.9] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes. A sentence that said nothing had run is gone.

## [1.0.8] — 2026-12-24

- the prune step no longer reads as if every listed volume goes; the body names the steps only the user runs

## [1.0.7] — 2026-12-24

- Without a shell the proposed .wslconfig and the copy line come in one answer, also when nothing is to change yet. The WSL cap judge takes the proposed file as text.

## [1.0.6] — 2026-12-24

- Docker Desktop's per-user install, now the default, needs no admin to install or update; only an
  all-users install does. The walkthrough no longer asks for a sign-out for `docker-users`.
- Version notes moved to Docker Desktop 4.103.0 and `docker mcp` 0.44.3, whose repository is
  archived.
- `.wslconfig`: two more networking modes, and the cap does not cover `wslc.exe` containers.
- Incumbents read again: fauxnix is not a WSL server.

## [1.0.5] — 2026-12-23

- a damaged GPU lease file is stale, never a free card

## [1.0.4] — 2026-12-23

- `up` shows the plan with `docker compose config --no-interpolate --no-env-resolution`; the plain form printed the values from `.env` and `env_file`. Literal secrets are masked, tags come from `config --images`, and a bind source that holds `${...}` is a question.
- One rule for `.wslconfig` without a shell: the complete proposed file as text and the copy line.
- The prune promise names the build cache, which has no IDs.
- Routing: Docker Sandboxes, Dockerfiles and compose files go to Docker's own docker-skills plugin.
- SOURCES.md: docker/skills and cleaning-wsl-docker are in the register; margin 2 is narrower; the retire condition was checked and is not met.
- commands.md: the note on container entrypoints is gone; it was not this skill's work.

## [1.0.3] — 2026-12-23

- scripts/docker_preflight.py: a Docker command that fails reads as `unmeasured`, never as an empty list, in `audit`, `status` and `prune-list`.
- `check` adds what the running containers use (`docker stats`) to the job before it compares with the WSL cap. A VM that is already full is `ask`. Unreadable stats are `unmeasured`, or `refuse` in an unattended run.
- scripts/wslconfig_plan.py: changes only the keys passed; it proposes a memory cap only on a bare run with no `memory` line. A comment behind a value stays.
- The owner command stops at the first failed step, and its backup name holds the time, so a second change on one day keeps the first backup.
- 15 new tests; references/ram-lease.md and wslconfig.md follow.

## [1.0.2] — 2026-12-08

- references/commands.md section 4: a docker commit of a CI runner's container carries its credentials; run it with no network, a read-only mount and a temporary tag, never send it to a registry or save it, and remove it with a read-back in the same session. Observation 0815.

## [1.0.1] — 2026-11-24

2026-11-20 (weekly observation review, slice b; observations 0667, 0669): the audit names what keeps the engine busy (a container up a day or more with its restart policy, AutoStart, Resource Saver off; three tests); `commands.md`: an entrypoint that backgrounds its worker restores SIGINT and SIGQUIT.

## [1.0.0] — 2026-10-01

2026-10-16 (owner eval run, U38): without a shell the WSL cap goes out as the plan command and owner command, never a line to add by hand (case `wslconfig-default`).

First public release. Runs Docker Desktop on Windows and the WSL2 virtual machine under it, and
checks RAM and disk before any container work starts.

Description cut to about 600 characters, main use case first (2026-10-08).

### What it does

- Reads before it acts: the WSL memory cap in `.wslconfig`, the localops pack lease (who is running a
  GPU job right now), `vmmem`, the VHDX size on the host and `docker system df`.
- Check: pass or fail for a job's RAM and disk needs against the WSL cap, the lease and the host.
- The WSL memory cap: proposes about a third of installed RAM from the real figure, so local GPU
  jobs keep room, and writes `.wslconfig.proposed` beside the file with one copy line that backs up
  the original.
- Compose `up` shows the resolved plan and its risky lines before starting on a yes; `down` never
  deletes volumes or images.
- Prune: a dry list and one command that removes exactly the listed IDs, plus reclaim advice for the
  VHDX, which a prune alone never shrinks.
- Runs a command inside a container, logs in to a registry, lists WSL distros and gives the steps to
  install one.
- Two modes: interactive, and unattended (every value the owner's, every reading measured, only a
  named compose file runs and only pinned image tags are pulled).

### Entry points

- `audit` (changes nothing), `check`, `up <file>`, `down <file>`, `prune`, `status` (disk growth
  since the last recorded audit), `refresh` (re-verifies the WSL and command references).

### Scripts

- `scripts/docker_preflight.py` (read-only: audit, check, status, prune list) and
  `scripts/wslconfig_plan.py` (a proposal beside the file, never in place), Python 3 stdlib, with
  tests.

### Safety rules

- Installs nothing; a missing Docker Desktop, WSL or distro gets an owner walkthrough with a check
  per step and a way back.
- Every destructive step (a prune, a volume removal, `wsl --shutdown`, a disk compaction) goes to the
  owner as one command. Volumes are removed only when named and unused.
- Never edits `.wslconfig` in place and never elevates itself; admin steps say so and stop.
- Reads the lease and `gpu-config.json`, never writes them. No packages, no cloud network.

### Integrations

- Routes away from Docker's MCP Toolkit and Docker Model Runner. Local LLMs are lmstudiorunner's,
  image generation comfyrunner's, VMs and sandboxes hypervrunner's, registry token storage
  keywarden's.
