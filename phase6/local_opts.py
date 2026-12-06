# This file implements local basic-block optimizations on TAC:
# constant folding, constant propagation, copy propagation, and DAG/CSE.

BINARY_OPS = {"+", "-", "*", "/", "%", "==", "!=", ">", "<", ">=", "<="}


def parse_const(val):
    # Return (is_const, python_value) for literal TAC operands.
    if val is None or not isinstance(val, str):
        return False, None
    if val in {"TRUE", "FALSE"}:
        return True, val == "TRUE"
    if (val.startswith("'") and val.endswith("'")) or (val.startswith('"') and val.endswith('"')):
        return True, val
    try:
        return True, int(val)
    except ValueError:
        pass
    try:
        return True, float(val)
    except ValueError:
        return False, None


def format_const(val):
    if isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    return str(val)


def _eval_binary(op, a, b):
    if isinstance(a, str) or isinstance(b, str):
        if op == "==":
            return a == b
        if op == "!=":
            return a != b
        return None
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/" and b != 0:
        return a // b if isinstance(a, int) and isinstance(b, int) else a / b
    if op == "%" and b != 0 and isinstance(a, int) and isinstance(b, int):
        return a % b
    if op == "==":
        return a == b
    if op == "!=":
        return a != b
    if op == ">":
        return a > b
    if op == "<":
        return a < b
    if op == ">=":
        return a >= b
    if op == "<=":
        return a <= b
    return None


def _is_ident(val):
    if not val or not isinstance(val, str):
        return False
    is_c, _ = parse_const(val)
    return not is_c


def _replace_operand(val, consts, copies):
    if not _is_ident(val):
        return val, None
    if val in consts:
        return consts[val], "const_prop"
    if val in copies:
        return copies[val], "copy_prop"
    return val, None


def optimize_block_local(insts, stats):
    # Apply constant/copy propagation, constant folding, and DAG-based CSE to one block.
    consts = {}
    copies = {}
    dag_exprs = {}  # (op, a1, a2) -> temp_or_var holding that value
    out = []

    def invalidate(name):
        consts.pop(name, None)
        copies.pop(name, None)
        for k in [k for k, v in copies.items() if v == name]:
            del copies[k]
        for expr_key in [k for k, holder in dag_exprs.items() if holder == name or name in k[1:]]:
            del dag_exprs[expr_key]

    for inst in insts:
        cur = dict(inst)
        op = cur["op"]

        # Replace read operands using known constants or copies.
        if op not in {"LABEL", "FUNC_BEGIN", "FUNC_END", "PARAM", "ARRAY_DECL", "GOTO", "READ"}:
            if cur["arg1"] is not None:
                new_a1, kind = _replace_operand(cur["arg1"], consts, copies)
                if kind:
                    cur["arg1"] = new_a1
                    stats[kind] += 1
            if cur["arg2"] is not None and op != "CALL":
                new_a2, kind = _replace_operand(cur["arg2"], consts, copies)
                if kind:
                    cur["arg2"] = new_a2
                    stats[kind] += 1

        # Constant folding for unary operations.
        if op == "UNARY":
            is_c, val = parse_const(cur["arg2"])
            if is_c and isinstance(val, (int, float, bool)):
                folded = (-val) if cur["arg1"] == "-" else (not val)
                cur = {"op": "ASSIGN", "arg1": format_const(folded), "arg2": None, "result": cur["result"]}
                op = "ASSIGN"
                stats["const_fold"] += 1

        # Constant folding and logical folding for binary operations.
        if op in BINARY_OPS or op in {"AND", "OR"}:
            c1, v1 = parse_const(cur["arg1"])
            c2, v2 = parse_const(cur["arg2"])
            if c1 and c2:
                if op == "AND" and isinstance(v1, bool) and isinstance(v2, bool):
                    folded = v1 and v2
                elif op == "OR" and isinstance(v1, bool) and isinstance(v2, bool):
                    folded = v1 or v2
                else:
                    folded = _eval_binary(op, v1, v2)
                if folded is not None:
                    cur = {"op": "ASSIGN", "arg1": format_const(folded), "arg2": None, "result": cur["result"]}
                    op = "ASSIGN"
                    stats["const_fold"] += 1

        # Invalidate previous bindings for the target before recording new DAG entry.
        if op in BINARY_OPS or op in {"AND", "OR", "UNARY", "ARRAY_LOAD"}:
            invalidate(cur["result"])

        # DAG-based Common Subexpression Elimination (CSE) for pure binary ops.
        if op in BINARY_OPS or op in {"AND", "OR"}:
            key = (op, cur["arg1"], cur["arg2"])
            if key in dag_exprs:
                holder = dag_exprs[key]
                cur = {"op": "ASSIGN", "arg1": holder, "arg2": None, "result": cur["result"]}
                op = "ASSIGN"
                stats["cse"] += 1
            else:
                if cur["result"] not in {cur["arg1"], cur["arg2"]}:
                    dag_exprs[key] = cur["result"]

        # Update tracking maps after this instruction defines or modifies values.
        if op == "ASSIGN":
            dst = cur["result"]
            invalidate(dst)
            is_c, _ = parse_const(cur["arg1"])
            if is_c:
                consts[dst] = cur["arg1"]
            elif _is_ident(cur["arg1"]) and cur["arg1"] != dst:
                copies[dst] = cur["arg1"]
        elif op == "READ":
            invalidate(cur["arg1"])
        elif op == "CALL":
            if cur["result"]:
                invalidate(cur["result"])
            # Function calls may mutate arrays or external state.
            consts.clear()
            copies.clear()
            dag_exprs.clear()
        elif op == "ARRAY_STORE":
            for expr_key in [k for k in dag_exprs if k[0] == "ARRAY_LOAD"]:
                del dag_exprs[expr_key]

        out.append(cur)

    return out
