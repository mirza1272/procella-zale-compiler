# Entry point for the Procella compiler.
# Run with no arguments to verify all predefined examples (Phases 1-7),
# or pass a .zale file path to compile and simulate that program.

import os
import sys

from phase1.spec_check import print_summary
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
from phase4.dag_builder import build_expression_dag
from phase4.sdt import eval_l_attributed, eval_s_attributed
from phase4.semantic_analyzer import analyze_tokens
from phase5.tac_generator import generate_tac
from phase5.tac_utils import format_tac
from phase6.optimizer import compare_tac, optimize_tac
from phase7.codegen import generate_target_code
from phase7.dag_codegen import generate_from_dag
from phase7.simulator import simulate_target_code
from phase7.target_isa import format_target_code


def compile_file(file_path):
    # Validate file extension and existence before compiling.
    if not file_path.lower().endswith(".zale"):
        print(f"Error: Expected a '.zale' file, got '{file_path}'.")
        raise SystemExit(1)
    if not os.path.isfile(file_path):
        print(f"Error: File not found: '{file_path}'.")
        raise SystemExit(1)

    print(f"Compiling: {file_path}")

    # Phase 2: Lexical Analysis
    print("\n=== PHASE 2: LEXICAL ANALYSIS ===")
    tokens, lex_errors = scan_file(file_path)
    if lex_errors:
        for err in lex_errors:
            print(f"Lexical Error (Line {err['line']}): {err['message']} -> {err['lexeme']}")
        raise SystemExit(1)
    print(f"Lexical Analysis PASSED ({len(tokens)} tokens)")

    # Phase 3: Syntax Analysis
    print("\n=== PHASE 3: SYNTAX ANALYSIS ===")
    ok, counts, syn_errors = parse_tokens(tokens)
    if not ok:
        for err in syn_errors:
            print(f"Syntax Error: {err['message']}")
        raise SystemExit(1)
    print(f"Syntax Analysis PASSED ({counts})")

    # Phase 4: Semantic Analysis & SDT
    print("\n=== PHASE 4: SEMANTIC ANALYSIS ===")
    ok, ast, st, sem_errors = analyze_tokens(tokens)
    if not ok:
        for err in sem_errors:
            print(f"Semantic Error: {err['message']}")
        raise SystemExit(1)
    print(f"Semantic Analysis PASSED (scopes={len(st['history'])})")

    # Phase 5: Intermediate Code Generation (TAC)
    print("\n=== PHASE 5: INTERMEDIATE CODE GENERATION (TAC) ===")
    tac = generate_tac(ast)
    print(f"Generated {len(tac)} TAC instructions:")
    print(format_tac(tac))

    # Phase 6: Code Optimization
    print("\n=== PHASE 6: CODE OPTIMIZATION ===")
    opt_tac, stats, _ = optimize_tac(tac)
    cmp = compare_tac(tac, opt_tac)
    print(f"Optimized TAC: {cmp['original_count']} -> {cmp['optimized_count']} instructions | stats={stats}")
    print(format_tac(opt_tac))

    # Phase 7: Target Code Generation and Simulation
    print("\n=== PHASE 7: TARGET CODE GENERATION & SIMULATION ===")
    _, _, unopt_cost = generate_target_code(tac)
    target_code, reg_map, opt_cost = generate_target_code(opt_tac)
    print(f"Target Cost: {unopt_cost} -> {opt_cost} | Registers used: {len(reg_map)}")
    print(format_target_code(target_code))

    sim = simulate_target_code(target_code)
    print("\n=== PROGRAM OUTPUT ===")
    for item in sim["outputs"]:
        print(item)


def run_examples():
    print("=== PHASE 1: LANGUAGE SPECIFICATION ===")
    if not print_summary():
        raise SystemExit(1)

    print("\n=== PHASE 2: LEXICAL ANALYSIS ===")
    example_cases = [
        ("examples/basics_and_control.zale", [22]),
        ("examples/loops_arrays_functions.zale", []),
        ("examples/overloading_and_types.zale", []),
        ("examples/optimization_demo.zale", [4]),
    ]
    scanned = {}
    for path, _ in example_cases:
        tokens, errors = scan_file(path)
        scanned[path] = tokens
        print(f"{path}: {len(tokens)} tokens, {len(errors)} lexical errors")
        if errors:
            raise SystemExit(1)

    print("\n=== PHASE 3: SYNTAX ANALYSIS ===")
    for path, tokens in scanned.items():
        ok, counts, errors = parse_tokens(tokens)
        print(f"Recursive Descent [{path}]: {'PASSED' if ok else 'FAILED'} | {counts}")
        if not ok:
            print(errors)
            raise SystemExit(1)

    table, _, _, ll1_conflicts = build_ll1_table()
    print(f"LL(1) Table: {len(ll1_conflicts)} conflicts")
    for path, tokens in scanned.items():
        ok, trace, err = parse_ll1(tokens, table)
        print(f"LL(1) Parse [{path}]: {'PASSED' if ok else 'FAILED'} ({len(trace)} steps)")
        if not ok:
            print(err)
            raise SystemExit(1)

    expr_tokens, _ = tokenize("NOT (a + 2 * b >= 10) AND flag")
    op_ok, op_trace, _ = parse_expression_precedence(expr_tokens)
    print(f"Operator Precedence Parse: {'PASSED' if op_ok else 'FAILED'} ({len(op_trace)} steps)")

    stmt_tokens, _ = tokenize("IF (a + 2 * b) { x = 1 + 2 * 3; } ELSE { PRINT(x); }")
    for builder in (build_lr0, build_slr1, build_clr1, build_lalr1):
        lr_data = builder(ZALE_LR_GRAMMAR, "<stmt>")
        if lr_data["conflicts"]:
            print(f"{lr_data['name']} (ZALE_LR): {len(lr_data['states'])} states, {len(lr_data['conflicts'])} conflicts")
        else:
            ok_lr, lr_trace, _ = parse_with_lr(stmt_tokens, lr_data)
            print(f"{lr_data['name']} (ZALE_LR): {len(lr_data['states'])} states, 0 conflicts, Parse={'PASSED' if ok_lr else 'FAILED'} ({len(lr_trace)} steps)")

    for builder in (build_lr0, build_slr1, build_clr1, build_lalr1):
        lr_c = builder(SLR_CONFLICT_GRAMMAR, "<assign>")
        print(f"{lr_c['name']} (SLR_CONFLICT): {len(lr_c['states'])} states, {len(lr_c['conflicts'])} conflicts")

    print("\n=== PHASE 4: SEMANTIC ANALYSIS & SDT ===")
    asts = {}
    for path, tokens in scanned.items():
        ok, ast, st, sem_errors = analyze_tokens(tokens)
        print(f"Semantic Analysis [{path}]: {'PASSED' if ok else 'FAILED'} (scopes={len(st['history'])})")
        if not ok:
            print(sem_errors)
            raise SystemExit(1)
        asts[path] = ast

    ov_ast = asts["examples/overloading_and_types.zale"]
    _, dag_nodes = build_expression_dag(ov_ast["start"]["stmts"][4]["init"])
    s_attrs, _ = eval_s_attributed(ov_ast["start"]["stmts"][0]["init"])
    l_trace = eval_l_attributed(ov_ast)
    print(f"DAG Nodes for (x + 1) * (x + 1): {len(dag_nodes)} | S-Attr: {s_attrs} | L-Attr steps: {len(l_trace)}")

    print("\n=== PHASE 5: INTERMEDIATE CODE GENERATION (TAC) ===")
    tacs = {}
    for path, ast in asts.items():
        tac = generate_tac(ast)
        tacs[path] = tac
        print(f"TAC [{path}]: {len(tac)} instructions generated")

    print("\n=== PHASE 6: CODE OPTIMIZATION ===")
    opt_tacs = {}
    for path, tac in tacs.items():
        opt_tac, stats, cfgs = optimize_tac(tac)
        opt_tacs[path] = opt_tac
        cmp = compare_tac(tac, opt_tac)
        print(f"Optimize [{path}]: {cmp['original_count']} -> {cmp['optimized_count']} TAC insts | stats={stats}")

    print("\n=== PHASE 7: TARGET CODE GENERATION & SIMULATION ===")
    for path, inputs in example_cases:
        _, _, unopt_cost = generate_target_code(tacs[path])
        target_code, reg_map, opt_cost = generate_target_code(opt_tacs[path])
        sim = simulate_target_code(target_code, inputs=inputs)
        print(f"Target [{path}]: cost {unopt_cost} -> {opt_cost}, regs={len(reg_map)}, output={sim['outputs']}")

    _, _, dag_reg, dag_cost = generate_from_dag(ov_ast["start"]["stmts"][4]["init"])
    print(f"DAG Codegen for (x + 1) * (x + 1): res={dag_reg}, cost={dag_cost}")


def main():
    if len(sys.argv) > 2:
        print("Usage: python main.py [path/to/program.zale]")
        raise SystemExit(1)
    if len(sys.argv) == 2:
        compile_file(sys.argv[1])
    else:
        run_examples()


if __name__ == "__main__":
    main()
