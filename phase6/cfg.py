# This file splits TAC into functions, identifies basic blocks,
# and builds the Control-Flow Graph (CFG) for each function.


def split_into_functions(tac):
    # Group flat TAC into per-function chunks (from FUNC_BEGIN to FUNC_END).
    functions = []
    current = []
    for inst in tac:
        current.append(inst)
        if inst["op"] == "FUNC_END":
            functions.append(current)
            current = []
    if current:
        functions.append(current)
    return functions


def build_basic_blocks(func_tac):
    # Identify leaders and split function TAC into basic blocks.
    if not func_tac:
        return []

    leaders = {0}
    for i, inst in enumerate(func_tac):
        op = inst["op"]
        if op in {"LABEL", "FUNC_BEGIN", "FUNC_END"}:
            leaders.add(i)
        if op in {"GOTO", "IF_FALSE", "RETURN"} and i + 1 < len(func_tac):
            leaders.add(i + 1)

    sorted_leaders = sorted(leaders)
    blocks = []
    for idx, start in enumerate(sorted_leaders):
        end = sorted_leaders[idx + 1] if idx + 1 < len(sorted_leaders) else len(func_tac)
        blocks.append({"id": f"B{idx}", "insts": func_tac[start:end]})
    return blocks


def build_cfg(blocks):
    # Connect basic blocks with successor and predecessor edges.
    label_to_block = {}
    for b in blocks:
        for inst in b["insts"]:
            if inst["op"] == "LABEL":
                label_to_block[inst["result"]] = b["id"]

    succs = {b["id"]: [] for b in blocks}
    preds = {b["id"]: [] for b in blocks}

    for i, b in enumerate(blocks):
        if not b["insts"]:
            continue
        last_op = b["insts"][-1]["op"]
        last_res = b["insts"][-1]["result"]
        next_id = blocks[i + 1]["id"] if i + 1 < len(blocks) else None

        if last_op == "GOTO":
            if last_res in label_to_block:
                succs[b["id"]].append(label_to_block[last_res])
        elif last_op == "IF_FALSE":
            if next_id:
                succs[b["id"]].append(next_id)
            if last_res in label_to_block and label_to_block[last_res] not in succs[b["id"]]:
                succs[b["id"]].append(label_to_block[last_res])
        elif last_op not in {"RETURN", "FUNC_END"} and next_id:
            succs[b["id"]].append(next_id)

    for src, targets in succs.items():
        for dst in targets:
            if src not in preds[dst]:
                preds[dst].append(src)

    return {"blocks": blocks, "succs": succs, "preds": preds}


def format_cfg(cfg):
    # Format basic blocks and CFG edges for display.
    lines = []
    for b in cfg["blocks"]:
        targets = ", ".join(cfg["succs"][b["id"]]) or "END"
        lines.append(f"{b['id']} -> [{targets}] ({len(b['insts'])} insts)")
    return "\n".join(lines)
