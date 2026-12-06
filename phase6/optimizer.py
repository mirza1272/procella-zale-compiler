# This file orchestrates all Phase 6 optimization passes on TAC
# and produces side-by-side comparison summaries.

from phase5.tac_utils import format_tac
from phase6.cfg import build_basic_blocks, build_cfg, split_into_functions
from phase6.global_opts import (
    eliminate_dead_code,
    eliminate_unreachable_blocks,
    hoist_loop_invariants,
    machine_dependent_peephole,
)
from phase6.local_opts import optimize_block_local


def optimize_tac(tac):
    # Run local, loop, global, and machine-dependent passes per function until stable.
    stats = {
        "const_fold": 0,
        "const_prop": 0,
        "copy_prop": 0,
        "cse": 0,
        "loop_hoisted": 0,
        "unreachable_removed": 0,
        "dead_code": 0,
        "machine_peephole": 0,
    }
    cfgs = []
    optimized_all = []

    for func_tac in split_into_functions(tac):
        current = list(func_tac)
        # Iterate passes so propagated constants/copies unlock further folding & DCE.
        for _ in range(3):
            blocks = build_basic_blocks(current)
            new_tac = []
            for b in blocks:
                new_tac.extend(optimize_block_local(b["insts"], stats))
            new_tac = machine_dependent_peephole(new_tac, stats)
            new_tac = hoist_loop_invariants(new_tac, stats)
            new_tac = eliminate_unreachable_blocks(new_tac, stats)
            new_tac = eliminate_dead_code(new_tac, stats)
            if new_tac == current:
                break
            current = new_tac

        final_blocks = build_basic_blocks(current)
        cfgs.append(build_cfg(final_blocks))
        optimized_all.extend(current)

    return optimized_all, stats, cfgs


def compare_tac(original_tac, optimized_tac):
    # Return a summary dict comparing original vs optimized TAC size and text.
    return {
        "original_count": len(original_tac),
        "optimized_count": len(optimized_tac),
        "saved_instructions": len(original_tac) - len(optimized_tac),
        "original_text": format_tac(original_tac),
        "optimized_text": format_tac(optimized_tac),
    }
