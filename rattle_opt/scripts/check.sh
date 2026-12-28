#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RATTLE_OPT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
RATTLE_DSP="${RATTLE_DSP:-/home/offlineartisan/rattle}"
export RATTLE_BAZEL_DISK_CACHE="${RATTLE_BAZEL_DISK_CACHE:-$HOME/.cache/rattle-bazel-disk-cache}"

cd "${RATTLE_OPT_DIR}"

echo "=== 1. Bazel proofs & tests (0 axioms, #![total]) ==="
bazel test --disk_cache="${RATTLE_BAZEL_DISK_CACHE}" \
    @rattle_dsp_proofs//dsp_core:dsp_core_test \
    //base/... \
    //opt/...

echo "=== 2. Build bridge & shared library ==="
bazel build --disk_cache="${RATTLE_BAZEL_DISK_CACHE}" \
    //:harpoon_bridge \
    //:libharpoon_rattle.so

echo "=== 3. Check 0 axioms in rattle_opt/ ==="
if grep -rnE '^\s*axiom\b|\baxioms\s*=' base/ opt/ src/ proofs/ 2>/dev/null; then
    echo "FAIL: found axiom declaration in rattle_opt/"
    exit 1
fi
echo "PASS: 0 axioms"

echo "=== 4. Copy .so & check 0 ud2 traps across exported symbols ==="
mkdir -p build
cp -f bazel-bin/libharpoon_rattle.so build/libharpoon_rattle.so

SYMS=(
    harpoon_resolve_displayed_base
    harpoon_resolve_displayed_opt
    harpoon_strip_prefix_path_base
    harpoon_strip_prefix_path_opt
)
for sym in "${SYMS[@]}"; do
    disasm="$(objdump -d --disassemble="${sym}" build/libharpoon_rattle.so)"
    if ! echo "${disasm}" | grep -q "<${sym}>:"; then
        echo "FAIL: symbol ${sym} missing from libharpoon_rattle.so"
        exit 1
    fi
    ud2_count="$(echo "${disasm}" | grep -cE '\bud2\b' || true)"
    echo "  ${sym}: ud2=${ud2_count}"
    if [ "${ud2_count}" -ne 0 ]; then
        echo "FAIL: ud2 trap found in ${sym}"
        exit 1
    fi
done
echo "PASS: 0 ud2 traps across all exported symbols"

echo "=== 5. Duplicate proof scan against dsp_core ==="
python3 "${RATTLE_DSP}/docs/dsp/tools/dup_scan.py" --min 2 --extra .

echo "=== 6. Direct Python ctypes FFI parity ==="
python3 python_harness/test_rattle_ffi.py

echo "=== ALL RATTLE_OPT CHECKS PASSED ==="
