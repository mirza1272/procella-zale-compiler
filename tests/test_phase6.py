# This file tests Phase 6 (Code Optimization) across all required techniques:
# basic blocks, CFG, constant folding/propagation, copy propagation, CSE/DAG,
# dead-code elimination, loop hoisting, global unreachable removal, and peepholes.

from phase2.scanner import scan_file, tokenize
from phase4.semantic_analyzer import analyze_tokens
from phase5.tac_generator import generate_tac
from phase5.tac_utils import format_tac
from phase6.cfg import build_basic_blocks, build_cfg, split_into_functions
from phase6.optimizer import compare_tac, optimize_tac


def run_phase6_tests():
    # 1. Verify optimization_demo.zale triggers every optimization category.
    toks, lex_errs = scan_file("examples/optimization_demo.zale")
    assert not lex_errs
    ok, ast, _, sem_errs = analyze_tokens(toks)
    assert ok and not sem_errs

    orig_tac = generate_tac(ast)
    opt_tac, stats, cfgs = optimize_tac(orig_tac)
    cmp = compare_tac(orig_tac, opt_tac)

    assert cmp["saved_instructions"] > 0
    assert stats["const_fold"] >= 1
    assert stats["const_prop"] >= 1
    assert stats["copy_prop"] >= 1
    assert stats["cse"] >= 1
    assert stats["loop_hoisted"] >= 1
    assert stats["unreachable_removed"] >= 1
    assert stats["dead_code"] >= 1
    assert stats["machine_peephole"] >= 1

    # Verify CFG was built for both double_val and START.
    assert len(cfgs) == 2
    assert all(len(c["blocks"]) >= 1 for c in cfgs)

    # Verify unreachable PRINT 999 and unused variable were eliminated.
    opt_text = format_tac(opt_tac)
    assert "PRINT 999" not in opt_text
    assert "unused = 100" not in opt_text
    # Verify strength reduction replaced n * 2 with n + n.
    assert "n + n" in opt_text

    # 2. Verify basic blocks and CFG edges on IF-ELSE control flow.
    if_toks, _ = tokenize("START { INT a = 5; IF (a > 2) { PRINT(1); } ELSE { PRINT(2); } }")
    _, if_ast, _, _ = analyze_tokens(if_toks)
    if_tac = generate_tac(if_ast)
    funcs = split_into_functions(if_tac)
    blocks = build_basic_blocks(funcs[0])
    cfg = build_cfg(blocks)
    assert len(blocks) >= 4
    assert any(len(s) == 2 for s in cfg["succs"].values())

    print("Phase 6 tests PASSED.")


if __name__ == "__main__":
    run_phase6_tests()
