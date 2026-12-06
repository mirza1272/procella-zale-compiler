# This file builds an Abstract Syntax Tree (AST) from Phase 2 tokens
# after verifying syntax with Phase 3's recursive descent parser.

from phase1.types_and_ops import DATA_TYPES, OPERATORS
from phase3.recursive_descent import parse_tokens
from phase3.token_utils import token_to_terminal

TYPE_KEYWORDS = set(DATA_TYPES.keys())
ASSIGN_OPS = set(OPERATORS["assignment"])
REL_OPS = set(OPERATORS["relational"])
LITERAL_TERMS = {"INT_LIT", "FLOAT_LIT", "CHAR_LIT", "STRING_LIT", "TRUE", "FALSE"}


def _cur(state):
    return state["tokens"][state["pos"]]


def _peek(state, offset=0):
    idx = state["pos"] + offset
    return state["tokens"][idx] if idx < len(state["tokens"]) else state["tokens"][-1]


def _term(tok):
    return token_to_terminal(tok)


def _eat(state):
    tok = _cur(state)
    state["pos"] += 1
    return tok


def build_ast(tokens):
    # Reuse Phase 3 parser first so only syntactically valid programs build an AST.
    ok, _, errors = parse_tokens(tokens)
    if not ok:
        return None, errors
    state = {"tokens": tokens, "pos": 0}
    return _build_program(state), []


def _build_program(state):
    functions = []
    while _term(_cur(state)) == "FUNC":
        functions.append(_build_func_decl(state))
    start_tok = _eat(state)  # START
    start_block = _build_block(state)
    return {"node": "Program", "functions": functions, "start": start_block, "line": start_tok["line"]}


def _build_func_decl(state):
    func_tok = _eat(state)  # FUNC
    ret_type = _eat(state)["lexeme"]
    name = _eat(state)["lexeme"]
    _eat(state)  # (
    params = []
    while _term(_cur(state)) != ")":
        p_type = _eat(state)["lexeme"]
        p_name_tok = _eat(state)
        is_arr = False
        if _term(_cur(state)) == "[":
            _eat(state)
            _eat(state)
            is_arr = True
        params.append({
            "node": "Param",
            "var_type": p_type,
            "name": p_name_tok["lexeme"],
            "is_array": is_arr,
            "line": p_name_tok["line"],
        })
        if _term(_cur(state)) == ",":
            _eat(state)
    _eat(state)  # )
    body = _build_block(state)
    return {
        "node": "FuncDecl",
        "return_type": ret_type,
        "name": name,
        "params": params,
        "body": body,
        "line": func_tok["line"],
    }


def _build_block(state):
    open_tok = _eat(state)  # {
    stmts = []
    while _term(_cur(state)) not in {"}", "$"}:
        stmts.append(_build_stmt(state))
    _eat(state)  # }
    return {"node": "Block", "stmts": stmts, "line": open_tok["line"]}


def _build_stmt(state):
    cur = _term(_cur(state))
    if cur in TYPE_KEYWORDS:
        return _build_decl_stmt(state)
    if cur == "ID":
        return _build_id_stmt(state)
    if cur == "IF":
        return _build_if_stmt(state)
    if cur == "SWITCH":
        return _build_switch_stmt(state)
    if cur == "WHILE":
        return _build_while_stmt(state)
    if cur == "DO":
        return _build_do_while_stmt(state)
    if cur == "FOR":
        return _build_for_stmt(state)
    if cur == "RETURN":
        return _build_return_stmt(state)
    if cur == "BREAK":
        tok = _eat(state)
        _eat(state)  # ;
        return {"node": "Break", "line": tok["line"]}
    if cur == "INPUT":
        return _build_input_stmt(state)
    if cur == "PRINT":
        return _build_print_stmt(state)
    return _build_block(state)


def _build_decl_stmt(state):
    type_tok = _eat(state)
    name_tok = _eat(state)
    cur = _term(_cur(state))
    if cur == "[":
        _eat(state)  # [
        size = None
        if _term(_cur(state)) == "INT_LIT":
            size = int(_eat(state)["lexeme"])
        _eat(state)  # ]
        items = []
        if _term(_cur(state)) == "=":
            _eat(state)
            _eat(state)  # {
            items = _build_expr_list(state)
            _eat(state)  # }
            if size is None:
                size = len(items)
        _eat(state)  # ;
        return {
            "node": "ArrayDecl",
            "var_type": type_tok["lexeme"],
            "name": name_tok["lexeme"],
            "size": size,
            "items": items,
            "line": type_tok["line"],
        }
    init_expr = None
    if cur == "=":
        _eat(state)
        init_expr = _build_expr(state)
    _eat(state)  # ;
    return {
        "node": "VarDecl",
        "var_type": type_tok["lexeme"],
        "name": name_tok["lexeme"],
        "init": init_expr,
        "line": type_tok["line"],
    }


def _build_id_stmt(state):
    if _term(_peek(state, 1)) == "(":
        call = _build_func_call(state)
        _eat(state)  # ;
        return call
    assign = _build_assign_expr(state)
    _eat(state)  # ;
    return assign


def _build_assign_expr(state):
    target = _build_lvalue(state)
    op_tok = _eat(state)
    value = _build_expr(state)
    return {"node": "Assign", "target": target, "op": op_tok["lexeme"], "value": value, "line": op_tok["line"]}


def _build_lvalue(state):
    id_tok = _eat(state)
    if _term(_cur(state)) == "[":
        _eat(state)
        index = _build_expr(state)
        _eat(state)
        return {"node": "ArrayAccess", "name": id_tok["lexeme"], "index": index, "line": id_tok["line"]}
    return {"node": "Var", "name": id_tok["lexeme"], "line": id_tok["line"]}


def _build_if_stmt(state):
    if_tok = _eat(state)  # IF
    _eat(state)  # (
    cond = _build_expr(state)
    _eat(state)  # )
    then_block = _build_block(state)
    else_branch = None
    if _term(_cur(state)) == "ELSE":
        _eat(state)
        if _term(_cur(state)) == "IF":
            else_branch = _build_if_stmt(state)
        else:
            else_branch = _build_block(state)
    return {"node": "If", "cond": cond, "then_block": then_block, "else_branch": else_branch, "line": if_tok["line"]}


def _build_switch_stmt(state):
    sw_tok = _eat(state)  # SWITCH
    _eat(state)  # (
    expr = _build_expr(state)
    _eat(state)  # )
    _eat(state)  # {
    cases = []
    while _term(_cur(state)) == "CASE":
        case_tok = _eat(state)
        lit = _build_literal(_eat(state))
        _eat(state)  # :
        stmts = []
        while _term(_cur(state)) not in {"CASE", "DEFAULT", "}", "$"}:
            stmts.append(_build_stmt(state))
        cases.append({"node": "Case", "value": lit, "stmts": stmts, "line": case_tok["line"]})
    default_stmts = []
    if _term(_cur(state)) == "DEFAULT":
        _eat(state)
        _eat(state)  # :
        while _term(_cur(state)) not in {"}", "$"}:
            default_stmts.append(_build_stmt(state))
    _eat(state)  # }
    return {"node": "Switch", "expr": expr, "cases": cases, "default": default_stmts, "line": sw_tok["line"]}


def _build_while_stmt(state):
    w_tok = _eat(state)
    _eat(state)  # (
    cond = _build_expr(state)
    _eat(state)  # )
    body = _build_block(state)
    return {"node": "While", "cond": cond, "body": body, "line": w_tok["line"]}


def _build_do_while_stmt(state):
    d_tok = _eat(state)
    body = _build_block(state)
    _eat(state)  # WHILE
    _eat(state)  # (
    cond = _build_expr(state)
    _eat(state)  # )
    _eat(state)  # ;
    return {"node": "DoWhile", "body": body, "cond": cond, "line": d_tok["line"]}


def _build_for_stmt(state):
    f_tok = _eat(state)
    _eat(state)  # (
    init_node = None
    cur = _term(_cur(state))
    if cur in TYPE_KEYWORDS:
        t_tok = _eat(state)
        n_tok = _eat(state)
        _eat(state)  # =
        init_node = {"node": "VarDecl", "var_type": t_tok["lexeme"], "name": n_tok["lexeme"], "init": _build_expr(state), "line": t_tok["line"]}
    elif cur == "ID":
        init_node = _build_assign_expr(state)
    _eat(state)  # ;
    cond = _build_expr(state) if _term(_cur(state)) != ";" else None
    _eat(state)  # ;
    update = _build_assign_expr(state) if _term(_cur(state)) == "ID" else None
    _eat(state)  # )
    body = _build_block(state)
    return {"node": "For", "init": init_node, "cond": cond, "update": update, "body": body, "line": f_tok["line"]}


def _build_return_stmt(state):
    r_tok = _eat(state)
    val = None if _term(_cur(state)) == ";" else _build_expr(state)
    _eat(state)  # ;
    return {"node": "Return", "value": val, "line": r_tok["line"]}


def _build_input_stmt(state):
    i_tok = _eat(state)
    _eat(state)  # (
    target = _build_lvalue(state)
    _eat(state)  # )
    _eat(state)  # ;
    return {"node": "Input", "target": target, "line": i_tok["line"]}


def _build_print_stmt(state):
    p_tok = _eat(state)
    _eat(state)  # (
    args = _build_expr_list(state)
    _eat(state)  # )
    _eat(state)  # ;
    return {"node": "Print", "args": args, "line": p_tok["line"]}


def _build_func_call(state):
    id_tok = _eat(state)
    _eat(state)  # (
    args = [] if _term(_cur(state)) == ")" else _build_expr_list(state)
    _eat(state)  # )
    return {"node": "FuncCall", "name": id_tok["lexeme"], "args": args, "line": id_tok["line"]}


def _build_expr_list(state):
    items = [_build_expr(state)]
    while _term(_cur(state)) == ",":
        _eat(state)
        items.append(_build_expr(state))
    return items


def _build_expr(state):
    return _build_or(state)


def _build_or(state):
    node = _build_and(state)
    while _term(_cur(state)) == "OR":
        op = _eat(state)
        node = {"node": "BinOp", "op": op["lexeme"], "left": node, "right": _build_and(state), "line": op["line"]}
    return node


def _build_and(state):
    node = _build_not(state)
    while _term(_cur(state)) == "AND":
        op = _eat(state)
        node = {"node": "BinOp", "op": op["lexeme"], "left": node, "right": _build_not(state), "line": op["line"]}
    return node


def _build_not(state):
    if _term(_cur(state)) == "NOT":
        op = _eat(state)
        return {"node": "UnaryOp", "op": "NOT", "operand": _build_not(state), "line": op["line"]}
    return _build_rel(state)


def _build_rel(state):
    node = _build_add(state)
    if _term(_cur(state)) in REL_OPS:
        op = _eat(state)
        node = {"node": "BinOp", "op": op["lexeme"], "left": node, "right": _build_add(state), "line": op["line"]}
    return node


def _build_add(state):
    node = _build_mul(state)
    while _term(_cur(state)) in {"+", "-"}:
        op = _eat(state)
        node = {"node": "BinOp", "op": op["lexeme"], "left": node, "right": _build_mul(state), "line": op["line"]}
    return node


def _build_mul(state):
    node = _build_unary(state)
    while _term(_cur(state)) in {"*", "/", "%"}:
        op = _eat(state)
        node = {"node": "BinOp", "op": op["lexeme"], "left": node, "right": _build_unary(state), "line": op["line"]}
    return node


def _build_unary(state):
    if _term(_cur(state)) == "-":
        op = _eat(state)
        return {"node": "UnaryOp", "op": "-", "operand": _build_unary(state), "line": op["line"]}
    return _build_primary(state)


def _build_primary(state):
    cur = _term(_cur(state))
    if cur == "(":
        _eat(state)
        expr = _build_expr(state)
        _eat(state)
        return expr
    if cur in LITERAL_TERMS:
        return _build_literal(_eat(state))
    if _term(_peek(state, 1)) == "(":
        return _build_func_call(state)
    return _build_lvalue(state)


def _build_literal(tok):
    term = _term(tok)
    if term == "INT_LIT":
        return {"node": "Literal", "lit_type": "INT", "value": int(tok["lexeme"]), "line": tok["line"]}
    if term == "FLOAT_LIT":
        return {"node": "Literal", "lit_type": "FLOAT", "value": float(tok["lexeme"]), "line": tok["line"]}
    if term == "CHAR_LIT":
        return {"node": "Literal", "lit_type": "CHAR", "value": tok["lexeme"], "line": tok["line"]}
    if term == "STRING_LIT":
        return {"node": "Literal", "lit_type": "STRING", "value": tok["lexeme"], "line": tok["line"]}
    return {"node": "Literal", "lit_type": "BOOL", "value": tok["lexeme"] == "TRUE", "line": tok["line"]}
