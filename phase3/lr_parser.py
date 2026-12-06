# This file builds LR(0), SLR(1), CLR(1), and LALR(1) item sets and
# ACTION/GOTO tables, detects conflicts, and demonstrates Zale parsing.

from phase3.ll1_parser import compute_first_sets, compute_follow_sets, first_of_sequence, is_non_terminal
from phase3.shift_reduce import run_shift_reduce

# Core Zale statement & expression grammar used to demonstrate all four LR methods.
ZALE_LR_GRAMMAR = {
    "<stmt>": [
        ["INT", "ID", "=", "<expr>", ";"],
        ["ID", "=", "<expr>", ";"],
        ["IF", "(", "<expr>", ")", "<block>"],
        ["IF", "(", "<expr>", ")", "<block>", "ELSE", "<block>"],
        ["PRINT", "(", "<expr>", ")", ";"],
    ],
    "<block>": [["{", "<stmt>", "}"]],
    "<expr>": [["<expr>", "+", "<term>"], ["<term>"]],
    "<term>": [["<term>", "*", "<factor>"], ["<factor>"]],
    "<factor>": [["(", "<expr>", ")"], ["ID"], ["INT_LIT"]],
}

# Small Zale-style lvalue grammar where SLR(1) has a conflict that CLR(1)/LALR(1) resolve.
SLR_CONFLICT_GRAMMAR = {
    "<assign>": [["<lval>", "=", "<rval>"], ["<rval>"]],
    "<lval>": [["-", "<rval>"], ["ID"]],
    "<rval>": [["<lval>"]],
}


def _augment_grammar(grammar, start_symbol):
    aug_start = "<S'>"
    aug_grammar = {aug_start: [[start_symbol]]}
    productions = [(aug_start, [start_symbol])]
    for nt, rhss in grammar.items():
        aug_grammar[nt] = [list(r) for r in rhss]
        for rhs in rhss:
            productions.append((nt, list(rhs)))
    return aug_start, aug_grammar, productions


def _terminals_of(productions):
    terms = set()
    for _, rhs in productions:
        for sym in rhs:
            if sym != "EPSILON" and not is_non_terminal(sym):
                terms.add(sym)
    terms.add("$")
    return terms


def _lr0_closure(items, productions):
    closure = set(items)
    changed = True
    while changed:
        changed = False
        for prod_idx, dot in list(closure):
            _, rhs = productions[prod_idx]
            if rhs != ["EPSILON"] and dot < len(rhs):
                sym = rhs[dot]
                if is_non_terminal(sym):
                    for idx, (lhs, _) in enumerate(productions):
                        if lhs == sym and (idx, 0) not in closure:
                            closure.add((idx, 0))
                            changed = True
    return frozenset(closure)


def _lr0_goto(item_set, symbol, productions):
    moved = set()
    for prod_idx, dot in item_set:
        _, rhs = productions[prod_idx]
        if rhs != ["EPSILON"] and dot < len(rhs) and rhs[dot] == symbol:
            moved.add((prod_idx, dot + 1))
    return _lr0_closure(moved, productions) if moved else frozenset()


def _build_lr0_automaton(productions):
    start_set = _lr0_closure({(0, 0)}, productions)
    states = [start_set]
    state_map = {start_set: 0}
    transitions = {}
    symbols = sorted({s for _, rhs in productions for s in rhs if s != "EPSILON"})

    i = 0
    while i < len(states):
        for sym in symbols:
            target = _lr0_goto(states[i], sym, productions)
            if target:
                if target not in state_map:
                    state_map[target] = len(states)
                    states.append(target)
                transitions[(i, sym)] = state_map[target]
        i += 1
    return states, transitions


def _add_action(action_table, conflicts, state, term, new_action, label):
    existing = action_table[state].get(term)
    if existing is not None and existing != new_action:
        conflicts.append(f"{label} conflict in state {state} on '{term}': {existing} vs {new_action}")
        return
    action_table[state][term] = new_action


def build_lr0(grammar, start_symbol):
    # Build LR(0) item sets and ACTION/GOTO tables (reduces on all terminals).
    _, _, productions = _augment_grammar(grammar, start_symbol)
    states, transitions = _build_lr0_automaton(productions)
    terminals = _terminals_of(productions)
    action_table = {i: {} for i in range(len(states))}
    goto_table = {i: {} for i in range(len(states))}
    conflicts = []

    for (state, sym), target in transitions.items():
        if is_non_terminal(sym):
            goto_table[state][sym] = target
        else:
            _add_action(action_table, conflicts, state, sym, ("SHIFT", target), "LR(0)")

    for idx, item_set in enumerate(states):
        for prod_idx, dot in item_set:
            lhs, rhs = productions[prod_idx]
            if rhs == ["EPSILON"] or dot == len(rhs):
                if prod_idx == 0:
                    _add_action(action_table, conflicts, idx, "$", ("ACCEPT", 0), "LR(0)")
                else:
                    for term in terminals:
                        _add_action(action_table, conflicts, idx, term, ("REDUCE", prod_idx), "LR(0)")

    return {
        "name": "LR(0)",
        "states": states,
        "productions": productions,
        "action": action_table,
        "goto": goto_table,
        "conflicts": conflicts,
    }


def build_slr1(grammar, start_symbol):
    # Build SLR(1) tables using LR(0) items and FOLLOW sets.
    aug_start, aug_grammar, productions = _augment_grammar(grammar, start_symbol)
    first_sets = compute_first_sets(aug_grammar)
    follow_sets = compute_follow_sets(aug_grammar, aug_start, first_sets)
    states, transitions = _build_lr0_automaton(productions)
    action_table = {i: {} for i in range(len(states))}
    goto_table = {i: {} for i in range(len(states))}
    conflicts = []

    for (state, sym), target in transitions.items():
        if is_non_terminal(sym):
            goto_table[state][sym] = target
        else:
            _add_action(action_table, conflicts, state, sym, ("SHIFT", target), "SLR(1)")

    for idx, item_set in enumerate(states):
        for prod_idx, dot in item_set:
            lhs, rhs = productions[prod_idx]
            if rhs == ["EPSILON"] or dot == len(rhs):
                if prod_idx == 0:
                    _add_action(action_table, conflicts, idx, "$", ("ACCEPT", 0), "SLR(1)")
                else:
                    for term in follow_sets[lhs]:
                        _add_action(action_table, conflicts, idx, term, ("REDUCE", prod_idx), "SLR(1)")

    return {
        "name": "SLR(1)",
        "states": states,
        "productions": productions,
        "action": action_table,
        "goto": goto_table,
        "conflicts": conflicts,
    }


def _lr1_closure(items, productions, first_sets):
    closure = set(items)
    changed = True
    while changed:
        changed = False
        for prod_idx, dot, la in list(closure):
            _, rhs = productions[prod_idx]
            if rhs != ["EPSILON"] and dot < len(rhs):
                sym = rhs[dot]
                if is_non_terminal(sym):
                    beta_la = rhs[dot + 1:] + [la]
                    lookaheads = first_of_sequence(beta_la, first_sets) - {"EPSILON"}
                    for idx, (lhs, _) in enumerate(productions):
                        if lhs == sym:
                            for term in lookaheads:
                                if (idx, 0, term) not in closure:
                                    closure.add((idx, 0, term))
                                    changed = True
    return frozenset(closure)


def _lr1_goto(item_set, symbol, productions, first_sets):
    moved = set()
    for prod_idx, dot, la in item_set:
        _, rhs = productions[prod_idx]
        if rhs != ["EPSILON"] and dot < len(rhs) and rhs[dot] == symbol:
            moved.add((prod_idx, dot + 1, la))
    return _lr1_closure(moved, productions, first_sets) if moved else frozenset()


def _build_clr1_automaton(productions, first_sets):
    start_set = _lr1_closure({(0, 0, "$")}, productions, first_sets)
    states = [start_set]
    state_map = {start_set: 0}
    transitions = {}
    symbols = sorted({s for _, rhs in productions for s in rhs if s != "EPSILON"})

    i = 0
    while i < len(states):
        for sym in symbols:
            target = _lr1_goto(states[i], sym, productions, first_sets)
            if target:
                if target not in state_map:
                    state_map[target] = len(states)
                    states.append(target)
                transitions[(i, sym)] = state_map[target]
        i += 1
    return states, transitions


def build_clr1(grammar, start_symbol):
    # Build canonical LR(1) item sets and ACTION/GOTO tables.
    _, aug_grammar, productions = _augment_grammar(grammar, start_symbol)
    first_sets = compute_first_sets(aug_grammar)
    states, transitions = _build_clr1_automaton(productions, first_sets)
    action_table = {i: {} for i in range(len(states))}
    goto_table = {i: {} for i in range(len(states))}
    conflicts = []

    for (state, sym), target in transitions.items():
        if is_non_terminal(sym):
            goto_table[state][sym] = target
        else:
            _add_action(action_table, conflicts, state, sym, ("SHIFT", target), "CLR(1)")

    for idx, item_set in enumerate(states):
        for prod_idx, dot, la in item_set:
            _, rhs = productions[prod_idx]
            if rhs == ["EPSILON"] or dot == len(rhs):
                if prod_idx == 0 and la == "$":
                    _add_action(action_table, conflicts, idx, "$", ("ACCEPT", 0), "CLR(1)")
                else:
                    _add_action(action_table, conflicts, idx, la, ("REDUCE", prod_idx), "CLR(1)")

    return {
        "name": "CLR(1)",
        "states": states,
        "productions": productions,
        "action": action_table,
        "goto": goto_table,
        "conflicts": conflicts,
    }


def build_lalr1(grammar, start_symbol):
    # Merge CLR(1) states that share the same LR(0) core to produce LALR(1).
    _, aug_grammar, productions = _augment_grammar(grammar, start_symbol)
    first_sets = compute_first_sets(aug_grammar)
    clr_states, clr_transitions = _build_clr1_automaton(productions, first_sets)

    core_to_id = {}
    old_to_new = {}
    merged_states = []

    for old_id, item_set in enumerate(clr_states):
        core = frozenset((prod_idx, dot) for prod_idx, dot, _ in item_set)
        if core not in core_to_id:
            core_to_id[core] = len(merged_states)
            merged_states.append(set())
        new_id = core_to_id[core]
        old_to_new[old_id] = new_id
        merged_states[new_id].update(item_set)

    states = [frozenset(s) for s in merged_states]
    action_table = {i: {} for i in range(len(states))}
    goto_table = {i: {} for i in range(len(states))}
    conflicts = []

    for (old_state, sym), old_target in clr_transitions.items():
        new_state = old_to_new[old_state]
        new_target = old_to_new[old_target]
        if is_non_terminal(sym):
            goto_table[new_state][sym] = new_target
        else:
            _add_action(action_table, conflicts, new_state, sym, ("SHIFT", new_target), "LALR(1)")

    for idx, item_set in enumerate(states):
        for prod_idx, dot, la in item_set:
            _, rhs = productions[prod_idx]
            if rhs == ["EPSILON"] or dot == len(rhs):
                if prod_idx == 0 and la == "$":
                    _add_action(action_table, conflicts, idx, "$", ("ACCEPT", 0), "LALR(1)")
                else:
                    _add_action(action_table, conflicts, idx, la, ("REDUCE", prod_idx), "LALR(1)")

    return {
        "name": "LALR(1)",
        "states": states,
        "productions": productions,
        "action": action_table,
        "goto": goto_table,
        "conflicts": conflicts,
    }


def parse_with_lr(tokens, lr_data):
    # Parse tokens using an LR table returned by build_lr0/slr1/clr1/lalr1.
    return run_shift_reduce(tokens, lr_data["action"], lr_data["goto"], lr_data["productions"])
