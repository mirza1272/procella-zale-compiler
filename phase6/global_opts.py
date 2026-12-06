# This file implements loop optimization (loop-invariant code motion),
# global unreachable-block & dead-code elimination, and machine-dependent peepholes.

from phase6.cfg import build_basic_blocks, build_cfg
from phase6.local_opts import parse_const

PURE_OPS = {"+", "-", "*", "/", "%", "==", "!=", ">", "<", ">=", "<=", "AND", "OR", "UNARY", "ASSIGN"}
SIDE_EFFECT_OPS = {
    "FUNC_BEGIN", "FUNC_END", "PARAM", "ARG", "CALL", "RETURN",
    "GOTO", "IF_FALSE", "LABEL", "ARRAY_DECL", "ARRAY_STORE", "READ", "PRINT",
}


def eliminate_unreachable_blocks(func_tac, stats):
    # Global CFG reachability: drop basic blocks unreachable from B0.
    blocks = build_basic_blocks(func_tac)
    cfg = build_cfg(blocks)
    if not blocks:
        return func_tac

    visited = set()
    queue = [blocks[0]["id"]]
    while queue:
        bid = queue.pop(0)
        if bid in visited:
            continue
        visited.add(bid)
        for nxt in cfg["succs"][bid]:
            if nxt not in visited:
                queue.append(nxt)

    kept = []
    for b in blocks:
        if b["id"] in visited or (b["insts"] and b["insts"][-1]["op"] == "FUNC_END"):
            kept.extend(b["insts"])
        else:
            stats["unreachable_removed"] += len(b["insts"])
    return kept


def hoist_loop_invariants(func_tac, stats):
    # Loop optimization: hoist pure loop-invariant expressions before simple loop headers.
    label_pos = {inst["result"]: i for i, inst in enumerate(func_tac) if inst["op"] == "LABEL"}
    loops = []
    for i, inst in enumerate(func_tac):
        if inst["op"] == "GOTO" and inst["result"] in label_pos:
            start = label_pos[inst["result"]]
            if start < i:
                loops.append((start, i))

    if not loops:
        return func_tac

    # Work on outermost or non-overlapping simple loops cleanly.
    result = list(func_tac)
    for start, end in sorted(loops, reverse=True):
        body = result[start + 1:end]
        # Avoid hoisting across nested loop headers or calls/reads inside the loop.
        if any(inst["op"] == "LABEL" for inst in body):
            continue

        modified = set()
        for inst in body:
            if inst["op"] not in SIDE_EFFECT_OPS and inst["result"]:
                modified.add(inst["result"])
            elif inst["op"] == "READ" and inst["arg1"]:
                modified.add(inst["arg1"])
            elif inst["op"] == "CALL" and inst["result"]:
                modified.add(inst["result"])

        def_counts = {}
        for inst in body:
            if inst["result"]:
                def_counts[inst["result"]] = def_counts.get(inst["result"], 0) + 1

        hoisted = []
        new_body = []
        # Hoist unconditional pure invariants, or safe temp invariants in the loop body.
        saw_branch = False
        safe_speculative_ops = {"+", "-", "*", "==", "!=", ">", "<", ">=", "<=", "AND", "OR", "UNARY", "ASSIGN"}
        for inst in body:
            op = inst["op"]
            if op in {"IF_FALSE", "GOTO", "RETURN"}:
                saw_branch = True

            can_hoist = (not saw_branch) or (op in safe_speculative_ops and str(inst["result"]).startswith("t"))
            if can_hoist and op in PURE_OPS and inst["result"] and def_counts.get(inst["result"], 0) == 1:
                operands = [x for x in (inst["arg1"], inst["arg2"]) if x is not None]
                # Check every variable operand is unmodified inside the loop.
                invariant = True
                for operand in operands:
                    if op == "UNARY" and operand == inst["arg1"]:
                        continue
                    is_c, _ = parse_const(operand)
                    if not is_c and (operand in modified or operand == inst["result"]):
                        invariant = False
                        break
                if invariant:
                    hoisted.append(inst)
                    modified.discard(inst["result"])
                    stats["loop_hoisted"] += 1
                    continue
            new_body.append(inst)

        if hoisted:
            result = result[:start] + hoisted + [result[start]] + new_body + result[end:]

    return result


def _used_vars(inst):
    op = inst["op"]
    used = []
    if op in {"FUNC_BEGIN", "FUNC_END", "PARAM", "LABEL", "GOTO", "ARRAY_DECL", "READ"}:
        return used
    if op == "CALL":
        return used
    if op in {"ARG", "RETURN", "PRINT", "IF_FALSE"}:
        if inst["arg1"] is not None:
            used.append(inst["arg1"])
        return used
    if op == "UNARY":
        if inst["arg2"] is not None:
            used.append(inst["arg2"])
        return used
    if inst["arg1"] is not None:
        used.append(inst["arg1"])
    if inst["arg2"] is not None:
        used.append(inst["arg2"])
    return used


def eliminate_dead_code(func_tac, stats):
    # Global dead-code elimination: drop pure assignments whose results are never read.
    changed = True
    current = list(func_tac)
    while changed:
        changed = False
        used = set()
        for inst in current:
            for u in _used_vars(inst):
                used.add(u)

        kept = []
        for inst in current:
            op = inst["op"]
            res = inst["result"]
            if op not in SIDE_EFFECT_OPS and res and res not in used:
                stats["dead_code"] += 1
                changed = True
                continue
            kept.append(inst)
        current = kept
    return current


def machine_dependent_peephole(func_tac, stats):
    # Algebraic identities, strength reduction (x * 2 -> x + x), and jump-to-next removal.
    out = []
    for i, inst in enumerate(func_tac):
        cur = dict(inst)
        op = cur["op"]
        a1, a2, res = cur["arg1"], cur["arg2"], cur["result"]

        if op == "+" and a2 == "0":
            cur = {"op": "ASSIGN", "arg1": a1, "arg2": None, "result": res}
            stats["machine_peephole"] += 1
        elif op == "+" and a1 == "0":
            cur = {"op": "ASSIGN", "arg1": a2, "arg2": None, "result": res}
            stats["machine_peephole"] += 1
        elif op == "-" and a2 == "0":
            cur = {"op": "ASSIGN", "arg1": a1, "arg2": None, "result": res}
            stats["machine_peephole"] += 1
        elif op == "*" and a2 == "1":
            cur = {"op": "ASSIGN", "arg1": a1, "arg2": None, "result": res}
            stats["machine_peephole"] += 1
        elif op == "*" and a1 == "1":
            cur = {"op": "ASSIGN", "arg1": a2, "arg2": None, "result": res}
            stats["machine_peephole"] += 1
        elif op == "*" and (a1 == "0" or a2 == "0"):
            cur = {"op": "ASSIGN", "arg1": "0", "arg2": None, "result": res}
            stats["machine_peephole"] += 1
        elif op == "/" and a2 == "1":
            cur = {"op": "ASSIGN", "arg1": a1, "arg2": None, "result": res}
            stats["machine_peephole"] += 1
        elif op == "*" and a2 == "2":
            # Strength reduction: replace expensive multiply-by-2 with addition.
            cur = {"op": "+", "arg1": a1, "arg2": a1, "result": res}
            stats["machine_peephole"] += 1
        elif op == "*" and a1 == "2":
            cur = {"op": "+", "arg1": a2, "arg2": a2, "result": res}
            stats["machine_peephole"] += 1
        elif op == "ASSIGN" and a1 == res:
            stats["machine_peephole"] += 1
            continue
        elif op == "GOTO" and i + 1 < len(func_tac):
            nxt = func_tac[i + 1]
            if nxt["op"] == "LABEL" and nxt["result"] == res:
                stats["machine_peephole"] += 1
                continue

        out.append(cur)
    return out
