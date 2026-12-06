# This file tests Phase 4 (AST, DAG, SDT/SDD, Symbol Table, Semantic Analysis)
# on valid Zale programs and invalid semantic test cases.

from phase2.scanner import scan_file, tokenize
from phase4.ast_builder import build_ast
from phase4.dag_builder import build_expression_dag
from phase4.sdt import eval_l_attributed, eval_s_attributed
from phase4.semantic_analyzer import analyze_tokens, are_types_equivalent, can_convert_implicitly


def run_phase4_tests():
    # 1. Valid Zale programs pass semantic analysis with zero errors.
    for path in (
        "examples/basics_and_control.zale",
        "examples/loops_arrays_functions.zale",
        "examples/overloading_and_types.zale",
    ):
        tokens, lex_errs = scan_file(path)
        assert not lex_errs, lex_errs
        ok, ast, st, sem_errs = analyze_tokens(tokens)
        assert ok and not sem_errs, f"Semantic errors in {path}: {sem_errs}"
        assert ast is not None and len(st["history"]) >= 2

    # 2. Type equivalence and implicit conversion rules.
    assert are_types_equivalent("INT", "INT")
    assert not are_types_equivalent("INT", "FLOAT")
    assert can_convert_implicitly("INT", "FLOAT")
    assert not can_convert_implicitly("FLOAT", "INT")

    # 3. DAG subexpression sharing: (a + 1) * (a + 1) has 4 nodes instead of 5.
    expr_toks, _ = tokenize("START { INT a = 2; INT r = (a + 1) * (a + 1); }")
    expr_ast, _ = build_ast(expr_toks)
    assign_expr = expr_ast["start"]["stmts"][1]["init"]
    root_id, dag_nodes = build_expression_dag(assign_expr)
    assert root_id == 3 and len(dag_nodes) == 4, dag_nodes

    # 4. S-attributed (bottom-up) and L-attributed (top-down) evaluation.
    const_toks, _ = tokenize("START { INT c = 2 + 3 * 4; }")
    const_ast, _ = build_ast(const_toks)
    s_attrs, s_trace = eval_s_attributed(const_ast["start"]["stmts"][0]["init"])
    assert s_attrs["type"] == "INT" and s_attrs["val"] == 14 and len(s_trace) >= 5

    l_trace = eval_l_attributed(expr_ast)
    assert any("inh.type=INT" in line for line in l_trace)

    # 5. Overloaded function resolution in examples/overloading_and_types.zale.
    ov_toks, _ = scan_file("examples/overloading_and_types.zale")
    ov_ok, ov_ast, ov_st, _ = analyze_tokens(ov_toks)
    assert ov_ok and len(ov_st["functions"]["add"]) == 2
    s1_call = ov_ast["start"]["stmts"][2]["init"]
    s2_call = ov_ast["start"]["stmts"][3]["init"]
    assert s1_call["resolved_tac_name"] == "add_INT_INT"
    assert s2_call["resolved_tac_name"] == "add_FLOAT_FLOAT"

    # 6. Invalid semantic program detects all expected semantic errors.
    bad_toks, lex_errs = scan_file("tests/invalid_semantic.zale")
    assert not lex_errs
    bad_ok, _, _, bad_errs = analyze_tokens(bad_toks)
    assert not bad_ok
    msgs = [e["message"] for e in bad_errs]
    assert any("Return type mismatch" in m for m in msgs)
    assert any("Redeclared identifier 'x'" in m for m in msgs)
    assert any("Undeclared variable 'y'" in m for m in msgs)
    assert any("Type mismatch" in m for m in msgs)
    assert any("Array index must be INT" in m for m in msgs)
    assert any("IF condition must be BOOL" in m for m in msgs)
    assert any("BREAK used outside" in m for m in msgs)
    assert any("No matching overload" in m for m in msgs)

    print("Phase 4 tests PASSED.")


if __name__ == "__main__":
    run_phase4_tests()
