# This file implements Zale's symbol table with nested scope management
# and support for function overloading.


def create_symbol_table():
    # Initialize global scope (level 0) and a history list for inspection.
    global_scope = {"name": "global", "level": 0, "symbols": {}}
    return {
        "scopes": [global_scope],
        "functions": {},  # name -> list of overload signatures
        "history": [global_scope],
    }


def enter_scope(st, name):
    level = len(st["scopes"])
    scope = {"name": name, "level": level, "symbols": {}}
    st["scopes"].append(scope)
    st["history"].append(scope)
    return scope


def exit_scope(st):
    if len(st["scopes"]) > 1:
        st["scopes"].pop()


def declare_variable(st, name, var_type, kind="var", size=None, line=1):
    # Insert variable/array/param into the current scope; reject redeclaration.
    current = st["scopes"][-1]
    if name in current["symbols"]:
        prev = current["symbols"][name]
        return False, f"Line {line}: Redeclared identifier '{name}' (already declared at line {prev['line']})"
    current["symbols"][name] = {
        "name": name,
        "kind": kind,
        "type": var_type,
        "size": size,
        "scope": current["name"],
        "level": current["level"],
        "line": line,
    }
    return True, None


def lookup_variable(st, name):
    # Search from innermost scope outward to global scope.
    for scope in reversed(st["scopes"]):
        if name in scope["symbols"]:
            return scope["symbols"][name]
    return None


def declare_function(st, name, return_type, params, line=1):
    # Register a function signature; allow overloading when parameter types differ.
    sig = tuple((p["var_type"], p["is_array"]) for p in params)
    overloads = st["functions"].setdefault(name, [])
    for existing in overloads:
        if existing["signature"] == sig:
            return False, f"Line {line}: Redeclared function '{name}' with same parameter types"

    # Use plain name if unique, or append parameter types for overloaded TAC labels.
    label_suffix = "_".join(p["var_type"] + ("Arr" if p["is_array"] else "") for p in params)
    tac_name = f"{name}_{label_suffix}" if label_suffix else name
    entry = {
        "name": name,
        "return_type": return_type,
        "params": params,
        "signature": sig,
        "tac_name": tac_name,
        "line": line,
    }
    overloads.append(entry)
    return True, entry


def resolve_function(st, name, arg_types, can_widen_fn):
    # Find a matching function overload (exact match preferred, then safe widening).
    overloads = st["functions"].get(name)
    if not overloads:
        return None, f"Undeclared function '{name}'"

    # 1. Try exact parameter match.
    for fn in overloads:
        if len(fn["signature"]) == len(arg_types) and _exact_match(fn["signature"], arg_types):
            return fn, None

    # 2. Try safe implicit widening (e.g. INT -> FLOAT).
    matches = []
    for fn in overloads:
        if len(fn["signature"]) == len(arg_types):
            if all(_param_compatible(p_t, is_arr, a_t, can_widen_fn) for (p_t, is_arr), a_t in zip(fn["signature"], arg_types)):
                matches.append(fn)

    if len(matches) == 1:
        return matches[0], None
    if len(matches) > 1:
        return None, f"Ambiguous overloaded call to '{name}' with arguments {arg_types}"
    return None, f"No matching overload for '{name}' with argument types {arg_types}"


def _exact_match(sig, arg_types):
    for (p_type, is_arr), a_type in zip(sig, arg_types):
        expected = f"{p_type}[]" if is_arr else p_type
        if expected != a_type:
            return False
    return True


def _param_compatible(p_type, is_arr, a_type, can_widen_fn):
    if is_arr:
        return a_type == f"{p_type}[]"
    return can_widen_fn(a_type, p_type)
