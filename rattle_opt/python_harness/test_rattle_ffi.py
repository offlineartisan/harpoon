#!/usr/bin/env python3
"""Direct Python ctypes FFI parity harness for libharpoon_rattle.so.

Verifies 0-mismatch parity across:
1. harpoon_resolve_displayed_base (C FFI, O(N^2) proved Rattle baseline)
2. harpoon_resolve_displayed_opt  (C FFI, O(N) proved Rattle optimized)
3. Independent Python reference modeling upstream lua/harpoon/list.lua
4. harpoon_strip_prefix_path_base vs harpoon_strip_prefix_path_opt vs Python ref
"""

import ctypes
import os
import random
import sys

NEW_ITEM = 0xFFFFFFFF


def load_lib():
    so_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "build",
        "libharpoon_rattle.so",
    )
    if not os.path.exists(so_path):
        print(f"ERROR: shared library not found at {so_path}", file=sys.stderr)
        sys.exit(1)
    lib = ctypes.CDLL(so_path)

    lib.harpoon_resolve_displayed_base.argtypes = [
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_size_t,
    ]
    lib.harpoon_resolve_displayed_base.restype = ctypes.c_size_t

    lib.harpoon_resolve_displayed_opt.argtypes = [
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_size_t,
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_size_t,
    ]
    lib.harpoon_resolve_displayed_opt.restype = ctypes.c_size_t

    lib.harpoon_strip_prefix_path_base.argtypes = [
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
        ctypes.c_uint8,
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
    ]
    lib.harpoon_strip_prefix_path_base.restype = ctypes.c_size_t

    lib.harpoon_strip_prefix_path_opt.argtypes = [
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_size_t,
        ctypes.c_uint8,
    ]
    lib.harpoon_strip_prefix_path_opt.restype = ctypes.c_size_t
    return lib


def ref_resolve_displayed(old_disp, new_disp):
    out = [0] * len(new_disp)
    changes = 0
    for i, v in enumerate(new_disp):
        if v == 0:
            out[i] = 0
            continue
        found = 0
        for j, ov in enumerate(old_disp):
            if ov == v:
                found = j + 1
                break
        if found == 0:
            out[i] = NEW_ITEM
            changes += 1
        else:
            if found in out[:i]:
                out[i] = 0
            else:
                out[i] = found
            if (found - 1) != i:
                changes += 1
    return out, changes


def ref_strip_prefix(buf: bytes, root: bytes, sep: int) -> bytes:
    if len(root) > 0 and len(buf) > len(root) + 1:
        if buf[: len(root)] == root and buf[len(root)] == sep:
            return buf[len(root) + 1 :]
    return buf


def u32_buf(vals):
    arr = (ctypes.c_uint32 * max(len(vals), 1))()
    for i, v in enumerate(vals):
        arr[i] = v
    return arr


def u8_buf(data: bytes):
    arr = (ctypes.c_uint8 * max(len(data), 1))()
    for i, b in enumerate(data):
        arr[i] = b
    return arr


def check_resolve_case(lib, old_disp, new_disp, vocab, label):
    old_arr = u32_buf(old_disp)
    new_arr = u32_buf(new_disp)
    out_base = (ctypes.c_uint32 * max(len(new_disp), 1))()
    out_opt = (ctypes.c_uint32 * max(len(new_disp), 1))()
    # Poison scratch buffers to prove opt initializes everything cleanly.
    first_idx = (ctypes.c_uint32 * vocab)(*([0xDEADBEEF] * vocab))
    seen = (ctypes.c_uint8 * max(len(old_disp), 1))(*([0xA5] * max(len(old_disp), 1)))

    c_base = lib.harpoon_resolve_displayed_base(
        old_arr, len(old_disp), new_arr, len(new_disp), out_base, len(new_disp)
    )
    c_opt = lib.harpoon_resolve_displayed_opt(
        old_arr,
        len(old_disp),
        new_arr,
        len(new_disp),
        vocab,
        first_idx,
        vocab,
        seen,
        max(len(old_disp), 1),
        out_opt,
        len(new_disp),
    )
    ref_out, ref_c = ref_resolve_displayed(old_disp, new_disp)
    got_base = [out_base[i] for i in range(len(new_disp))]
    got_opt = [out_opt[i] for i in range(len(new_disp))]

    if got_base != ref_out or c_base != ref_c:
        raise AssertionError(
            f"[{label}] base mismatch: got=({got_base}, {c_base}) ref=({ref_out}, {ref_c})"
        )
    if got_opt != ref_out or c_opt != ref_c:
        raise AssertionError(
            f"[{label}] opt mismatch: got=({got_opt}, {c_opt}) ref=({ref_out}, {ref_c})"
        )


def check_strip_case(lib, buf: bytes, root: bytes, sep: int, label: str):
    b_arr = u8_buf(buf)
    r_arr = u8_buf(root)
    scratch = (ctypes.c_uint8 * (len(root) + 2))()
    out_base = (ctypes.c_uint8 * max(len(buf), 1))()

    n_base = lib.harpoon_strip_prefix_path_base(
        b_arr, len(buf), r_arr, len(root), sep, scratch, len(root) + 2, out_base, max(len(buf), 1)
    )
    off_opt = lib.harpoon_strip_prefix_path_opt(b_arr, len(buf), r_arr, len(root), sep)

    got_base = bytes(out_base[i] for i in range(n_base))
    got_opt = buf[off_opt:]
    ref = ref_strip_prefix(buf, root, sep)

    if got_base != ref:
        raise AssertionError(f"[{label}] strip base mismatch: got={got_base!r} ref={ref!r}")
    if got_opt != ref:
        raise AssertionError(f"[{label}] strip opt mismatch: got={got_opt!r} ref={ref!r} off={off_opt}")


def main():
    lib = load_lib()

    # 1. Deterministic edge cases for resolve_displayed
    edge_cases = [
        ("empty_both", [], [], 4),
        ("empty_old", [], [0, 1, 2, 1], 4),
        ("empty_new", [1, 2, 3], [], 4),
        ("all_blanks", [0, 0, 0], [0, 0, 0, 0], 4),
        ("exact_unchanged", [1, 2, 3, 4], [1, 2, 3, 4], 8),
        ("duplicates_in_old_and_new", [1, 2, 0, 1], [2, 0, 1, 1, 3, 2], 8),
        ("duplicate_new_items_preserved", [1], [5, 5, 1, 1], 8),
        ("reverse_order", [1, 2, 3, 4, 5], [5, 4, 3, 2, 1], 8),
        ("sparse_holes_shift", [0, 0, 3], [0, 0, 0, 3], 8),
    ]
    for label, old_d, new_d, vocab in edge_cases:
        check_resolve_case(lib, old_d, new_d, vocab, label)

    # 2. Randomized fuzzing for resolve_displayed (1000 cases, up to N=250)
    rng = random.Random(20261228)
    for t in range(1000):
        vocab = rng.randint(2, 64)
        old_len = rng.randint(0, 80 if t < 900 else 250)
        new_len = rng.randint(0, 80 if t < 900 else 250)
        old_d = [rng.randint(0, vocab - 1) for _ in range(old_len)]
        new_d = [rng.randint(0, vocab - 1) for _ in range(new_len)]
        check_resolve_case(lib, old_d, new_d, vocab, f"rand_{t}")

    # 3. Deterministic edge cases for strip_prefix_path
    strip_cases = [
        ("unix_nested", b"/home/user/proj/lua/harpoon/list.lua", b"/home/user/proj", ord("/")),
        ("unix_direct_child", b"/home/user/proj/a.lua", b"/home/user/proj", ord("/")),
        ("unix_exact_root", b"/home/user/proj", b"/home/user/proj", ord("/")),
        ("unix_root_plus_sep_only", b"/home/user/proj/", b"/home/user/proj", ord("/")),
        ("unix_sibling_prefix", b"/home/user/proj_other/a.lua", b"/home/user/proj", ord("/")),
        ("unix_external", b"/tmp/other.lua", b"/home/user/proj", ord("/")),
        ("unix_empty_buf", b"", b"/home/user/proj", ord("/")),
        ("unix_empty_root", b"/home/user/proj/a.lua", b"", ord("/")),
        ("unix_root_slash", b"/etc/hosts", b"/", ord("/")),
        ("win_nested", b"C:\\Users\\dev\\proj\\init.lua", b"C:\\Users\\dev\\proj", ord("\\")),
        ("win_sibling", b"C:\\Users\\dev\\proj2\\init.lua", b"C:\\Users\\dev\\proj", ord("\\")),
    ]
    for label, buf, root, sep in strip_cases:
        check_strip_case(lib, buf, root, sep, label)

    # 4. Randomized fuzzing for strip_prefix_path (500 cases)
    alphabet = b"abc/_-."
    for t in range(500):
        rlen = rng.randint(0, 24)
        root = bytes(rng.choice(alphabet) for _ in range(rlen))
        if rng.random() < 0.5:
            suffix_len = rng.randint(0, 24)
            suffix = bytes(rng.choice(alphabet) for _ in range(suffix_len))
            sep = ord("/") if rng.random() < 0.8 else ord("\\")
            buf = root + bytes([sep]) + suffix
        else:
            blen = rng.randint(0, 40)
            buf = bytes(rng.choice(alphabet) for _ in range(blen))
            sep = ord("/")
        check_strip_case(lib, buf, root, sep, f"strip_rand_{t}")

    print(
        "PASS: 1009 resolve_displayed cases + 511 strip_prefix_path cases "
        "(0 mismatches across Rattle base, Rattle opt, and Python reference)"
    )


if __name__ == "__main__":
    main()
