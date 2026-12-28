# Flow Ledger: `ThePrimeagen/harpoon` (`harpoon2`)

## 1. Project Rules & Policy Audit (`rattlecage-pr` §1)

- **Effective license:** MIT (`LICENSE` at repo root, Copyright (c) 2020 ThePrimeagen). All touched Lua files (`lua/harpoon/{config,init,list,utils}.lua`, `lua/harpoon/test/{harpoon_spec,list_spec}.lua`) inherit the repo MIT license; zero copyleft code or dependencies. `rattle-opt` may be published publicly on `offlineartisan/harpoon`.
- **AI policy:** None stated in repository (no `CONTRIBUTING.md`, no AI section in `README.md`). Using standard `rattlecage-pr` AI disclosure.
- **Issue / go-ahead requirement:** None stated. User explicitly authorized automatic upstream PR submission after fork staging and verification.
- **Base branch & PR template:** `harpoon2` (`87b1a35`). No `.github/pull_request_template.md` present; using `rattlecage-pr` §2 structure.
- **Required checks:**
  - `make test` (Plenary busted unit tests under `lua/harpoon/test/`, 31/31 baseline pass on NVIM v0.12.6 / LuaJIT 2.1.1795877850)
  - `.github/workflows/format.yml`: `stylua --check lua/ --config-path=.stylua.toml` (4-space indent, double quotes, 80-col width, Unix line endings)
  - `.github/workflows/lint.yml`: `luacheck lua/ --globals vim` with `.luacheckrc` (`std = luajit`, `read_globals = { "vim" }`)
- **Open / recent PRs touching same files:**
  - `#718` (`select`/`bufload` dirty buffer fix) — no overlap
  - `#706` (CI workflow) — no overlap
  - `#685` (`select` cursor restore / `update_harpoon_item_position` extraction) — no overlap with unchanged-cursor guard or `normalize_path` fast path
  - `#679` (nav index selection) — no overlap
  - `#678` (deprecated vim APIs) — no overlap
  - `#533`, `#481` (older 2024 cursor/path PRs) — no overlap with our performance changes

## 2. Host & Toolchain

- **Host CPU:** AMD Ryzen 9 7900X3D 12-Core Processor (x86_64, 24 threads; benchmarks pinned to CPU-0 via `taskset -c 0`)
- **Neovim / LuaJIT:** `NVIM v0.12.6` (`RelWithDebInfo`), `LuaJIT 2.1.1795877850`
- **Plenary:** `~/scratch/theprimeagen-deps/plenary.nvim`
- **Bazel:** `9.3.1` with `@rattle` and `@rattle_dsp_proofs//dsp_core`

## 3. Rattle Proof & Direct FFI Verdicts (`stage: rattle-opt`)

- **Crates proved (`#![total]`, 0 axioms):**
  - `//base:harpoon_base` (`first_index_linear`, `has_slot_linear`, `resolve_displayed_base`, `strip_prefix_path_base`) — `PASSED`
  - `//opt:harpoon_opt` (`resolve_displayed_opt`, `strip_prefix_path_opt`) — `PASSED`
  - `//:harpoon_bridge` (`harpoon_resolve_displayed_base`, `harpoon_resolve_displayed_opt`, `harpoon_strip_prefix_path_base`, `harpoon_strip_prefix_path_opt`) — `BUILT`
  - `@rattle_dsp_proofs//dsp_core:dsp_core_test` — `PASSED`
- **Codegen `ud2` audit (`objdump -d build/libharpoon_rattle.so`):**
  - `harpoon_resolve_displayed_base`: `0` `ud2`
  - `harpoon_resolve_displayed_opt`: `0` `ud2`
  - `harpoon_strip_prefix_path_base`: `0` `ud2`
  - `harpoon_strip_prefix_path_opt`: `0` `ud2`
- **Duplicate proof scan (`dup_scan.py --min 2 --extra .`):** 0 duplicates against `dsp_core`.
- **Direct Python `ctypes` FFI parity (`python3 python_harness/test_rattle_ffi.py`):**
  - `1009` `resolve_displayed` cases (9 deterministic edge cases + 1000 randomized up to `N = 250`) — **0 mismatches** across `rattle-base`, `rattle-opt`, and independent Python reference.
  - `511` `strip_prefix_path` cases (11 deterministic Unix/Windows edge cases + 500 randomized) — **0 mismatches** across `rattle-base`, `rattle-opt`, and independent Python reference.
- **Rattle planted-bug checks against `bazel build //opt:harpoon_opt`:**
  1. Overwrite `first_idx[v]` on duplicate (last-wins instead of first-wins) — **REJECTED** (`resolve_displayed_opt-build_first-preserved`).
  2. Skip `seen[orig_j]` duplicate suppression in `resolve_displayed_opt` — **REJECTED**.
  3. Off-by-one return offset `rlen` instead of `rlen + 1` in `strip_prefix_path_opt` — **REJECTED**.
  4. Restored clean sources and verified `bazel test --nocache_test_results //base/... //opt/...` — `2/2 PASSED`.

## 4. Native Lua Backport, Testing & Benchmarks

- **Topic branch:** `perf/bufleave-and-resolve-displayed` off `upstream/harpoon2` (`87b1a3506211538f460786c23f98ec63ad9af4e5`)
- **Head commit SHA:** `e566ece3943d032fd91a123da79b8cd498f6d2d6`
- **Pinned proof commit URL (HTTP 200 logged out):** `https://github.com/offlineartisan/harpoon/blob/b44f31a84d1b6ce8fe2bf4b8048493b491418547/rattle_opt/opt/src/lib.rt`
- **Staged fork draft PR:** `https://github.com/offlineartisan/harpoon/pull/1` (closed after exact diff match with upstream PR)
- **Upstream PR:** `https://github.com/ThePrimeagen/harpoon/pull/720` (`--base harpoon2 --head offlineartisan:perf/bufleave-and-resolve-displayed`)
- **Untificate step:** `lint_prose` / `lint_pr_text` MCP tools were not available in this session; title and body were checked manually against `rattlecage-pr` §2–§3 rules.

### Native tests & parity

- **Plenary busted suite (`make test` equivalent):** **37/37 PASS** (`logger_spec`: 3, `list_spec`: 12, `config_spec`: 1, `harpoon_spec`: 10, `ui_spec`: 11).
- **Randomized parity vs upstream `87b1a35`:** `500` `normalize_path` cases vs `plenary.path:make_relative` + `500` `resolve_displayed` cases (default, nil, and custom `equals`, checking `items`, `_length`, and `LIST_CHANGE` emit counts) — **0 mismatches**.
- **Native planted-bug checks against Plenary suite (6/6 caught RED):**
  1. `BufLeave_missing_guard` (`lua/harpoon/config.lua`) — **CAUGHT RED**
  2. `normalize_path_off_by_one` (`lua/harpoon/config.lua`) — **CAUGHT RED**
  3. `VimLeavePre_sync_per_list` (`lua/harpoon/init.lua`) — **CAUGHT RED**
  4. `resolve_displayed_last_wins` (`lua/harpoon/list.lua`) — **CAUGHT RED**
  5. `resolve_displayed_no_dedup` (`lua/harpoon/list.lua`) — **CAUGHT RED**
  6. `is_white_space_inverted` (`lua/harpoon/utils.lua`) — **CAUGHT RED**
- **Style & lint:** `stylua` and `luacheck` binaries were not installed locally; all modified lines audited for `<= 80` columns, 4-space indentation, double quotes, Unix LF, and zero unused/shadowed locals.

### Pinned CPU-0 interleaved benchmarks (`taskset -c 0`, 5 rounds, medians)

| Workload | Base (`87b1a35`) | Opt (`e566ece`) | Speedup |
|---|---:|---:|---:|
| `BufLeave` harpooned (cursor unchanged, us/call) | 78.761 | 1.280 | 61.55x |
| `BufLeave` harpooned disk syncs / 500 calls | 500 | 0 | 500 -> 0 |
| `BufLeave` unharpooned in-root (us/call) | 6.212 | 0.933 | 6.65x |
| `BufLeave` unharpooned external (us/call) | 6.097 | 1.098 | 5.55x |
| `resolve_displayed` N=10 no-sync (us/call) | 70.826 | 67.272 | 1.05x |
| `resolve_displayed` N=50 no-sync (us/call) | 100.901 | 77.472 | 1.30x |
| `resolve_displayed` N=200 no-sync (us/call) | 257.737 | 105.435 | 2.44x |
| `resolve_displayed` N=10 with-sync (us/call) | 172.053 | 171.785 | 1.00x |
| `resolve_displayed` N=50 with-sync (us/call) | 217.587 | 166.047 | 1.31x |
| `resolve_displayed` N=200 with-sync (us/call) | 379.702 | 178.956 | 2.12x |
| `VimLeavePre` K=4 lists (us/event) | 393.267 | 105.064 | 3.74x |
| `VimLeavePre` K=4 disk syncs / 50 events | 200 | 50 | 200 -> 50 |

