#ifndef HARPOON_RATTLE_H
#define HARPOON_RATTLE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define HARPOON_RATTLE_NEW_ITEM UINT32_MAX

/*
 * Baseline O(N^2) resolve_displayed slot mapper.
 * Preconditions:
 *   - old_disp_len < 4294967294
 *   - out_slot_len >= new_disp_len
 *   - non-NULL pointers when corresponding length > 0; out_slot does not alias inputs.
 * Returns number of moved/new entries, or SIZE_MAX on precondition violation.
 */
size_t harpoon_resolve_displayed_base(
    const uint32_t *old_disp_ptr,
    size_t old_disp_len,
    const uint32_t *new_disp_ptr,
    size_t new_disp_len,
    uint32_t *out_slot_ptr,
    size_t out_slot_len
);

/*
 * Optimized O(old_len + new_len + vocab) resolve_displayed slot mapper.
 * Preconditions:
 *   - old_disp_len < 4294967294
 *   - vocab > 0 && first_idx_len >= vocab
 *   - seen_len >= old_disp_len && out_slot_len >= new_disp_len
 *   - every element in old_disp and new_disp is strictly less than vocab
 *   - mutable slices do not alias inputs or each other.
 * Returns number of moved/new entries, or SIZE_MAX on precondition violation.
 */
size_t harpoon_resolve_displayed_opt(
    const uint32_t *old_disp_ptr,
    size_t old_disp_len,
    const uint32_t *new_disp_ptr,
    size_t new_disp_len,
    size_t vocab,
    uint32_t *first_idx_ptr,
    size_t first_idx_len,
    uint8_t *seen_ptr,
    size_t seen_len,
    uint32_t *out_slot_ptr,
    size_t out_slot_len
);

/*
 * Baseline scratch-copying path prefix stripper.
 * Preconditions:
 *   - scratch_len >= root_len + 1
 *   - out_len >= buf_len
 * Returns length of normalized path written to out, or SIZE_MAX on precondition violation.
 */
size_t harpoon_strip_prefix_path_base(
    const uint8_t *buf_ptr,
    size_t buf_len,
    const uint8_t *root_ptr,
    size_t root_len,
    uint8_t sep,
    uint8_t *scratch_ptr,
    size_t scratch_len,
    uint8_t *out_ptr,
    size_t out_len
);

/*
 * Zero-allocation fast path prefix check.
 * Returns byte offset into buf (root_len + 1 if buf starts with root ++ sep with
 * non-empty suffix, else 0).
 */
size_t harpoon_strip_prefix_path_opt(
    const uint8_t *buf_ptr,
    size_t buf_len,
    const uint8_t *root_ptr,
    size_t root_len,
    uint8_t sep
);

#ifdef __cplusplus
}
#endif

#endif /* HARPOON_RATTLE_H */
