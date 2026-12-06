# This file implements DAG-based target code generation for expressions,
# reusing Phase 4's DAG builder so shared subexpressions are computed once.

from phase4.dag_builder import build_expression_dag
from phase7.target_isa import REGISTERS, calculate_total_cost, make_target

OP_MAP = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD"}


def generate_from_dag(expr_ast):
    # Build a DAG for expr_ast and emit target instructions bottom-up.
    root_id, dag_nodes = build_expression_dag(expr_ast)
    code = []
    node_reg = {}
    free_regs = list(REGISTERS)

    def alloc_reg():
        return free_regs.pop(0) if free_regs else REGISTERS[-1]

    for node in dag_nodes:
        nid = node["id"]
        label = node["label"]
        children = node["children"]

        if not children:
            reg = alloc_reg()
            op = "LOAD_IMM" if _is_literal(label) else "LOAD_MEM"
            code.append(make_target(op, reg, label))
            node_reg[nid] = reg
        elif len(children) == 1:
            c_reg = node_reg[children[0]]
            reg = c_reg
            isa_op = "NEG" if label == "-" else "NOT"
            code.append(make_target(isa_op, reg, c_reg))
            node_reg[nid] = reg
        else:
            left_reg = node_reg[children[0]]
            right_reg = node_reg[children[1]]
            res_reg = alloc_reg()
            if label in OP_MAP:
                code.append(make_target(OP_MAP[label], res_reg, left_reg, right_reg))
            else:
                code.append(make_target("CMP", res_reg, left_reg, right_reg, label))
            node_reg[nid] = res_reg

    return code, dag_nodes, node_reg[root_id], calculate_total_cost(code)


def _is_literal(text):
    if text in {"True", "False", "TRUE", "FALSE"}:
        return True
    if text.startswith("'") or text.startswith('"'):
        return True
    try:
        float(text)
        return True
    except ValueError:
        return False
