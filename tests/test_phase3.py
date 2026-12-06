# This file tests Phase 3 (Syntax Analysis) using Phase 2 tokens across
# recursive descent, LL(1), operator precedence, shift-reduce, and all four LR parsers.

from phase2.scanner import scan_file, tokenize
from phase3.recursive_descent import parse_tokens
from phase3.ll1_parser import build_ll1_table, parse_ll1
from phase3.operator_precedence import parse_expression_precedence
from phase3.lr_parser import (
    SLR_CONFLICT_GRAMMAR,
    ZALE_LR_GRAMMAR,
    build_clr1,
    build_lalr1,
    build_lr0,
    build_slr1,
    parse_with_lr,
)


def run_phase3_tests():
    # 1. Recursive Descent on both valid Zale example programs.
    tokens1, errs1 = scan_file("examples/basics_and_control.zale")
    assert not errs1
    ok1, counts1, rd_errs1 = parse_tokens(tokens1)
    assert ok1 and not rd_errs1, rd_errs1
    assert counts1["if_statements"] >= 2
    assert counts1["switch_statements"] == 1
    assert counts1["io_statements"] >= 5

    tokens2, errs2 = scan_file("examples/loops_arrays_functions.zale")
    assert not errs2
    ok2, counts2, rd_errs2 = parse_tokens(tokens2)
    assert ok2 and not rd_errs2, rd_errs2
    assert counts2["functions"] == 2
    assert counts2["loops"] == 3  # FOR, WHILE, DO-WHILE
    assert counts2["arrays"] == 2
    assert counts2["returns"] == 2

    # 2. Recursive Descent on invalid syntax program.
    bad_toks, bad_lex = scan_file("tests/invalid_syntax.zale")
    assert not bad_lex
    bad_ok, _, bad_rd_errs = parse_tokens(bad_toks)
    assert not bad_ok and len(bad_rd_errs) >= 2

    # 3. LL(1) FIRST/FOLLOW, conflict-free table, and table-driven parse.
    table, firsts, follows, ll1_conflicts = build_ll1_table()
    assert len(ll1_conflicts) == 0, f"Unexpected LL(1) conflicts: {ll1_conflicts}"
    assert "START" in firsts["<program>"] or "FUNC" in firsts["<program>"]
    assert "$" in follows["<program>"]
    ll1_ok1, trace1, ll1_err1 = parse_ll1(tokens1, table)
    assert ll1_ok1 and ll1_err1 is None and len(trace1) > 0
    ll1_ok2, trace2, ll1_err2 = parse_ll1(tokens2, table)
    assert ll1_ok2 and ll1_err2 is None and len(trace2) > 0
    ll1_bad_ok, _, ll1_bad_err = parse_ll1(bad_toks, table)
    assert not ll1_bad_ok and ll1_bad_err is not None

    # 4. Operator precedence parsing (valid and invalid expressions).
    expr_ok_toks, _ = tokenize("NOT (a + 2 * b >= 10) AND flag")
    op_ok, op_trace, op_err = parse_expression_precedence(expr_ok_toks)
    assert op_ok and op_err is None and len(op_trace) > 0

    chained_rel_toks, _ = tokenize("a < b < c")
    rel_ok, _, rel_err = parse_expression_precedence(chained_rel_toks)
    assert not rel_ok and rel_err is not None

    # 5. LR(0), SLR(1), CLR(1), and LALR(1) item sets, tables, conflicts, and shift-reduce.
    stmt_toks, _ = tokenize("IF (a + 2 * b) { x = 1 + 2 * 3; } ELSE { PRINT(x); }")
    lr0 = build_lr0(ZALE_LR_GRAMMAR, "<stmt>")
    slr1 = build_slr1(ZALE_LR_GRAMMAR, "<stmt>")
    clr1 = build_clr1(ZALE_LR_GRAMMAR, "<stmt>")
    lalr1 = build_lalr1(ZALE_LR_GRAMMAR, "<stmt>")

    assert len(lr0["conflicts"]) > 0  # LR(0) has expected expression/stmt shift-reduce conflicts
    assert len(slr1["conflicts"]) == 0
    assert len(clr1["conflicts"]) == 0
    assert len(lalr1["conflicts"]) == 0
    assert len(clr1["states"]) > len(lalr1["states"]) == len(slr1["states"])

    for lr in (slr1, clr1, lalr1):
        ok_lr, lr_trace, lr_err = parse_with_lr(stmt_toks, lr)
        assert ok_lr and lr_err is None and lr_trace[-1][2] == "ACCEPT"

    # Invalid statement triggers ERROR action in shift-reduce driver.
    bad_stmt_toks, _ = tokenize("INT x = ;")
    bad_lr_ok, bad_lr_trace, bad_lr_err = parse_with_lr(bad_stmt_toks, slr1)
    assert not bad_lr_ok and bad_lr_err is not None and "ERROR:" in bad_lr_trace[-1][2]

    # Grammar where SLR(1) has a shift-reduce conflict resolved by CLR(1) and LALR(1).
    slr_c = build_slr1(SLR_CONFLICT_GRAMMAR, "<assign>")
    clr_c = build_clr1(SLR_CONFLICT_GRAMMAR, "<assign>")
    lalr_c = build_lalr1(SLR_CONFLICT_GRAMMAR, "<assign>")
    assert len(slr_c["conflicts"]) > 0
    assert len(clr_c["conflicts"]) == 0
    assert len(lalr_c["conflicts"]) == 0

    print("Phase 3 tests PASSED.")


if __name__ == "__main__":
    run_phase3_tests()
