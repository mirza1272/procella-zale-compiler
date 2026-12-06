# This file demonstrates Syntax-Directed Definitions (SDD) and Translation
# Schemes (SDT), including S-attributed and L-attributed attribute evaluation.


def eval_s_attributed(expr_node):
    # S-attributed evaluation (synthesized attributes only, bottom-up):
    # computes synthesized 'type' and constant 'val' for an AST expression.
    trace = []
    attrs = _eval_s_node(expr_node, trace)
    return attrs, trace


def _eval_s_node(node, trace):
    kind = node["node"]
    if kind == "Literal":
        attrs = {"type": node["lit_type"], "val": node["value"]}
        trace.append(f"Literal({node['value']}) -> syn.type={attrs['type']}, syn.val={attrs['val']}")
        return attrs

    if kind == "Var":
        attrs = {"type": node.get("inferred_type", "UNKNOWN"), "val": None}
        trace.append(f"Var({node['name']}) -> syn.type={attrs['type']}")
        return attrs

    if kind == "UnaryOp":
        sub = _eval_s_node(node["operand"], trace)
        val = None
        if sub["val"] is not None:
            val = (-sub["val"]) if node["op"] == "-" else (not sub["val"])
        res_type = "BOOL" if node["op"] == "NOT" else sub["type"]
        trace.append(f"UnaryOp({node['op']}) -> syn.type={res_type}, syn.val={val}")
        return {"type": res_type, "val": val}

    if kind == "BinOp":
        left = _eval_s_node(node["left"], trace)
        right = _eval_s_node(node["right"], trace)
        op = node["op"]
        if op in {">", "<", ">=", "<=", "==", "!=", "AND", "OR"}:
            res_type = "BOOL"
        elif "FLOAT" in (left["type"], right["type"]):
            res_type = "FLOAT"
        else:
            res_type = left["type"]
        val = _apply_const_op(op, left["val"], right["val"])
        trace.append(f"BinOp({op}) -> syn.type={res_type}, syn.val={val}")
        return {"type": res_type, "val": val}

    return {"type": node.get("inferred_type", "UNKNOWN"), "val": None}


def _apply_const_op(op, a, b):
    if a is None or b is None:
        return None
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/" and b != 0:
        return a // b if isinstance(a, int) and isinstance(b, int) else a / b
    if op == "%" and b != 0:
        return a % b
    if op == ">":
        return a > b
    if op == "<":
        return a < b
    if op == ">=":
        return a >= b
    if op == "<=":
        return a <= b
    if op == "==":
        return a == b
    if op == "!=":
        return a != b
    if op == "AND":
        return a and b
    if op == "OR":
        return a or b
    return None


def eval_l_attributed(program_ast):
    # L-attributed SDT evaluation (inherited + synthesized attributes, top-down):
    # passes inherited 'scope_depth' and declaration 'inh_type' down the AST.
    trace = []
    for fn in program_ast["functions"]:
        trace.append(f"SDT Action: enter FUNC {fn['name']} (inh.scope_depth=1, inh.ret_type={fn['return_type']})")
        _eval_l_block(fn["body"], scope_depth=1, trace=trace)
    trace.append("SDT Action: enter START (inh.scope_depth=1)")
    _eval_l_block(program_ast["start"], scope_depth=1, trace=trace)
    return trace


def _eval_l_block(block_node, scope_depth, trace):
    for stmt in block_node["stmts"]:
        kind = stmt["node"]
        if kind == "VarDecl":
            # Inherited type flows from <type> down to identifier entry.
            trace.append(f"L-Attr VarDecl({stmt['name']}): inh.type={stmt['var_type']}, inh.scope={scope_depth}")
        elif kind == "ArrayDecl":
            trace.append(f"L-Attr ArrayDecl({stmt['name']}): inh.type={stmt['var_type']}[], inh.scope={scope_depth}")
        elif kind == "Block":
            _eval_l_block(stmt, scope_depth + 1, trace)
        elif kind == "If":
            trace.append(f"SDT If (inh.scope={scope_depth})")
            _eval_l_block(stmt["then_block"], scope_depth + 1, trace)
            if stmt["else_branch"]:
                if stmt["else_branch"]["node"] == "If":
                    _eval_l_block({"stmts": [stmt["else_branch"]]}, scope_depth, trace)
                else:
                    _eval_l_block(stmt["else_branch"], scope_depth + 1, trace)
        elif kind in {"While", "DoWhile", "For"}:
            trace.append(f"SDT Loop({kind}) (inh.scope={scope_depth})")
            _eval_l_block(stmt["body"], scope_depth + 1, trace)
