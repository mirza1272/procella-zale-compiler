# This file defines Procella's simple register-based target instruction set,
# instruction costs, and target assembly formatting utilities.

REGISTERS = ["R0", "R1", "R2", "R3"]

# Cost model for instruction cost calculation.
INSTRUCTION_COSTS = {
    "FUNC": 0,
    "ENDFUNC": 0,
    "LABEL": 0,
    "LOAD_IMM": 1,
    "LOAD_MEM": 2,
    "STORE": 2,
    "MOV": 1,
    "ADD": 1,
    "SUB": 1,
    "MUL": 3,
    "DIV": 4,
    "MOD": 4,
    "NEG": 1,
    "NOT": 1,
    "CMP": 1,
    "ALLOC": 1,
    "ALOAD": 2,
    "ASTORE": 2,
    "JMP": 1,
    "JZ": 1,
    "PARAM": 1,
    "ARG": 1,
    "CALL": 2,
    "RET": 1,
    "IN": 1,
    "OUT": 1,
}


def make_target(op, *args, cost=None):
    # Build one target instruction dict with its cost.
    if cost is None:
        cost = INSTRUCTION_COSTS.get(op, 1)
    return {"op": op, "args": list(args), "cost": cost}


def calculate_total_cost(target_code):
    return sum(inst["cost"] for inst in target_code)


def format_target_code(target_code, show_cost=True):
    # Format target instructions into readable assembly-like text.
    lines = []
    for inst in target_code:
        op = inst["op"]
        args = ", ".join(str(a) for a in inst["args"])
        text = f"{op} {args}".strip()
        if op in {"FUNC", "ENDFUNC", "LABEL"}:
            line = f"{text}:" if op == "LABEL" else text
        else:
            line = f"  {text}"
        if show_cost:
            line = f"{line:<34} ; cost={inst['cost']}"
        lines.append(line)
    return "\n".join(lines)
