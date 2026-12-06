# This file generates Three-Address Code (TAC) from a semantically
# checked Zale AST for all mandatory programming constructs.

from phase5.tac_utils import create_tac_state, emit, new_label, new_temp


def generate_tac(annotated_ast):
    # Translate functions and the START block into a flat list of TAC instructions.
    state = create_tac_state()
    for fn in annotated_ast["functions"]:
        _gen_func(fn, state)
    emit(state, "FUNC_BEGIN", result="START")
    _gen_block(annotated_ast["start"], state)
    emit(state, "FUNC_END", result="START")
    return state["code"]


def _gen_func(fn, state):
    label = fn.get("tac_name", fn["name"])
    emit(state, "FUNC_BEGIN", result=label)
    for param in fn["params"]:
        emit(state, "PARAM", result=param["name"])
    _gen_block(fn["body"], state)
    emit(state, "FUNC_END", result=label)


def _gen_block(block, state):
    for stmt in block["stmts"]:
        _gen_stmt(stmt, state)


def _gen_stmt(stmt, state):
    kind = stmt["node"]
    if kind == "VarDecl":
        if stmt["init"] is not None:
            val = _gen_expr(stmt["init"], state)
            emit(state, "ASSIGN", arg1=val, result=stmt["name"])
    elif kind == "ArrayDecl":
        emit(state, "ARRAY_DECL", arg1=stmt["var_type"], arg2=stmt["size"], result=stmt["name"])
        for idx, item in enumerate(stmt["items"]):
            val = _gen_expr(item, state)
            emit(state, "ARRAY_STORE", arg1=str(idx), arg2=val, result=stmt["name"])
    elif kind == "Assign":
        _gen_assign(stmt, state)
    elif kind == "FuncCall":
        _gen_call(stmt, state, need_result=False)
    elif kind == "If":
        _gen_if(stmt, state)
    elif kind == "Switch":
        _gen_switch(stmt, state)
    elif kind == "While":
        _gen_while(stmt, state)
    elif kind == "DoWhile":
        _gen_do_while(stmt, state)
    elif kind == "For":
        _gen_for(stmt, state)
    elif kind == "Return":
        val = _gen_expr(stmt["value"], state) if stmt["value"] is not None else None
        emit(state, "RETURN", arg1=val)
    elif kind == "Break":
        if state["break_labels"]:
            emit(state, "GOTO", result=state["break_labels"][-1])
    elif kind == "Input":
        target = stmt["target"]
        if target["node"] == "Var":
            emit(state, "READ", arg1=target["name"])
        else:
            idx = _gen_expr(target["index"], state)
            temp = new_temp(state)
            emit(state, "READ", arg1=temp)
            emit(state, "ARRAY_STORE", arg1=idx, arg2=temp, result=target["name"])
    elif kind == "Print":
        for arg in stmt["args"]:
            val = _gen_expr(arg, state)
            emit(state, "PRINT", arg1=val)
    elif kind == "Block":
        _gen_block(stmt, state)


def _gen_assign(stmt, state):
    target = stmt["target"]
    rhs = _gen_expr(stmt["value"], state)
    op = stmt["op"]
    if target["node"] == "Var":
        if op == "=":
            emit(state, "ASSIGN", arg1=rhs, result=target["name"])
        else:
            temp = new_temp(state)
            emit(state, op[0], arg1=target["name"], arg2=rhs, result=temp)
            emit(state, "ASSIGN", arg1=temp, result=target["name"])
    else:
        idx = _gen_expr(target["index"], state)
        if op == "=":
            emit(state, "ARRAY_STORE", arg1=idx, arg2=rhs, result=target["name"])
        else:
            cur_val = new_temp(state)
            emit(state, "ARRAY_LOAD", arg1=target["name"], arg2=idx, result=cur_val)
            updated = new_temp(state)
            emit(state, op[0], arg1=cur_val, arg2=rhs, result=updated)
            emit(state, "ARRAY_STORE", arg1=idx, arg2=updated, result=target["name"])


def _gen_if(stmt, state):
    else_lbl = new_label(state)
    end_lbl = new_label(state)
    cond = _gen_expr(stmt["cond"], state)
    emit(state, "IF_FALSE", arg1=cond, result=else_lbl)
    _gen_block(stmt["then_block"], state)
    if stmt["else_branch"] is not None:
        emit(state, "GOTO", result=end_lbl)
        emit(state, "LABEL", result=else_lbl)
        if stmt["else_branch"]["node"] == "If":
            _gen_if(stmt["else_branch"], state)
        else:
            _gen_block(stmt["else_branch"], state)
        emit(state, "LABEL", result=end_lbl)
    else:
        emit(state, "LABEL", result=else_lbl)


def _gen_switch(stmt, state):
    sw_val = _gen_expr(stmt["expr"], state)
    end_lbl = new_label(state)
    case_labels = [new_label(state) for _ in stmt["cases"]]
    default_lbl = new_label(state) if stmt["default"] else end_lbl

    # Dispatch comparisons.
    for case, lbl in zip(stmt["cases"], case_labels):
        c_val = _gen_expr(case["value"], state)
        cmp_temp = new_temp(state)
        next_check = new_label(state)
        emit(state, "==", arg1=sw_val, arg2=c_val, result=cmp_temp)
        emit(state, "IF_FALSE", arg1=cmp_temp, result=next_check)
        emit(state, "GOTO", result=lbl)
        emit(state, "LABEL", result=next_check)
    emit(state, "GOTO", result=default_lbl)

    state["break_labels"].append(end_lbl)
    for case, lbl in zip(stmt["cases"], case_labels):
        emit(state, "LABEL", result=lbl)
        for s in case["stmts"]:
            _gen_stmt(s, state)
    if stmt["default"]:
        emit(state, "LABEL", result=default_lbl)
        for s in stmt["default"]:
            _gen_stmt(s, state)
    state["break_labels"].pop()
    emit(state, "LABEL", result=end_lbl)


def _gen_while(stmt, state):
    start_lbl = new_label(state)
    end_lbl = new_label(state)
    emit(state, "LABEL", result=start_lbl)
    cond = _gen_expr(stmt["cond"], state)
    emit(state, "IF_FALSE", arg1=cond, result=end_lbl)
    state["break_labels"].append(end_lbl)
    _gen_block(stmt["body"], state)
    state["break_labels"].pop()
    emit(state, "GOTO", result=start_lbl)
    emit(state, "LABEL", result=end_lbl)


def _gen_do_while(stmt, state):
    start_lbl = new_label(state)
    end_lbl = new_label(state)
    emit(state, "LABEL", result=start_lbl)
    state["break_labels"].append(end_lbl)
    _gen_block(stmt["body"], state)
    state["break_labels"].pop()
    cond = _gen_expr(stmt["cond"], state)
    emit(state, "IF_FALSE", arg1=cond, result=end_lbl)
    emit(state, "GOTO", result=start_lbl)
    emit(state, "LABEL", result=end_lbl)


def _gen_for(stmt, state):
    if stmt["init"] is not None:
        _gen_stmt(stmt["init"], state)
    start_lbl = new_label(state)
    end_lbl = new_label(state)
    emit(state, "LABEL", result=start_lbl)
    if stmt["cond"] is not None:
        cond = _gen_expr(stmt["cond"], state)
        emit(state, "IF_FALSE", arg1=cond, result=end_lbl)
    state["break_labels"].append(end_lbl)
    _gen_block(stmt["body"], state)
    state["break_labels"].pop()
    if stmt["update"] is not None:
        _gen_stmt(stmt["update"], state)
    emit(state, "GOTO", result=start_lbl)
    emit(state, "LABEL", result=end_lbl)


def _gen_call(node, state, need_result=True):
    arg_vals = [_gen_expr(arg, state) for arg in node["args"]]
    for val in arg_vals:
        emit(state, "ARG", arg1=val)
    fn_name = node.get("resolved_tac_name", node["name"])
    res = new_temp(state) if (need_result and node.get("inferred_type") != "VOID") else None
    emit(state, "CALL", arg1=fn_name, arg2=len(arg_vals), result=res)
    return res


def _gen_expr(node, state):
    kind = node["node"]
    if kind == "Literal":
        if node["lit_type"] == "BOOL":
            return "TRUE" if node["value"] else "FALSE"
        return str(node["value"])
    if kind == "Var":
        return node["name"]
    if kind == "ArrayAccess":
        idx = _gen_expr(node["index"], state)
        temp = new_temp(state)
        emit(state, "ARRAY_LOAD", arg1=node["name"], arg2=idx, result=temp)
        return temp
    if kind == "FuncCall":
        return _gen_call(node, state, need_result=True)
    if kind == "UnaryOp":
        sub = _gen_expr(node["operand"], state)
        temp = new_temp(state)
        emit(state, "UNARY", arg1=node["op"], arg2=sub, result=temp)
        return temp
    if kind == "BinOp":
        left = _gen_expr(node["left"], state)
        right = _gen_expr(node["right"], state)
        temp = new_temp(state)
        emit(state, node["op"], arg1=left, arg2=right, result=temp)
        return temp
    return "0"
