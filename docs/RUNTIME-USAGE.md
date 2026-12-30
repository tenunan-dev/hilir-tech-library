# Runtime usage — `techlib-app-1`

Measured 2026-12-09, ~06:15 UTC on `leaseweb-vps (100.125.84.102), WSL→Tailscale`. This is a point-in-time sample, not a trend: one 60-second CPU window plus a single memory read. Memory figures are in MiB (bytes ÷ 1,048,576); image sizes stay in the GB/MB that `vps disk` reports.

> **Superseded cap (2026-12-30):** the container's `mem_limit` is now **2048 MiB** (raised from 1536 MiB for the persistent local query-embedding model, which holds ~250 MB RSS). The 1536 MiB figures below are the historical 2026-12-09 sample.

## What runs

- Container `techlib-app-1`, image `127.0.0.1:5000/hilir-techlib:latest` (874 MB), up 2 d, healthy (`GET /health` 200).
- Main process: `python agent/server.py --http`.
- `vps deploy` history: 8 deploy(s), most recent 2026-12-07T01:58Z.

HILIR Technology Library — the techlib.hilir.app API over a 2,385-source catalog of public oil, gas, petrochemical and energy technology sources, built for agents to find, cite and read.

## Footprint

| metric | value |
|---|---|
| Live heap (`anon`) | 734 MiB |
| Reclaimable page cache (`file`) | 115 MiB |
| Total charged to cgroup | 855 MiB of 1536 MiB cap (56%) |
| Historical peak | 1486 MiB (97% of cap) |
| OOM kills | 0 |
| CPU, 60 s average | 0.91% of one core (0.15% of the 6-vCPU box) |
| Threads (`pids.current`) | 12 |

Plenty of headroom: 48% of the cap in live heap, peak 97%.

Ranked 3 of the 10 hilir apps by live heap, 10 of 10 by CPU.

## Estate context

| # | app | container | anon MiB | cap MiB | of cap | CPU % of 1 core | up | image |
|---|---|---|---|---|---|---|---|---|
| 1 | hilir-tlea | `tlea-api-1` | 1532 | 2560 | 60% | 1.98 | 45 h | 4.17 GB |
| 2 | hilir-conteng | `conteng` | 1435 | 2048 | 70% | 3.09 | 7 d | 1.68 GB |
| 3 | hilir-tech-library | `techlib-app-1` | 734 | 1536 | 48% | 0.91 | 2 d | 874 MB |
| 4 | hilir-memori | `memori` | 587 | 1536 | 38% | 2.57 | 46 h | 927 MB |
| 5 | mygis-mcp | `mygis-mygis-1` | 387 | 512 | 76% | 1.15 | 9 d | 2.32 GB |
| 6 | hilir-cad | `cad-mcp-1` | 357 | 2048 | 17% | 1.12 | 2 h | 1.93 GB (rollback tag 3.69 GB) |
| 7 | hilir-thunderbolt | `thunderbolt-engine-1` | 320 | 1536 | 21% | 3.94 | 4 h | ~519 MB |
| 8 | hilir-ruang | `ruang` | 136 | 2048 | 7% | 2.96 | 43 h | ~1.01 GB |
| 9 | hilir-instrument | `instrument` | 133 | 512 | 26% | 2.69 | 17 h | ~636 MB (rollback tag) |
| 10 | HitungKerusi | `hitungkerusi-web-1` | 92 | 1024 | 9% | 0.96 | 36 h | ~348 MB |
| | **10 hilir apps** | | **5713** | | | **21.4** | | |

Supporting containers, same sample: `hilir-postgres-1` 747 MiB / 2048 (anon 34 MiB, 683 MiB page cache), `neqsim-mcp-1` 143 / 2048, `dwsim-mcp-1` 242 / 2048, `monitoring-kuma-1` 113 / 256, `caddy-caddy-1` 17 / 256, `monitoring-socket-proxy-1` 12 / 128, `hilir-registry-1` 10 / 512, `monitoring-dozzle-1` 10 / 128.

## How to read these numbers

`memory.current` counts page cache, so the headline percentage of the cap overstates pressure: cache is the first thing the kernel reclaims. The number that matters for OOM risk is `anon`, the heap the process is actually holding. A container showing 95% of its cap can be nowhere near a problem if most of that is cache (see postgres: 36% of cap but only 34 MiB of its 747 MiB is heap).

CPU is a rate from `cpu.stat`'s `usage_usec`, sampled twice 60 seconds apart, expressed as percent of **one** core — the same convention as `top` and `docker stats`. On this 6-vCPU host, 100% means one fully busy core.

## Re-sample 2026-12-09 07:17 UTC

Rechecked about an hour after the sample above, same cgroup method, plus `sudo vps status`,
`sudo vps health` and `sudo vps disk`. The estate rows above were re-summed and are correct
(5,713 MiB anon; 21.37% CPU, stated as 21.4%); the only correction needed was the MiB label.

- `techlib-app-1` (identified by its `python agent/server.py --http` cmdline): live heap rose
  to 867 MiB with 116 MiB page cache, 989 MiB charged (64% of cap), pids 10, CPU under 1% of one
  core on a coarse integer sample. Historical peak is unchanged at 1,486 MiB (97% of cap) because
  the container has not restarted; `memory.events` shows `max 0`, `oom 0`, `oom_kill 0`.
- `conteng`: live heap unchanged at 1,435 MiB, but `memory.peak` equals its 2,048 MiB cap and
  `memory.events` shows `max 391` with `oom_kill 0` — it has hit its ceiling repeatedly and is
  throttled rather than killed. That pressure is invisible in the live figure above.
- `tlea-api-1`: live heap unchanged at 1,532 MiB, peak 2,520 MiB of a 2,560 MiB cap (98%) with
  `max 0`; most of its current charge is page cache.
- Host: 15 GiB RAM, 8.2 GiB available, 335 MiB swap in use; root filesystem 44% used, 106 GB free.
  `vps status` reports 5 upgradable packages and a reboot required for `dbus` and `libc6`.

## What this does not tell you

- **No traffic or request data.** Caddy emits warnings only, not access logs, and nothing on the box exports Prometheus metrics, so requests-per-minute, latency and error rate per app are unavailable. Everything here is resource consumption, not demand.
- **No history.** There is no time series; the peak column is the only backward-looking figure the kernel keeps. A slow weekly cycle would be invisible.
- Sizes come from `docker image ls` via the `vps disk` helper, which truncates at the 15 largest images; where an image fell outside that window the size is carried over from an earlier measurement and marked `~`.

Measured with the least-privilege `agent` key: no docker socket access, no root, no `docker stats`. Per-container figures are read directly from `/sys/fs/cgroup/system.slice/docker-*.scope/` and matched to container names by comparing cgroup creation timestamps against the uptimes in `sudo vps status` (and, for `techlib-app-1`, by its `agent/server.py` cmdline).
