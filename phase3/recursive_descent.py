# This file implements a recursive descent parser for Zale.
# It consumes Phase 2 tokens, checks all mandatory constructs, and reports syntax errors.

from phase1.types_and_ops import DATA_TYPES, OPERATORS

TYPE_KEYWORDS = set(DATA_TYPES.keys())
ASSIGN_OPS = set(OPERATORS["assignment"])
REL_OPS = set(OPERATORS["relational"])
LITERALS = {"INT_LIT", "FLOAT_LIT", "CHAR_LIT", "STRING_LIT", "TRUE", "FALSE"}


def _current(state):
    return state["tokens"][state["pos"]]


def _peek(state, offset=0):
    idx = state["pos"] + offset
    if idx < len(state["tokens"]):
        return state["tokens"][idx]
    return state["tokens"][-1]


def _term(token):
    if token["type"] == "EOF":
        return "$"
    if token["type"] in {"ID", "INT_LIT", "FLOAT_LIT", "CHAR_LIT", "STRING_LIT"}:
        return token["type"]
    return token["lexeme"]


def _report_error(state, expected, token=None):
    tok = token if token is not None else _current(state)
    msg = f"Line {tok['line']}: Expected {expected}, found '{tok['lexeme']}'"
    state["errors"].append({"line": tok["line"], "message": msg})


def _expect(state, expected):
    tok = _current(state)
    if _term(tok) == expected:
        state["pos"] += 1
        return tok
    _report_error(state, f"'{expected}'", tok)
    return None


def _synchronize(state):
    # Skip tokens until the end of the current statement or block.
    while _term(_current(state)) != "$":
        lex = _term(_current(state))
        state["pos"] += 1
        if lex in {";", "}"}:
            return


def _count(state, key):
    state["counts"][key] = state["counts"].get(key, 0) + 1


def parse_tokens(tokens):
    # Entry point: parse a complete Zale program token stream.
    state = {"tokens": tokens, "pos": 0, "errors": [], "counts": {}}
    _parse_program(state)
    if _term(_current(state)) != "$":
        _report_error(state, "end of file")
    return len(state["errors"]) == 0, state["counts"], state["errors"]


def _parse_program(state):
    while _term(_current(state)) == "FUNC":
        _parse_func_decl(state)
    if _expect(state, "START"):
        _parse_block(state)


def _parse_func_decl(state):
    _expect(state, "FUNC")
    _count(state, "functions")
    tok = _current(state)
    if _term(tok) in TYPE_KEYWORDS or _term(tok) == "VOID":
        state["pos"] += 1
    else:
        _report_error(state, "return type or VOID")
    _expect(state, "ID")
    _expect(state, "(")
    if _term(_current(state)) != ")":
        _parse_param_list(state)
    _expect(state, ")")
    _parse_block(state)


def _parse_param_list(state):
    while True:
        tok = _current(state)
        if _term(tok) in TYPE_KEYWORDS:
            state["pos"] += 1
        else:
            _report_error(state, "parameter type")
        _expect(state, "ID")
        if _term(_current(state)) == "[":
            state["pos"] += 1
            _expect(state, "]")
        if _term(_current(state)) == ",":
            state["pos"] += 1
        else:
            break


def _parse_block(state):
    if not _expect(state, "{"):
        return
    while _term(_current(state)) not in {"}", "$"}:
        before = state["pos"]
        _parse_stmt(state)
        # Prevent infinite loop if an error made no forward progress.
        if state["pos"] == before:
            _synchronize(state)
    _expect(state, "}")


def _parse_stmt(state):
    cur = _term(_current(state))
    if cur in TYPE_KEYWORDS:
        _parse_decl_stmt(state)
    elif cur == "ID":
        _parse_id_stmt(state)
    elif cur == "IF":
        _parse_if_stmt(state)
    elif cur == "SWITCH":
        _parse_switch_stmt(state)
    elif cur == "WHILE":
        _parse_while_stmt(state)
    elif cur == "DO":
        _parse_do_while_stmt(state)
    elif cur == "FOR":
        _parse_for_stmt(state)
    elif cur == "RETURN":
        _parse_return_stmt(state)
    elif cur == "BREAK":
        state["pos"] += 1
        _expect(state, ";")
    elif cur == "INPUT":
        _parse_input_stmt(state)
    elif cur == "PRINT":
        _parse_output_stmt(state)
    elif cur == "{":
        _parse_block(state)
    else:
        _report_error(state, "valid statement")
        _synchronize(state)


def _parse_decl_stmt(state):
    state["pos"] += 1  # type keyword
    _expect(state, "ID")
    cur = _term(_current(state))
    if cur == "[":
        _count(state, "arrays")
        state["pos"] += 1
        if _term(_current(state)) == "INT_LIT":
            state["pos"] += 1
            _expect(state, "]")
            if _term(_current(state)) == "=":
                state["pos"] += 1
                _expect(state, "{")
                _parse_expr_list(state)
                _expect(state, "}")
        else:
            _expect(state, "]")
            _expect(state, "=")
            _expect(state, "{")
            _parse_expr_list(state)
            _expect(state, "}")
        _expect(state, ";")
    elif cur == "=":
        _count(state, "declarations")
        state["pos"] += 1
        _parse_expr(state)
        _expect(state, ";")
    else:
        _count(state, "declarations")
        _expect(state, ";")


def _parse_id_stmt(state):
    nxt = _term(_peek(state, 1))
    if nxt == "(":
        _parse_func_call(state)
        _expect(state, ";")
    else:
        _parse_assign_expr(state)
        _expect(state, ";")


def _parse_assign_expr(state):
    _count(state, "assignments")
    _parse_lvalue(state)
    if _term(_current(state)) in ASSIGN_OPS:
        state["pos"] += 1
    else:
        _report_error(state, "assignment operator")
    _parse_expr(state)


def _parse_lvalue(state):
    _expect(state, "ID")
    if _term(_current(state)) == "[":
        state["pos"] += 1
        _parse_expr(state)
        _expect(state, "]")


def _parse_if_stmt(state):
    _expect(state, "IF")
    _count(state, "if_statements")
    _expect(state, "(")
    _parse_expr(state)
    _expect(state, ")")
    _parse_block(state)
    if _term(_current(state)) == "ELSE":
        state["pos"] += 1
        if _term(_current(state)) == "IF":
            _parse_if_stmt(state)
        else:
            _parse_block(state)


def _parse_switch_stmt(state):
    _expect(state, "SWITCH")
    _count(state, "switch_statements")
    _expect(state, "(")
    _parse_expr(state)
    _expect(state, ")")
    _expect(state, "{")
    if _term(_current(state)) != "CASE":
        _report_error(state, "at least one CASE clause")
    while _term(_current(state)) == "CASE":
        state["pos"] += 1
        if _term(_current(state)) in LITERALS:
            state["pos"] += 1
        else:
            _report_error(state, "case literal")
        _expect(state, ":")
        while _term(_current(state)) not in {"CASE", "DEFAULT", "}", "$"}:
            _parse_stmt(state)
    if _term(_current(state)) == "DEFAULT":
        state["pos"] += 1
        _expect(state, ":")
        while _term(_current(state)) not in {"}", "$"}:
            _parse_stmt(state)
    _expect(state, "}")


def _parse_while_stmt(state):
    _expect(state, "WHILE")
    _count(state, "loops")
    _expect(state, "(")
    _parse_expr(state)
    _expect(state, ")")
    _parse_block(state)


def _parse_do_while_stmt(state):
    _expect(state, "DO")
    _count(state, "loops")
    _parse_block(state)
    _expect(state, "WHILE")
    _expect(state, "(")
    _parse_expr(state)
    _expect(state, ")")
    _expect(state, ";")


def _parse_for_stmt(state):
    _expect(state, "FOR")
    _count(state, "loops")
    _expect(state, "(")
    cur = _term(_current(state))
    if cur in TYPE_KEYWORDS:
        state["pos"] += 1
        _expect(state, "ID")
        _expect(state, "=")
        _parse_expr(state)
    elif cur == "ID":
        _parse_assign_expr(state)
    _expect(state, ";")
    if _term(_current(state)) != ";":
        _parse_expr(state)
    _expect(state, ";")
    if _term(_current(state)) == "ID":
        _parse_assign_expr(state)
    _expect(state, ")")
    _parse_block(state)


def _parse_func_call(state):
    _expect(state, "ID")
    _count(state, "function_calls")
    _expect(state, "(")
    if _term(_current(state)) != ")":
        _parse_expr_list(state)
    _expect(state, ")")


def _parse_return_stmt(state):
    _expect(state, "RETURN")
    _count(state, "returns")
    if _term(_current(state)) != ";":
        _parse_expr(state)
    _expect(state, ";")


def _parse_input_stmt(state):
    _expect(state, "INPUT")
    _count(state, "io_statements")
    _expect(state, "(")
    _parse_lvalue(state)
    _expect(state, ")")
    _expect(state, ";")


def _parse_output_stmt(state):
    _expect(state, "PRINT")
    _count(state, "io_statements")
    _expect(state, "(")
    _parse_expr_list(state)
    _expect(state, ")")
    _expect(state, ";")


def _parse_expr_list(state):
    _parse_expr(state)
    while _term(_current(state)) == ",":
        state["pos"] += 1
        _parse_expr(state)


def _parse_expr(state):
    _parse_or(state)


def _parse_or(state):
    _parse_and(state)
    while _term(_current(state)) == "OR":
        state["pos"] += 1
        _parse_and(state)


def _parse_and(state):
    _parse_not(state)
    while _term(_current(state)) == "AND":
        state["pos"] += 1
        _parse_not(state)


def _parse_not(state):
    if _term(_current(state)) == "NOT":
        state["pos"] += 1
        _parse_not(state)
    else:
        _parse_rel(state)


def _parse_rel(state):
    _parse_add(state)
    if _term(_current(state)) in REL_OPS:
        state["pos"] += 1
        _parse_add(state)


def _parse_add(state):
    _parse_mul(state)
    while _term(_current(state)) in {"+", "-"}:
        state["pos"] += 1
        _parse_mul(state)


def _parse_mul(state):
    _parse_unary(state)
    while _term(_current(state)) in {"*", "/", "%"}:
        state["pos"] += 1
        _parse_unary(state)


def _parse_unary(state):
    if _term(_current(state)) == "-":
        state["pos"] += 1
        _parse_unary(state)
    else:
        _parse_primary(state)


def _parse_primary(state):
    cur = _term(_current(state))
    if cur == "(":
        state["pos"] += 1
        _parse_expr(state)
        _expect(state, ")")
    elif cur in LITERALS:
        state["pos"] += 1
    elif cur == "ID":
        nxt = _term(_peek(state, 1))
        if nxt == "(":
            _parse_func_call(state)
        elif nxt == "[":
            state["pos"] += 1
            state["pos"] += 1  # consume '['
            _parse_expr(state)
            _expect(state, "]")
        else:
            state["pos"] += 1
    else:
        _report_error(state, "expression")
