# This file performs semantic analysis on Zale ASTs: scope management,
# type checking, type conversion, overloading resolution, and error reporting.

from phase4.ast_builder import build_ast
from phase4.symbol_table import (
    create_symbol_table,
    declare_function,
    declare_variable,
    enter_scope,
    exit_scope,
    lookup_variable,
    resolve_function,
)

NUMERIC_TYPES = {"INT", "FLOAT"}


def are_types_equivalent(t1, t2):
    # Two types are equivalent when they have the exact same type name.
    return t1 == t2


def can_convert_implicitly(src_type, dst_type):
    # Zale allows exact match or safe widening conversion from INT to FLOAT.
    if are_types_equivalent(src_type, dst_type):
        return True
    return src_type == "INT" and dst_type == "FLOAT"


def analyze_tokens(tokens):
    # Build AST from Phase 2/3 and run full Phase 4 semantic checks.
    ast, syntax_errors = build_ast(tokens)
    if ast is None:
        return False, None, None, syntax_errors
    return analyze_ast(ast)


def analyze_ast(ast):
    # Walk the AST, populate symbol table, annotate types, and collect semantic errors.
    st = create_symbol_table()
    ctx = {"st": st, "errors": [], "current_return": None, "loop_depth": 0, "switch_depth": 0}

    # Pre-register all function signatures so calls can appear in any order.
    for fn in ast["functions"]:
        ok, res = declare_function(st, fn["name"], fn["return_type"], fn["params"], fn["line"])
        if not ok:
            ctx["errors"].append({"line": fn["line"], "message": res})
        else:
            fn["tac_name"] = res["tac_name"]

    for fn in ast["functions"]:
        _analyze_func(fn, ctx)

    enter_scope(st, "START")
    ctx["current_return"] = None
    _analyze_block(ast["start"], ctx, push_scope=False)
    exit_scope(st)

    return len(ctx["errors"]) == 0, ast, st, ctx["errors"]


def _err(ctx, line, msg):
    ctx["errors"].append({"line": line, "message": f"Line {line}: {msg}"})


def _analyze_func(fn, ctx):
    enter_scope(ctx["st"], f"FUNC:{fn['name']}")
    ctx["current_return"] = fn["return_type"]
    for p in fn["params"]:
        p_type = f"{p['var_type']}[]" if p["is_array"] else p["var_type"]
        ok, err_msg = declare_variable(ctx["st"], p["name"], p_type, kind="param", line=p["line"])
        if not ok:
            ctx["errors"].append({"line": p["line"], "message": err_msg})
    _analyze_block(fn["body"], ctx, push_scope=False)
    exit_scope(ctx["st"])


def _analyze_block(block, ctx, push_scope=True):
    if push_scope:
        enter_scope(ctx["st"], f"block@{block['line']}")
    for stmt in block["stmts"]:
        _analyze_stmt(stmt, ctx)
    if push_scope:
        exit_scope(ctx["st"])


def _analyze_stmt(stmt, ctx):
    kind = stmt["node"]
    if kind == "VarDecl":
        _analyze_var_decl(stmt, ctx)
    elif kind == "ArrayDecl":
        _analyze_array_decl(stmt, ctx)
    elif kind == "Assign":
        _analyze_assign(stmt, ctx)
    elif kind == "FuncCall":
        _analyze_expr(stmt, ctx)
    elif kind == "If":
        _analyze_if(stmt, ctx)
    elif kind == "Switch":
        _analyze_switch(stmt, ctx)
    elif kind == "While":
        _check_bool_cond(stmt["cond"], stmt["line"], "WHILE", ctx)
        ctx["loop_depth"] += 1
        _analyze_block(stmt["body"], ctx)
        ctx["loop_depth"] -= 1
    elif kind == "DoWhile":
        ctx["loop_depth"] += 1
        _analyze_block(stmt["body"], ctx)
        ctx["loop_depth"] -= 1
        _check_bool_cond(stmt["cond"], stmt["line"], "DO-WHILE", ctx)
    elif kind == "For":
        _analyze_for(stmt, ctx)
    elif kind == "Return":
        _analyze_return(stmt, ctx)
    elif kind == "Break":
        if ctx["loop_depth"] == 0 and ctx["switch_depth"] == 0:
            _err(ctx, stmt["line"], "BREAK used outside a loop or SWITCH")
    elif kind == "Input":
        t = _analyze_lvalue(stmt["target"], ctx)
        if t.endswith("[]"):
            _err(ctx, stmt["line"], "Cannot INPUT directly into whole array")
    elif kind == "Print":
        for arg in stmt["args"]:
            _analyze_expr(arg, ctx)
    elif kind == "Block":
        _analyze_block(stmt, ctx)


def _analyze_var_decl(stmt, ctx):
    if stmt["init"] is not None:
        init_type = _analyze_expr(stmt["init"], ctx)
        if init_type != "ERROR" and not can_convert_implicitly(init_type, stmt["var_type"]):
            _err(ctx, stmt["line"], f"Type mismatch: cannot initialize {stmt['var_type']} '{stmt['name']}' with {init_type}")
    ok, err_msg = declare_variable(ctx["st"], stmt["name"], stmt["var_type"], kind="var", line=stmt["line"])
    if not ok:
        ctx["errors"].append({"line": stmt["line"], "message": err_msg})


def _analyze_array_decl(stmt, ctx):
    if stmt["size"] is not None and stmt["size"] <= 0:
        _err(ctx, stmt["line"], f"Array '{stmt['name']}' size must be positive")
    if stmt["items"] and stmt["size"] is not None and len(stmt["items"]) > stmt["size"]:
        _err(ctx, stmt["line"], f"Too many initializers for array '{stmt['name']}' of size {stmt['size']}")
    for item in stmt["items"]:
        it_type = _analyze_expr(item, ctx)
        if it_type != "ERROR" and not can_convert_implicitly(it_type, stmt["var_type"]):
            _err(ctx, stmt["line"], f"Array '{stmt['name']}' expects {stmt['var_type']} elements, got {it_type}")
    ok, err_msg = declare_variable(
        ctx["st"], stmt["name"], f"{stmt['var_type']}[]", kind="array", size=stmt["size"], line=stmt["line"]
    )
    if not ok:
        ctx["errors"].append({"line": stmt["line"], "message": err_msg})


def _analyze_assign(stmt, ctx):
    lhs_type = _analyze_lvalue(stmt["target"], ctx)
    rhs_type = _analyze_expr(stmt["value"], ctx)
    if lhs_type == "ERROR" or rhs_type == "ERROR":
        return
    if stmt["op"] != "=":
        if lhs_type not in NUMERIC_TYPES or rhs_type not in NUMERIC_TYPES:
            _err(ctx, stmt["line"], f"Compound operator '{stmt['op']}' requires numeric types, got {lhs_type} and {rhs_type}")
            return
        if stmt["op"] == "%=" and (lhs_type != "INT" or rhs_type != "INT"):
            _err(ctx, stmt["line"], "Operator '%=' requires INT operands")
            return
    if not can_convert_implicitly(rhs_type, lhs_type):
        _err(ctx, stmt["line"], f"Type mismatch: cannot assign {rhs_type} to {lhs_type}")


def _analyze_if(stmt, ctx):
    _check_bool_cond(stmt["cond"], stmt["line"], "IF", ctx)
    _analyze_block(stmt["then_block"], ctx)
    if stmt["else_branch"] is not None:
        if stmt["else_branch"]["node"] == "If":
            _analyze_if(stmt["else_branch"], ctx)
        else:
            _analyze_block(stmt["else_branch"], ctx)


def _analyze_switch(stmt, ctx):
    sw_type = _analyze_expr(stmt["expr"], ctx)
    if sw_type not in {"INT", "CHAR", "BOOL", "STRING", "ERROR"}:
        _err(ctx, stmt["line"], f"SWITCH expression cannot have type {sw_type}")
    ctx["switch_depth"] += 1
    for case in stmt["cases"]:
        case_type = _analyze_expr(case["value"], ctx)
        if sw_type != "ERROR" and not are_types_equivalent(sw_type, case_type):
            _err(ctx, case["line"], f"CASE value type {case_type} does not match SWITCH type {sw_type}")
        enter_scope(ctx["st"], f"case@{case['line']}")
        for s in case["stmts"]:
            _analyze_stmt(s, ctx)
        exit_scope(ctx["st"])
    if stmt["default"]:
        enter_scope(ctx["st"], f"default@{stmt['line']}")
        for s in stmt["default"]:
            _analyze_stmt(s, ctx)
        exit_scope(ctx["st"])
    ctx["switch_depth"] -= 1


def _analyze_for(stmt, ctx):
    enter_scope(ctx["st"], f"for@{stmt['line']}")
    if stmt["init"] is not None:
        _analyze_stmt(stmt["init"], ctx)
    if stmt["cond"] is not None:
        _check_bool_cond(stmt["cond"], stmt["line"], "FOR", ctx)
    if stmt["update"] is not None:
        _analyze_stmt(stmt["update"], ctx)
    ctx["loop_depth"] += 1
    _analyze_block(stmt["body"], ctx, push_scope=False)
    ctx["loop_depth"] -= 1
    exit_scope(ctx["st"])


def _analyze_return(stmt, ctx):
    expected = ctx["current_return"]
    if expected is None:
        _err(ctx, stmt["line"], "RETURN used outside a function")
        return
    if stmt["value"] is None:
        if expected != "VOID":
            _err(ctx, stmt["line"], f"Function must return {expected}, found empty RETURN")
        return
    val_type = _analyze_expr(stmt["value"], ctx)
    if expected == "VOID":
        _err(ctx, stmt["line"], "VOID function cannot return a value")
    elif val_type != "ERROR" and not can_convert_implicitly(val_type, expected):
        _err(ctx, stmt["line"], f"Return type mismatch: expected {expected}, got {val_type}")


def _check_bool_cond(cond_node, line, construct, ctx):
    cond_type = _analyze_expr(cond_node, ctx)
    if cond_type not in {"BOOL", "ERROR"}:
        _err(ctx, line, f"{construct} condition must be BOOL, got {cond_type}")


def _analyze_lvalue(node, ctx):
    entry = lookup_variable(ctx["st"], node["name"])
    if entry is None:
        _err(ctx, node["line"], f"Undeclared variable '{node['name']}'")
        node["inferred_type"] = "ERROR"
        return "ERROR"
    if node["node"] == "Var":
        node["inferred_type"] = entry["type"]
        return entry["type"]
    if not entry["type"].endswith("[]"):
        _err(ctx, node["line"], f"Variable '{node['name']}' is not an array")
        node["inferred_type"] = "ERROR"
        return "ERROR"
    idx_type = _analyze_expr(node["index"], ctx)
    if idx_type not in {"INT", "ERROR"}:
        _err(ctx, node["line"], f"Array index must be INT, got {idx_type}")
    elem_type = entry["type"][:-2]
    node["inferred_type"] = elem_type
    return elem_type


def _analyze_expr(node, ctx):
    kind = node["node"]
    if kind == "Literal":
        node["inferred_type"] = node["lit_type"]
        return node["lit_type"]
    if kind in {"Var", "ArrayAccess"}:
        return _analyze_lvalue(node, ctx)
    if kind == "FuncCall":
        arg_types = [_analyze_expr(a, ctx) for a in node["args"]]
        if "ERROR" in arg_types:
            node["inferred_type"] = "ERROR"
            return "ERROR"
        fn_entry, err_msg = resolve_function(ctx["st"], node["name"], arg_types, can_convert_implicitly)
        if fn_entry is None:
            _err(ctx, node["line"], err_msg)
            node["inferred_type"] = "ERROR"
            return "ERROR"
        node["resolved_tac_name"] = fn_entry["tac_name"]
        node["inferred_type"] = fn_entry["return_type"]
        return fn_entry["return_type"]
    if kind == "UnaryOp":
        op_type = _analyze_expr(node["operand"], ctx)
        if op_type == "ERROR":
            node["inferred_type"] = "ERROR"
            return "ERROR"
        if node["op"] == "NOT":
            if op_type != "BOOL":
                _err(ctx, node["line"], f"Logical NOT requires BOOL, got {op_type}")
                node["inferred_type"] = "ERROR"
                return "ERROR"
            node["inferred_type"] = "BOOL"
            return "BOOL"
        if op_type not in NUMERIC_TYPES:
            _err(ctx, node["line"], f"Unary '-' requires numeric type, got {op_type}")
            node["inferred_type"] = "ERROR"
            return "ERROR"
        node["inferred_type"] = op_type
        return op_type
    if kind == "BinOp":
        return _analyze_binop(node, ctx)
    return "ERROR"


def _analyze_binop(node, ctx):
    lt = _analyze_expr(node["left"], ctx)
    rt = _analyze_expr(node["right"], ctx)
    if lt == "ERROR" or rt == "ERROR":
        node["inferred_type"] = "ERROR"
        return "ERROR"
    op = node["op"]

    # Overloaded arithmetic operators for INT and FLOAT (with INT -> FLOAT widening).
    if op in {"+", "-", "*", "/"}:
        if lt in NUMERIC_TYPES and rt in NUMERIC_TYPES:
            res = "FLOAT" if "FLOAT" in (lt, rt) else "INT"
            node["inferred_type"] = res
            return res
        _err(ctx, node["line"], f"Operator '{op}' requires numeric operands, got {lt} and {rt}")
        node["inferred_type"] = "ERROR"
        return "ERROR"
    if op == "%":
        if lt == "INT" and rt == "INT":
            node["inferred_type"] = "INT"
            return "INT"
        _err(ctx, node["line"], f"Operator '%' requires INT operands, got {lt} and {rt}")
        node["inferred_type"] = "ERROR"
        return "ERROR"

    # Polymorphic relational operators.
    if op in {"==", "!="}:
        if can_convert_implicitly(lt, rt) or can_convert_implicitly(rt, lt):
            node["inferred_type"] = "BOOL"
            return "BOOL"
        _err(ctx, node["line"], f"Cannot compare {lt} and {rt} with '{op}'")
        node["inferred_type"] = "ERROR"
        return "ERROR"
    if op in {">", "<", ">=", "<="}:
        if (lt in NUMERIC_TYPES and rt in NUMERIC_TYPES) or (lt == "CHAR" and rt == "CHAR"):
            node["inferred_type"] = "BOOL"
            return "BOOL"
        _err(ctx, node["line"], f"Operator '{op}' cannot compare {lt} and {rt}")
        node["inferred_type"] = "ERROR"
        return "ERROR"

    # Logical AND / OR.
    if op in {"AND", "OR"}:
        if lt == "BOOL" and rt == "BOOL":
            node["inferred_type"] = "BOOL"
            return "BOOL"
        _err(ctx, node["line"], f"Logical '{op}' requires BOOL operands, got {lt} and {rt}")
        node["inferred_type"] = "ERROR"
        return "ERROR"

    node["inferred_type"] = "ERROR"
    return "ERROR"
