# This file tests Phase 7 (Target Code Generation): instruction selection,
# cost calculation, register allocation, DAG codegen, and target simulation.

from phase2.scanner import scan_file, tokenize
from phase4.ast_builder import build_ast
from phase4.semantic_analyzer import analyze_tokens
from phase5.tac_generator import generate_tac
from phase6.optimizer import optimize_tac
from phase7.codegen import generate_target_code
from phase7.dag_codegen import generate_from_dag
from phase7.simulator import simulate_target_code
from phase7.target_isa import REGISTERS, format_target_code


def run_phase7_tests():
    # 1. End-to-end compile and simulate all valid Zale examples.
    cases = [
        ("examples/basics_and_control.zale", [22], ["Student: ", "Sara", " GPA: ", 3.75, " Rem: ", 2, "Eligible for Honors", "Excellent"]),
        ("examples/loops_arrays_functions.zale", [], ["Sum: ", 60, 3, 2, 1, "Step: ", 1, "Step: ", 2]),
        ("examples/overloading_and_types.zale", [], [99, 10, 8.0, 25]),
        ("examples/optimization_demo.zale", [4], [15, 25, 8, 30]),
    ]

    for path, inputs, expected_outputs in cases:
        toks, _ = scan_file(path)
        ok, ast, _, errs = analyze_tokens(toks)
        assert ok and not errs, errs
        orig_tac = generate_tac(ast)
        opt_tac, _, _ = optimize_tac(orig_tac)

        unopt_code, _, unopt_cost = generate_target_code(orig_tac)
        opt_code, reg_map, opt_cost = generate_target_code(opt_tac)
        assert opt_cost <= unopt_cost
        assert len(reg_map) >= 1
        assert all(r in REGISTERS for r in reg_map.values())

        sim_opt = simulate_target_code(opt_code, inputs=inputs)
        sim_unopt = simulate_target_code(unopt_code, inputs=inputs)
        assert sim_opt["outputs"] == expected_outputs, f"{path}: got {sim_opt['outputs']}"
        assert sim_unopt["outputs"] == expected_outputs

        formatted = format_target_code(opt_code)
        assert "FUNC START" in formatted and "cost=" in formatted

    # 2. Verify DAG-based code generation computes shared (x + 1) * (x + 1) with one ADD.
    expr_toks, _ = tokenize("START { INT x = 4; INT r = (x + 1) * (x + 1); }")
    expr_ast, _ = build_ast(expr_toks)
    dag_code, dag_nodes, res_reg, dag_cost = generate_from_dag(expr_ast["start"]["stmts"][1]["init"])
    assert len(dag_nodes) == 4
    assert sum(1 for inst in dag_code if inst["op"] == "ADD") == 1
    assert sum(1 for inst in dag_code if inst["op"] == "MUL") == 1
    assert res_reg in REGISTERS and dag_cost > 0

    print("Phase 7 tests PASSED.")


if __name__ == "__main__":
    run_phase7_tests()
