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

*(Populated after native backport verification and PR submission.)*
