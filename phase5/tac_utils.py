# This file provides helper utilities for Three-Address Code (TAC)
# generation: temporary names, label names, and readable TAC formatting.


def create_tac_state():
    return {"code": [], "temp_count": 0, "label_count": 0, "break_labels": []}


def new_temp(state):
    state["temp_count"] += 1
    return f"t{state['temp_count']}"


def new_label(state):
    state["label_count"] += 1
    return f"L{state['label_count']}"


def emit(state, op, arg1=None, arg2=None, result=None):
    # Append one structured TAC instruction dictionary.
    state["code"].append({"op": op, "arg1": arg1, "arg2": arg2, "result": result})


def format_tac(instructions):
    # Format TAC instructions into human-readable three-address code lines.
    lines = []
    for inst in instructions:
        op = inst["op"]
        a1, a2, res = inst["arg1"], inst["arg2"], inst["result"]
        if op == "LABEL":
            lines.append(f"{res}:")
        elif op == "FUNC_BEGIN":
            lines.append(f"FUNC_BEGIN {res}")
        elif op == "FUNC_END":
            lines.append(f"FUNC_END {res}")
        elif op == "PARAM":
            lines.append(f"  PARAM {res}")
        elif op == "ARG":
            lines.append(f"  ARG {a1}")
        elif op == "CALL":
            prefix = f"{res} = " if res else ""
            lines.append(f"  {prefix}CALL {a1}, {a2}")
        elif op == "RETURN":
            lines.append(f"  RETURN {a1}" if a1 is not None else "  RETURN")
        elif op == "GOTO":
            lines.append(f"  GOTO {res}")
        elif op == "IF_FALSE":
            lines.append(f"  IF_FALSE {a1} GOTO {res}")
        elif op == "ASSIGN":
            lines.append(f"  {res} = {a1}")
        elif op == "ARRAY_DECL":
            lines.append(f"  ARRAY {res}, {a1}, {a2}")
        elif op == "ARRAY_LOAD":
            lines.append(f"  {res} = {a1}[{a2}]")
        elif op == "ARRAY_STORE":
            lines.append(f"  {res}[{a1}] = {a2}")
        elif op == "UNARY":
            lines.append(f"  {res} = {a1} {a2}")
        elif op in {"READ", "PRINT"}:
            lines.append(f"  {op} {a1}")
        else:
            lines.append(f"  {res} = {a1} {op} {a2}")
    return "\n".join(lines)
