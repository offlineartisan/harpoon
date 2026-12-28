# Target Sheet: `ThePrimeagen/harpoon` (`harpoon2`)

## 1. Repository & Upstream Policy

- **Upstream URL:** `https://github.com/ThePrimeagen/harpoon`
- **Fork URL:** `https://github.com/offlineartisan/harpoon`
- **Base branch:** `harpoon2` (HEAD `87b1a35`, "Merge pull request #668 from searleser97/allow_data_to_use_partial_config_key_fn")
- **License:** MIT (`LICENSE` at repo root, Copyright (c) 2020 ThePrimeagen). All target files under `lua/harpoon/` inherit the repo MIT license; zero copyleft dependencies or files. `rattle-opt` may be published publicly on the fork (`offlineartisan/harpoon`).
- **AI policy:** None stated in repository (`CONTRIBUTING.md` does not exist; `README.md` has no AI policy or issue-first gate). We follow `rattlecage-pr` standard AI disclosure.
- **Formatting & linting gates (`.github/workflows/`):**
  - Formatter: `stylua --check lua/ --config-path=.stylua.toml` (`column_width = 80`, `line_endings = "Unix"`, `indent_type = "Spaces"`, `indent_width = 4`, `quote_style = "AutoPreferDouble"`).
  - Linter: `luacheck lua/ --globals vim` with `.luacheckrc` (`std = luajit`, `read_globals = { "vim" }`).
  - Unit tests: `make test` (`nvim --headless --noplugin -u scripts/tests/minimal.vim -c "PlenaryBustedDirectory lua/harpoon/test/ {minimal_init = 'scripts/tests/minimal.vim'}"`), CI matrix runs Neovim `v0.9.0` and `nightly` on `ubuntu-22.04` with `plenary.nvim`.
- **Coding conventions:**
  - LuaJIT / Lua 5.1 compatible (`vim.loop.cwd()` is used across the repo; do not break Neovim 0.9 compatibility).
  - 4-space indentation, double quotes, 80-column max width, `local` module helpers, LuaLS `---@param` annotations.
- **Work in flight (open PRs against `harpoon2`):**
  - `#718`: Fix buffers opened first time marked dirty (`select` / `bufload`) — no overlap.
  - `#706`: CI workflow package download path — no overlap.
  - `#685`: Cursor position restore refactor in `select` / `update_harpoon_item_position` — different concern (bugfix for `select` cursor restore); does not add unchanged-cursor guard or fast path `normalize_path`.
  - `#679`: Standardise index selection & navigation (`next`/`prev`/`select`) — no overlap.
  - `#678`: Replace deprecated vim APIs — no overlap.
  - `#533`, `#481`: Older open PRs on cursor saving / path normalization (2024) — do not include unchanged-cursor guard, fast path `normalize_path`, hoisted `VimLeavePre`, O(N) `resolve_displayed`, or zero-alloc `is_white_space`.

## 2. Intended Execution Environments & Build Matrix

| Target / Preset | Hot-Path Backend | Runtime / Arch | Default FP Contraction | Stack Constraints | Verification Method |
|---|---|---|---|---|---|
| Neovim (Linux x86-64) | LuaJIT 2.1 (embedded in `nvim`) | Neovim headless + `plenary.nvim` / x86-64 Linux | N/A (integer/string/table Lua logic) | Standard LuaJIT stack | Native (`nvim --headless` + Plenary busted + CPU-0 pinned bench) |
| Neovim (macOS / ARM64 / Windows) | LuaJIT 2.1 (portable Lua 5.1) | Same Lua source; `Path.path.sep` is `"/"` on Unix, `"\\"` on Windows | N/A | Standard LuaJIT stack | Pure Lua; Windows separator branch covered by unit tests with explicit `sep` logic |
| Rattle proof & C FFI reference | `libharpoon_rattle.so` (`-O3`, whole-program) | Rattle + Rust nightly 2026-08-15 / x86-64 Linux | N/A (integer/byte slice proofs) | Flat stack, 0 heap alloc | Native Bazel proof + `objdump` + Python `ctypes` FFI parity |

## 3. Configuration Options

| Option | Default | Effect on output | Effect on speed or memory | Upstream tests that build it |
|---|---|---|---|---|
| `default.BufLeave` | Updates `item.context.{row,col}` & emits `POSITION_UPDATED` | Identical saved position; skips redundant `POSITION_UPDATED` emit when cursor unchanged | Eliminates synchronous disk JSON read+write on every unchanged `BufLeave` | `harpoon_spec.lua` ("when we change buffers we update the row and column") |
| `default.equals` | Compares `a.value == b.value` (nil-safe) | Exact same equality semantics; custom `equals` supported via fallback | Enables O(1) `seen_values` hash lookup in `resolve_displayed` under default `equals` | `list_spec.lua` (default & custom `equals`) |
| `default.display` | `item.value` | Unchanged; custom `display` supported | O(1) `first_displayed` hash lookup regardless of `display` function | `list_spec.lua` (`decode`, `resolve_displayed`) |
| `settings.save_on_toggle` | `false` | Unchanged | Saves via `resolve_displayed` on menu toggle | `ui_spec.lua` |
| `settings.sync_on_ui_close` | `false` | Unchanged | Calls `harpoon:sync()` on UI close | `ui_spec.lua` |

## 4. Shipped-Build Impact Truth Table

| File | Shipped Callers | Impact |
|---|---|---|
| `lua/harpoon/config.lua` | `BufLeave` autocmd (every buffer switch in Neovim!), `create_list_item` | Skips disk sync when cursor unchanged on `BufLeave`; fast path in `normalize_path` avoids `Path:new` + regex `gsub` on clean paths |
| `lua/harpoon/init.lua` | `VimLeavePre` autocmd on Neovim exit | Syncs to disk once on `VimLeavePre` instead of once per list (`O(K^2)` encodings -> `O(K)` and `K` disk writes -> `1`) |
| `lua/harpoon/list.lua` | `BufLeave` (`get_by_value`), `HarpoonUI:save()` (`resolve_displayed`) | Removes per-call table+closure in `get_by_value`; lowers `resolve_displayed` from O(N²) to O(N) under default/nil `equals` |
| `lua/harpoon/utils.lua` | `resolve_displayed` (`is_white_space`), `ui.lua` | Zero-allocation `str:find("%S") == nil` instead of `str:gsub("%s", "") == ""` |

## 5. Exactness Contract

- **Regime A (Exact discrete equivalence):**
  - `resolve_displayed`: exact slot-by-slot output (`new_list[1..length]`, `self._length`) and `LIST_CHANGE` emission parity against upstream `87b1a35` across blanks, duplicates, reorders, additions, deletions, nil holes, and custom `equals`.
  - `normalize_path`: exact string output parity against `Path:new(buf_name):make_relative(root)` across in-root paths, nested paths, identical path (`"."`), trailing slashes, double slashes, URIs (`scheme://`), external paths, empty buffer names, and root `"/"`.
  - `is_white_space`: exact boolean parity against `str:gsub("%s", "") == ""` for all byte strings.
  - `BufLeave`: updates `item.context.{row,col}` and emits `POSITION_UPDATED` iff `row` or `col` actually changed.
  - `VimLeavePre`: executes every list's `VimLeavePre` hook and calls `self:sync()` once when at least one list exists (0 times when no lists exist, matching upstream).
- **Two references:**
  1. Unmodified upstream `ThePrimeagen/harpoon` at `87b1a35` (compatibility oracle).
  2. Independent Python/Rattle specification in `rattle_opt/base/specs/Lib.antt` and `rattle_opt/python_harness/test_rattle_ffi.py`.

## 6. Role of Rattle

- **x86-64 Linux:** Proves total equivalence (`#![total]`, 0 axioms, 0 `ud2` traps) of `resolve_displayed_opt` vs `resolve_displayed_base` and `strip_prefix_path_opt` vs `strip_prefix_path_base` against shared AnTT specifications, verified via `libharpoon_rattle.so` direct Python `ctypes` FFI parity.
- **Shipped Neovim plugin:** Pure Lua patch in `lua/harpoon/{config,init,list,utils}.lua` with zero Rattle/Bazel/C dependencies.
