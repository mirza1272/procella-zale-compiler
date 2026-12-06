# This file selects target instructions for optimized TAC and assigns
# registers using the Phase 7 register allocator.

from phase6.local_opts import parse_const
from phase7.register_allocator import assign_reg, create_reg_state, flush_dirty, get_reg, load_operand
from phase7.target_isa import calculate_total_cost, make_target

ARITH_MAP = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD"}
REL_LOG_OPS = {"==", "!=", ">", "<", ">=", "<=", "AND", "OR"}


def generate_target_code(tac):
    # Translate optimized TAC into target instructions, returning (code, reg_map, total_cost).
    state = create_reg_state()
    out = []

    for inst in tac:
        op = inst["op"]
        a1, a2, res = inst["arg1"], inst["arg2"], inst["result"]

        if op == "FUNC_BEGIN":
            flush_dirty(state, out)
            out.append(make_target("FUNC", res))
        elif op == "FUNC_END":
            flush_dirty(state, out)
            out.append(make_target("ENDFUNC", res))
        elif op == "LABEL":
            flush_dirty(state, out)
            out.append(make_target("LABEL", res))
        elif op == "PARAM":
            out.append(make_target("PARAM", res))
        elif op == "ARRAY_DECL":
            out.append(make_target("ALLOC", res, a1, a2))
        elif op == "ASSIGN":
            r_src = load_operand(state, a1, out)
            if a1.startswith("t") or parse_const(a1)[0]:
                # Reuse register or move into destination register.
                r_dst = get_reg(state, res, out, avoid=(r_src,))
                out.append(make_target("MOV", r_dst, r_src))
                assign_reg(state, res, r_dst)
            else:
                r_dst = get_reg(state, res, out, avoid=(r_src,))
                out.append(make_target("MOV", r_dst, r_src))
                assign_reg(state, res, r_dst)
        elif op in ARITH_MAP:
            r1 = load_operand(state, a1, out)
            r2 = load_operand(state, a2, out, avoid=(r1,))
            r_dst = get_reg(state, res, out)
            out.append(make_target(ARITH_MAP[op], r_dst, r1, r2))
            assign_reg(state, res, r_dst)
        elif op in REL_LOG_OPS:
            r1 = load_operand(state, a1, out)
            r2 = load_operand(state, a2, out, avoid=(r1,))
            r_dst = get_reg(state, res, out)
            out.append(make_target("CMP", r_dst, r1, r2, op))
            assign_reg(state, res, r_dst)
        elif op == "UNARY":
            r_src = load_operand(state, a2, out)
            r_dst = get_reg(state, res, out)
            isa_op = "NEG" if a1 == "-" else "NOT"
            out.append(make_target(isa_op, r_dst, r_src))
            assign_reg(state, res, r_dst)
        elif op == "ARRAY_LOAD":
            r_idx = load_operand(state, a2, out)
            r_dst = get_reg(state, res, out)
            out.append(make_target("ALOAD", r_dst, a1, r_idx))
            assign_reg(state, res, r_dst)
        elif op == "ARRAY_STORE":
            r_idx = load_operand(state, a1, out)
            r_val = load_operand(state, a2, out, avoid=(r_idx,))
            out.append(make_target("ASTORE", res, r_idx, r_val))
        elif op == "GOTO":
            flush_dirty(state, out)
            out.append(make_target("JMP", res))
        elif op == "IF_FALSE":
            flush_dirty(state, out, clear=False)
            r_cond = load_operand(state, a1, out)
            out.append(make_target("JZ", r_cond, res))
            flush_dirty(state, out, clear=True)
        elif op == "ARG":
            # Flush any buffered values before passing argument.
            flush_dirty(state, out, clear=False)
            out.append(make_target("ARG", a1))
        elif op == "CALL":
            flush_dirty(state, out, clear=True)
            if res:
                r_dst = get_reg(state, res, out)
                out.append(make_target("CALL", a1, a2, r_dst))
                assign_reg(state, res, r_dst)
            else:
                out.append(make_target("CALL", a1, a2))
        elif op == "RETURN":
            flush_dirty(state, out, clear=False)
            if a1 is not None:
                r_ret = load_operand(state, a1, out)
                out.append(make_target("RET", r_ret))
            else:
                out.append(make_target("RET"))
            flush_dirty(state, out, clear=True)
        elif op == "READ":
            flush_dirty(state, out)
            out.append(make_target("IN", a1))
        elif op == "PRINT":
            r_val = load_operand(state, a1, out)
            out.append(make_target("OUT", r_val))

    return out, state["temp_map"], calculate_total_cost(out)
