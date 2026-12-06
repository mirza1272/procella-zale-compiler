# This file simulates execution of Phase 7 target instructions
# so compiled Zale programs can be run and verified directly.

from phase6.local_opts import parse_const
from phase7.target_isa import REGISTERS


def _resolve_value(operand, regs, frame):
    if operand in regs:
        return regs[operand]
    is_c, val = parse_const(operand)
    if is_c:
        if isinstance(val, str) and len(val) >= 2 and val[0] in ("'", '"') and val[-1] == val[0]:
            return val[1:-1]
        return val
    return frame.get(operand, 0)


def simulate_target_code(target_code, inputs=None, max_steps=10000):
    # Execute target instructions starting from FUNC START and return outputs and final state.
    func_starts = {}
    labels = {}
    for i, inst in enumerate(target_code):
        if inst["op"] == "FUNC":
            func_starts[inst["args"][0]] = i + 1
        elif inst["op"] == "LABEL":
            labels[inst["args"][0]] = i

    if "START" not in func_starts:
        raise ValueError("Missing START function in target code")

    regs = {r: 0 for r in REGISTERS}
    root_frame = {}
    call_stack = [{"frame": root_frame, "ret_pc": None, "ret_reg": None}]
    arg_queue = []
    input_queue = list(inputs or [])
    outputs = []
    pc = func_starts["START"]
    steps = 0

    while 0 <= pc < len(target_code) and steps < max_steps:
        steps += 1
        inst = target_code[pc]
        op = inst["op"]
        args = inst["args"]
        frame = call_stack[-1]["frame"]

        if op == "ENDFUNC":
            ctx = call_stack.pop()
            if ctx["ret_pc"] is None:
                break
            pc = ctx["ret_pc"]
            continue

        if op == "LABEL":
            pc += 1
        elif op == "LOAD_IMM":
            regs[args[0]] = _resolve_value(args[1], regs, frame)
            pc += 1
        elif op == "LOAD_MEM":
            regs[args[0]] = frame.get(args[1], 0)
            pc += 1
        elif op == "STORE":
            frame[args[0]] = regs[args[1]]
            pc += 1
        elif op == "MOV":
            regs[args[0]] = regs[args[1]]
            pc += 1
        elif op in {"ADD", "SUB", "MUL", "DIV", "MOD"}:
            a, b = regs[args[1]], regs[args[2]]
            if op == "ADD":
                regs[args[0]] = a + b
            elif op == "SUB":
                regs[args[0]] = a - b
            elif op == "MUL":
                regs[args[0]] = a * b
            elif op == "DIV":
                regs[args[0]] = a // b if isinstance(a, int) and isinstance(b, int) else a / b
            elif op == "MOD":
                regs[args[0]] = a % b
            pc += 1
        elif op == "NEG":
            regs[args[0]] = -regs[args[1]]
            pc += 1
        elif op == "NOT":
            regs[args[0]] = not regs[args[1]]
            pc += 1
        elif op == "CMP":
            a, b, cmp_op = regs[args[1]], regs[args[2]], args[3]
            if cmp_op == "==":
                regs[args[0]] = a == b
            elif cmp_op == "!=":
                regs[args[0]] = a != b
            elif cmp_op == ">":
                regs[args[0]] = a > b
            elif cmp_op == "<":
                regs[args[0]] = a < b
            elif cmp_op == ">=":
                regs[args[0]] = a >= b
            elif cmp_op == "<=":
                regs[args[0]] = a <= b
            elif cmp_op == "AND":
                regs[args[0]] = bool(a and b)
            elif cmp_op == "OR":
                regs[args[0]] = bool(a or b)
            pc += 1
        elif op == "ALLOC":
            frame[args[0]] = [0] * int(args[2])
            pc += 1
        elif op == "ALOAD":
            regs[args[0]] = frame[args[1]][int(regs[args[2]])]
            pc += 1
        elif op == "ASTORE":
            frame[args[0]][int(regs[args[1]])] = regs[args[2]]
            pc += 1
        elif op == "JMP":
            pc = labels[args[0]]
        elif op == "JZ":
            pc = labels[args[1]] if not regs[args[0]] else pc + 1
        elif op == "ARG":
            arg_queue.append(_resolve_value(args[0], regs, frame))
            pc += 1
        elif op == "PARAM":
            frame[args[0]] = arg_queue.pop(0)
            pc += 1
        elif op == "CALL":
            fn_name = args[0]
            ret_reg = args[2] if len(args) > 2 else None
            call_stack.append({"frame": {}, "ret_pc": pc + 1, "ret_reg": ret_reg})
            pc = func_starts[fn_name]
        elif op == "RET":
            ret_val = regs[args[0]] if args else None
            ctx = call_stack.pop()
            if ctx["ret_pc"] is None:
                break
            if ctx["ret_reg"] is not None:
                regs[ctx["ret_reg"]] = ret_val
            pc = ctx["ret_pc"]
        elif op == "IN":
            frame[args[0]] = input_queue.pop(0) if input_queue else 0
            pc += 1
        elif op == "OUT":
            outputs.append(regs[args[0]])
            pc += 1
        else:
            pc += 1

    return {"outputs": outputs, "memory": root_frame, "steps": steps}
