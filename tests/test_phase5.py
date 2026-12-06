# This file tests Phase 5 (Intermediate Code Generation / TAC) across
# all mandatory Zale constructs using Phase 4's annotated AST.

from phase2.scanner import scan_file
from phase4.semantic_analyzer import analyze_tokens
from phase5.tac_generator import generate_tac
from phase5.tac_utils import format_tac


def run_phase5_tests():
    # 1. Basic control, expressions, I/O, IF-ELSE, nested IF, SWITCH-CASE.
    t1, _ = scan_file("examples/basics_and_control.zale")
    ok1, ast1, _, errs1 = analyze_tokens(t1)
    assert ok1 and not errs1
    tac1 = generate_tac(ast1)
    text1 = format_tac(tac1)
    ops1 = {inst["op"] for inst in tac1}
    assert {"FUNC_BEGIN", "FUNC_END", "ASSIGN", "READ", "PRINT", "IF_FALSE", "GOTO", "LABEL", "=="}.issubset(ops1)
    assert "FUNC_BEGIN START" in text1

    # 2. Loops (FOR, WHILE, DO-WHILE), functions, and arrays.
    t2, _ = scan_file("examples/loops_arrays_functions.zale")
    ok2, ast2, _, errs2 = analyze_tokens(t2)
    assert ok2 and not errs2
    tac2 = generate_tac(ast2)
    text2 = format_tac(tac2)
    ops2 = {inst["op"] for inst in tac2}
    assert {"PARAM", "RETURN", "ARG", "CALL", "ARRAY_DECL", "ARRAY_LOAD", "ARRAY_STORE"}.issubset(ops2)
    assert "FUNC_BEGIN sum_array_INTArr_INT" in text2
    assert "ARRAY numbers, INT, 3" in text2
    assert "CALL sum_array_INTArr_INT, 2" in text2

    # 3. Overloaded function calls produce distinct TAC labels.
    t3, _ = scan_file("examples/overloading_and_types.zale")
    ok3, ast3, _, errs3 = analyze_tokens(t3)
    assert ok3 and not errs3
    tac3 = generate_tac(ast3)
    text3 = format_tac(tac3)
    assert "FUNC_BEGIN add_INT_INT" in text3
    assert "FUNC_BEGIN add_FLOAT_FLOAT" in text3
    assert "CALL add_INT_INT, 2" in text3
    assert "CALL add_FLOAT_FLOAT, 2" in text3

    print("Phase 5 tests PASSED.")


if __name__ == "__main__":
    run_phase5_tests()
