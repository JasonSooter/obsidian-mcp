# Task register — durable, permanent record

**Why this file exists:** the Claude Code session task list is **not file-backed**. A task
created with `TaskCreate` and never written here is gone at `/clear` or session end. This
file is the durable copy. Rehydrate the session list from it; never the reverse.

Started 2026-11-01 with tasks moved from the
[home-media-server](https://github.com/JasonSooter/home-media-server) register, which
deploys this server; each row names its old ID there. Code work for this server is tracked
here; hosting it (compose, Tailscale, secrets on the box) stays in home-media-server.

**Next ID: T-009**

---

## 🎯 Priority

None set. Pick from the register.

---

## Register

| ID | Status | Subject | Detail |
|----|--------|---------|--------|
| T-001 | open | Port obsidian-mcp from Python to TypeScript | **Why:** Jason reads TypeScript far more easily than Python (asked 2026-09-26). Run on the current Node LTS in Docker (`node:<lts>-slim` pinned by digest). Official MCP TypeScript SDK; `gray-matter`/`yaml` for frontmatter; OpenTelemetry JS with the same attribute names so the Grafana dashboards and alerts keep working. **Order:** (1) port `tests/test_core.py` (~950 lines) to `node:test` first, so it is the spec; (2) port the modules bottom-up: `vault` → `notes`/`links`/`search` → `journal` → `quartz` → tools → server; (3) do OAuth (`oauth/provider`, `store`, `totp`, `login`) last and most carefully. **Must not change:** tool names, input schemas and result shapes (so connected clients notice nothing); the formats of the version journal, the OAuth store and the publish state, which a new server must read as-is. Cut over by changing the compose service in home-media-server; roll back to the previous image. Probably 3–4 PRs. (Was home-media-server T-045.) |
| T-002 | open | Decide `AuthSettings.validate_token_resource` before mcp SDK 3.0 | Every server logs `MCPDeprecationWarning: AuthSettings.validate_token_resource is not set`. In mcp SDK 3.0 it defaults to True whenever `resource_server_url` is set. The providers already store and return the token's `resource` (pending login → authorization code → token store → refresh → `AccessToken(resource=...)`), so the open question is whether that stored value matches what the SDK will check. Verify that in all three repos together (anki-mcp, obsidian-mcp, ynab-mcp; the OAuth code is shared), then set the flag explicitly rather than inherit 3.0's default. No work started; checked 2026-11-01: not set anywhere. (Was home-media-server T-060.) |
| T-003 | blocked | Local (stdio) mode + Fly.io template | **Deferred by Jason 2026-09-26** ("skip that for now"). Serverless (Vercel, Lambda, Workers) doesn't fit either server as built: anki-mcp needs a persistent disk, a single writer and Anki's Rust-backed Python library; obsidian-mcp needs the vault on disk. The easiest paths for others: (1) stdio mode for Claude Desktop (a few lines each: both build an `MCPServer` and serve `streamable_http_app()`; stdio would serve the same server over stdio, and skips OAuth); (2) a Fly.io/Railway template with one volume and max 1 instance. A Workers version of obsidian-mcp would need a storage-API redesign; revisit during the TypeScript port. Applies to anki-mcp and obsidian-mcp. (Was home-media-server T-054.) |
| T-004 | done | Publish the hero link-preview re-renders | #14 (2026-11-01) fixed black hero PNGs: resvg ignores CSS `var()`, so every v2 hero's preview rendered black; `RENDER_VERSION` 2 forces a re-render. A dry run on 2026-11-01 ~19:00Z staged **983 PNG updates** (renders cached) but also 15 `missing` hero SVGs and 14 PNG removals, because the map routine was mid-run, deleting and re-uploading heroes. **Next:** when the routine's `run_lock` in `Places/_Map Scan Progress.md` is clear, run `publish_site` (dry run): expect ~983 PNG updates and `changes.attachments.missing_count` 0: the Airstream factory and Auschwitz heroes were remade through `commit_heroes` (audit log, first entry 2026-11-01 20:18Z). `changes.attachments.missing_count` is the length of `changes.attachments.missing`, so any nonzero count is a published note referencing an absent file: a real problem. Then publish with the owner's OK. Live call takes minutes; the first run on 2026-11-01 lost its MCP transport mid-call, and the rerun answered from cache. **Done 2026-11-04, by the map routine:** its own `publish_site` runs (site commits 2026-11-02 16:07Z → 2026-11-04 01:31Z) carried the re-rendered PNGs. A dry run on 2026-11-04 ~19:58Z with the lock clear showed 0 changes, `changes.attachments.missing_count` 0, 2,079 PNGs cached; live `/attachments/places/kandahar.png` is a 151 KB full render (was 5 KB, all black). |
| T-005 | done | Map routine adopts the hero tools | #15/#16 (deployed 2026-11-01, 7e4785e) added `start_hero_job` / `hero_job_status` / `get_hero` / `commit_heroes`; smoke test on the server: one hero in 13.8 s, contact sheet through the connector. **Owner:** paste the tool reference (in the 2026-11-01 handoff log) into a Claude Desktop chat with the scheduled task and give it OK to update its instructions. **Verify:** next run's progress note mentions start_hero_job/commit_heroes rather than "Dropbox delete + create_file", and the server audit log has `commit_heroes` entries. Known: Amazon rainforest needs `region: true` (Nominatim doesn't classify it as a region). **Done 2026-11-02:** the routine has used the hero tools for several runs (progress note: "Heroes via the server tools (start_hero_job / hero_job_status / commit_heroes with set_image)"; Airstream factory and Auschwitz remade), and the box's `/state/audit.log` has 2,479 `commit_heroes` entries (2026-11-01 20:18Z → 2026-11-02 20:54Z). |
| T-006 | in-progress | Grafana MCP alert noise + Funnel drops (work lives in home-media-server) | Raised 2026-11-06 by Jason ("continuing to get emails about grafana alerts for the mcps"). Code and register for this live in **home-media-server** (T-124, T-136 there); this row only tracks the follow-up from this directory. **Done:** hms #176 merged + deployed 2026-11-06 (`MCP not functioning` pages only on 15 min of all-bad runs, >= 4 runs; `failStreakToRestart` 2->5; live). Root cause found: Funnel ingress nodes are DERP-only, and drops followed each node's home-DERP flips (fra/ams/nue). A/B: pinned ynab 1/17,052 failed probes vs ~60 for each control. All three nodes pinned to fra live on 2026-11-08 05:24Z (in memory only). **Open:** hms PR #181 (watchdog re-pins after any tailscaled restart; host via tailscale operator set to the checkout owner, already set on the box; unit sandboxed with NoNewPrivileges; new warning rule `MCP relay not pinned`, already live). Both Copilot threads fixed (`34eeefc`, `fd6a578`) and resolved. **Next:** Jason merges #181 -> confirm auto-deploy `ok` line, `install.sh` ran, `systemd-analyze security mcp-watchdog` improved, records show `pin=ok`. Then a week of watchdog data with near-zero non-ok runs closes hms T-124. **2026-11-08 08:13 CET: #181 deployed** (merge `76bfdd8`, rolled out with `654c7fd`: `ok 654c7fd … ran mcp-watchdog, rip-postprocess installers`). Installed unit has the sandbox; `systemd-analyze security` 9.2 → 7.5; operator set; Loki shows `pin=ok relay=fra` for all three (8 runs each in 20 min); timer active, last run Result=success. Only the week-long check remains. **2026-11-10:** a paged outage 02:24–02:43Z hit all three MCPs with the pin intact (`pin=ok relay=fra`, `derp_home_change 0`): not a home-DERP flip, likely Tailscale-side fra DERP/Funnel. See the time-bound check. |
| T-007 | done | Place heroes: polar and 180°-crossing maps | Beringia repro 2026-11-08 (Jason). **Root causes:** (1) polar sea disc used inline `style="fill:var(--sea)"`, which `render.resolve_css_vars` never rewrites → black in PNGs; (2) polar land came from sane-topojson world_50m: `_topo()` raised on empty polygons (RUS, FJI) and dropped them, and the file omits every polygon crossing 180° (no Chukotka); (3) no clipping to the panel; (4) equirect views past ±180° only queried [-180,180]. **Fixed:** obsidian-mcp #20 (new `hero/geo.py`: continuous longitude, `qv()`/`land()` in `generator.py`, `polar_map()` clip-on-sphere → project → clip-in-pixels; globe patches emptied countries from NE10; optional: venue pin labels off by default + `pin_label: true` accepted, subtitle skips sub-city units, venue outline that is the parent rejected) and #22 (world-scale inset clamped to one world, land+borders only). Deployed via home-media-server #183 (dc7ab08). Controls byte-identical. Tests: `tests/test_hero_geo.py`; case renders: `scripts/render_hero_cases.py`. |
| T-008 | open | Finish the post-#20 hero redo | Scan 2026-11-08 of all 2,422 vault heroes (scale bar + coords): 15 affected by the fill/180° bug. **Committed** 2026-11-08 08:35 CET via `commit_heroes` from job `20261108T082611-6b1c85` (12): South Pole station, Antarctica, West Antarctica (half 6, not job's 10), Wrangel Island, Lomaloma, Naqelewai, Tonga, Stewart River, Great Pacific Garbage Patch, Australia (job rebuilt from SVG: query Australia, region, half 23.85, subtitle Oceania), China, Japan; subtitles pinned to the published text. **Remaining:** (a) once home-media-server #186 is merged and the container label reads `a10c421`, re-render Point Nemo (half 8, subtitle South Pacific Ocean, icon newspaper, alias Oceanic pole of inaccessibility) and South Pacific Gyre (half 20, same subtitle/icon), expect ~22 KB / ~47 KB, show previews, commit on Jason's OK; (b) Beringia: **Jason re-commits it himself** (preview in the job above, 30 KB). Job inputs for all 15 come from the server's past `jobs.json` files under `/state` (search by name). |

---

## 📌 Standing facts that save re-derivation

- **Handoff store in git:** `TASKS.md` is committed; `HANDOFF-*.md` logs and `NEXT-SESSION-PROMPT.md` are gitignored (5af413d). Repo is PUBLIC: no personal or infra details in the committed register.

- The OAuth code is shared by anki-mcp, obsidian-mcp and ynab-mcp: fix bugs in all three.
- **resvg ignores CSS custom properties.** Any SVG styled with `var(--x)` renders those fills and strokes as nothing. `render.resolve_css_vars` substitutes a theme first; bump `RENDER_VERSION` whenever render output changes for the same SVG, or cached PNGs are reused.
- **Hero map data** is built on first use into `<state>/hero/data` (311 MB). Downloads are slow on a home connection (~300 KB/s from GitHub, about 20 min); it persists, so this happens once.
- **Quartz Syncer won't delete frontmatter-only images by itself.** Read from Syncer 2.2.0's
  source on 2026-11-01: it counts an image as published only when a note's *body* embeds it,
  so images referenced only from frontmatter (`image:`, `socialImage:`) show up as "Unlinked
  media" in the Advanced tab of its publication center. They are deleted only if someone
  selects them there and clicks delete, runs Syncer's orphan clean with `force`, or turns on
  "Automatically clean orphaned media" (off by default; it also skips itself when more than
  80% of media look orphaned). So: leave that setting off and don't bulk-delete Unlinked media.
- **The map routine publishes the site itself** (`publish_site` at the end of each run; site commits authored "obsidian-mcp: Map routine …"). Anything that only needs a publish reaches the site on its next run; no separate publish is needed.
- **Where to check the routine:** `Places/_Map Scan Progress.md` is ~1.3 MB, so `vault_read` spills it to a file; read just `.frontmatter.run_lock` / `last_run` with `jq`. An empty `run_lock` means no run is in progress. The server's audit log is `/state/audit.log` inside the `obsidian-mcp` container (one JSON line per write, with `tool`).
- **`publish_site` result shape:** attachment results are nested: `changes.attachments.{added,updated,removed,missing}` and their `*_count`; there is no `changes.missing`.

- **MCP Funnel drops = home-DERP flips (2026-11-07).** Funnel ingress nodes have no endpoints, so all Funnel traffic is DERP-relayed to the node's home region. `tailscale debug force-prefer-derp 4` pins fra but lives in tailscaled memory only: any restart, recreate or reboot clears it. The host tailscaled needs operator (or root) for debug commands. See home-media-server T-124.

- **Hero renders can be byte-compared locally.** Copy `ne10.pkl`, `cities.json`, `world_110m.json` (and `landmark_cache.json`) from the container's `/state/hero/data` into a scratch dir, then `HERO_DATA=<dir> uv run python scripts/render_hero_cases.py OUT --http-cache <dir>` (SVG + dark/light PNG + `summary.json`). The HTTP cache makes reruns deterministic; old code renders via `git archive <ref> src` into a scratch tree. `--only X` overwrites `summary.json`.
- **Deploying obsidian-mcp = bumping the digest in home-media-server's `docker-compose.yml`** (`ghcr.io/jasonsooter/obsidian-mcp:main@sha256:…`); `docker compose pull` alone re-pulls the pinned old image. Renovate usually opens the bump; when it hasn't, a one-line PR (#164, #183, #186) auto-deploys on merge. Check the container's `org.opencontainers.image.revision` label afterwards.
- **A hero SVG carries its coordinates** (`<text class="co">lat, lng</text>`) **and scale** (scale bar px + km label → half): enough to find which published heroes a renderer change touches without re-rendering.

---

## ⚠️ False premises and method traps

- **`git checkout <file>` to undo a temporary edit throws away every uncommitted change in that file**, including the fix you were testing. Copy the file aside, mutate, then copy it back (2026-11-01: a whole render fix was lost once this way).
- **Never post "fixed in <sha>" from a command chain that also commits.** A signing failure (1Password locked) leaves HEAD on the old commit while the chain carries on; one review reply named the wrong SHA. Check the commit landed before replying.
- **zsh does not word-split `$var`** (`set -- $r` sets one argument); use `${=r}` or explicit lists. **npm 12** refuses git-hosted dependencies by default; `npm ci --allow-git=all` for repos whose lockfile pins one by commit.
- **Ignored files are expendable to git.** A checkout that brings a tracked file to a path
  you keep ignored (`.git/info/exclude`) overwrites the ignored copy without warning. That
  is how a session-local register at this file's path was lost on 2026-11-01. Never keep
  durable state at a path the repo might later track.
- **Copilot reviews only the commit a PR had when its review started.** Commits pushed afterwards are not re-reviewed (#18: the first round's flaw survived into the second commit). Re-check later commits yourself before merging.
- **Wrong:** the MCP Funnel drops affect only obsidian, look like 'TCP accepted, no TLS', and come from the sidecar or netstack. **Actually:** all three MCPs drop (anki on host tailscaled too), most failed probes never complete TCP, and the cause is home-DERP flips. *(verified 2026-11-07 by journal analysis and an A/B pin)*
- **Wrong:** restarting a Tailscale sidecar heals a Funnel drop. **Actually:** restarted episodes lasted as long as unrestarted ones (median 4.3 vs 4.0 min) and 11 of 21 ended 'still failing', which was what paged. *(verified 2026-11-06)*
- **zsh:** `S="ssh -o ..."; $S cmd` fails with 'command not found' (no word-splitting); write the ssh command out. A `cat > file` with no input in a compound command hangs until timeout.

- **Wrong:** polar heroes swap land and sea because the ±180° land isn't clipped. **Actually:** the black is an inline `var()` resvg can't resolve, and the "cut-outs" were Alaska alone: Russia was missing from the data (sane-topojson). Look at which shapes are present before theorising about fill rules. *(verified 2026-11-08)*
- **Simplifying in lon/lat before projecting flattens curves:** a parallel or a meridian border is straight in lon/lat, so DP drops its vertices and it projects as a chord. Re-densify (`shapely.segmentize`) after simplifying. Likewise simplify *after* merging pieces split at 180°, or their shared edge stops matching and leaves a sliver. *(verified 2026-11-08)*
- **`PYTHONPATH=<old tree>/src` does not override the editable install for pytest** in this repo: a "fails on main" check passed falsely. Swap the file in place (copied aside) instead. *(verified 2026-11-08)*

---

## 🗓️ Time-bound checks

- ✅ **T-006: home-media-server PR #181 deployed** — done 2026-11-08 08:13 CET, all checks passed (see the T-006 row).
- **T-006: close home-media-server T-124** — not before 2026-11-15 (a week after pinning). Count non-ok watchdog runs per MCP since 2026-11-08 05:24Z; expect near zero, with `pin` never `failed`.
- **T-006 episode 2026-11-10 02:24–02:43Z (paged):** all three MCPs, all ingresses, no TLS handshake (curl exit 35); `pin=ok relay=fra` throughout, and the obsidian incident snapshot shows `derp_home_change 0`, `self_online=false`, `magicsock_send_derp_dropped 42`. Box internet stayed up (other services shipped logs, no warnings). So **not** a home-DERP flip: likely a Tailscale-side fra DERP / Funnel outage. Restarts again did not help. Count it separately in the week-long check; if such episodes recur, pinning cannot fix them.
