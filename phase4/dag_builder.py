# This file builds a Directed Acyclic Graph (DAG) for AST expressions
# so identical subexpressions share the same node.


def build_expression_dag(expr_node):
    # Return (root_id, nodes_list) where shared subexpressions are deduplicated.
    dag = {"nodes": [], "lookup": {}}
    root_id = _visit(expr_node, dag)
    return root_id, dag["nodes"]


def _get_or_create(dag, key, label, children):
    if key in dag["lookup"]:
        return dag["lookup"][key]
    node_id = len(dag["nodes"])
    dag["nodes"].append({"id": node_id, "label": label, "children": children})
    dag["lookup"][key] = node_id
    return node_id


def _visit(node, dag):
    kind = node["node"]
    if kind == "Literal":
        key = ("Literal", node["lit_type"], node["value"])
        return _get_or_create(dag, key, str(node["value"]), [])
    if kind == "Var":
        key = ("Var", node["name"])
        return _get_or_create(dag, key, node["name"], [])
    if kind == "UnaryOp":
        child_id = _visit(node["operand"], dag)
        key = ("UnaryOp", node["op"], child_id)
        return _get_or_create(dag, key, node["op"], [child_id])
    if kind == "BinOp":
        left_id = _visit(node["left"], dag)
        right_id = _visit(node["right"], dag)
        key = ("BinOp", node["op"], left_id, right_id)
        return _get_or_create(dag, key, node["op"], [left_id, right_id])
    if kind == "ArrayAccess":
        idx_id = _visit(node["index"], dag)
        key = ("ArrayAccess", node["name"], idx_id)
        return _get_or_create(dag, key, f"{node['name']}[]", [idx_id])
    if kind == "FuncCall":
        arg_ids = tuple(_visit(arg, dag) for arg in node["args"])
        key = ("FuncCall", node["name"], arg_ids)
        return _get_or_create(dag, key, f"{node['name']}()", list(arg_ids))
    return _get_or_create(dag, ("Other", kind), kind, [])


def format_dag(nodes):
    # Return readable lines showing each DAG node and its child node IDs.
    lines = []
    for n in nodes:
        kids = ", ".join(f"n{c}" for c in n["children"]) if n["children"] else "-"
        lines.append(f"n{n['id']}: {n['label']}  [children: {kids}]")
    return "\n".join(lines)
