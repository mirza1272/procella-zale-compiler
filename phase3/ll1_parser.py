# This file transforms Zale's BNF grammar into LL(1) form, computes FIRST
# and FOLLOW sets, builds an LL(1) parsing table, and runs table-driven parsing.

from phase3.token_utils import tokens_to_terminals

LL1_START = "<program>"

# Zale grammar after left-recursion elimination and left factoring.
LL1_GRAMMAR = {
    "<program>": [["<func_list>", "START", "<block>"]],
    "<func_list>": [["<func_decl>", "<func_list>"], ["EPSILON"]],
    "<func_decl>": [["FUNC", "<return_type>", "ID", "(", "<param_list_opt>", ")", "<block>"]],
    "<return_type>": [["<type>"], ["VOID"]],
    "<type>": [["INT"], ["FLOAT"], ["CHAR"], ["STRING"], ["BOOL"]],
    "<param_list_opt>": [["<param_list>"], ["EPSILON"]],
    "<param_list>": [["<param>", "<param_list_tail>"]],
    "<param_list_tail>": [[",", "<param>", "<param_list_tail>"], ["EPSILON"]],
    "<param>": [["<type>", "ID", "<param_arr_opt>"]],
    "<param_arr_opt>": [["[", "]"], ["EPSILON"]],
    "<block>": [["{", "<stmt_list>", "}"]],
    "<stmt_list>": [["<stmt>", "<stmt_list>"], ["EPSILON"]],
    "<stmt>": [
        ["<decl_stmt>"],
        ["<id_stmt>"],
        ["<if_stmt>"],
        ["<switch_stmt>"],
        ["<while_stmt>"],
        ["<do_while_stmt>"],
        ["<for_stmt>"],
        ["<return_stmt>"],
        ["<break_stmt>"],
        ["<input_stmt>"],
        ["<output_stmt>"],
        ["<block>"],
    ],
    "<decl_stmt>": [["<type>", "ID", "<decl_tail>"]],
    "<decl_tail>": [[";"], ["=", "<expr>", ";"], ["[", "<array_decl_tail>"]],
    "<array_decl_tail>": [["INT_LIT", "]", "<array_init_opt>", ";"], ["]", "=", "{", "<expr_list>", "}", ";"]],
    "<array_init_opt>": [["=", "{", "<expr_list>", "}"], ["EPSILON"]],
    "<id_stmt>": [["ID", "<id_stmt_tail>", ";"]],
    "<id_stmt_tail>": [
        ["(", "<arg_list_opt>", ")"],
        ["[", "<expr>", "]", "<assign_op>", "<expr>"],
        ["<assign_op>", "<expr>"],
    ],
    "<assign_expr>": [["ID", "<lvalue_tail>", "<assign_op>", "<expr>"]],
    "<lvalue>": [["ID", "<lvalue_tail>"]],
    "<lvalue_tail>": [["[", "<expr>", "]"], ["EPSILON"]],
    "<assign_op>": [["="], ["+="], ["-="], ["*="], ["/="], ["%="]],
    "<if_stmt>": [["IF", "(", "<expr>", ")", "<block>", "<else_part>"]],
    "<else_part>": [["ELSE", "<else_target>"], ["EPSILON"]],
    "<else_target>": [["<block>"], ["<if_stmt>"]],
    "<switch_stmt>": [["SWITCH", "(", "<expr>", ")", "{", "<case_list>", "<default_opt>", "}"]],
    "<case_list>": [["<case_clause>", "<case_list_tail>"]],
    "<case_list_tail>": [["<case_clause>", "<case_list_tail>"], ["EPSILON"]],
    "<case_clause>": [["CASE", "<literal>", ":", "<stmt_list>"]],
    "<default_opt>": [["DEFAULT", ":", "<stmt_list>"], ["EPSILON"]],
    "<while_stmt>": [["WHILE", "(", "<expr>", ")", "<block>"]],
    "<do_while_stmt>": [["DO", "<block>", "WHILE", "(", "<expr>", ")", ";"]],
    "<for_stmt>": [["FOR", "(", "<for_init_opt>", ";", "<expr_opt>", ";", "<for_update_opt>", ")", "<block>"]],
    "<for_init_opt>": [["<type>", "ID", "=", "<expr>"], ["<assign_expr>"], ["EPSILON"]],
    "<expr_opt>": [["<expr>"], ["EPSILON"]],
    "<for_update_opt>": [["<assign_expr>"], ["EPSILON"]],
    "<arg_list_opt>": [["<expr_list>"], ["EPSILON"]],
    "<expr_list>": [["<expr>", "<expr_list_tail>"]],
    "<expr_list_tail>": [[",", "<expr>", "<expr_list_tail>"], ["EPSILON"]],
    "<return_stmt>": [["RETURN", "<return_tail>"]],
    "<return_tail>": [[";"], ["<expr>", ";"]],
    "<break_stmt>": [["BREAK", ";"]],
    "<input_stmt>": [["INPUT", "(", "<lvalue>", ")", ";"]],
    "<output_stmt>": [["PRINT", "(", "<expr_list>", ")", ";"]],
    "<expr>": [["<or_expr>"]],
    "<or_expr>": [["<and_expr>", "<or_expr_p>"]],
    "<or_expr_p>": [["OR", "<and_expr>", "<or_expr_p>"], ["EPSILON"]],
    "<and_expr>": [["<not_expr>", "<and_expr_p>"]],
    "<and_expr_p>": [["AND", "<not_expr>", "<and_expr_p>"], ["EPSILON"]],
    "<not_expr>": [["NOT", "<not_expr>"], ["<rel_expr>"]],
    "<rel_expr>": [["<add_expr>", "<rel_expr_p>"]],
    "<rel_expr_p>": [["<rel_op>", "<add_expr>"], ["EPSILON"]],
    "<rel_op>": [[">"], ["<"], [">="], ["<="], ["=="], ["!="]],
    "<add_expr>": [["<mul_expr>", "<add_expr_p>"]],
    "<add_expr_p>": [["+", "<mul_expr>", "<add_expr_p>"], ["-", "<mul_expr>", "<add_expr_p>"], ["EPSILON"]],
    "<mul_expr>": [["<unary_expr>", "<mul_expr_p>"]],
    "<mul_expr_p>": [
        ["*", "<unary_expr>", "<mul_expr_p>"],
        ["/", "<unary_expr>", "<mul_expr_p>"],
        ["%", "<unary_expr>", "<mul_expr_p>"],
        ["EPSILON"],
    ],
    "<unary_expr>": [["-", "<unary_expr>"], ["<primary>"]],
    "<primary>": [["(", "<expr>", ")"], ["<literal>"], ["ID", "<primary_tail>"]],
    "<primary_tail>": [["(", "<arg_list_opt>", ")"], ["[", "<expr>", "]"], ["EPSILON"]],
    "<literal>": [["INT_LIT"], ["FLOAT_LIT"], ["CHAR_LIT"], ["STRING_LIT"], ["TRUE"], ["FALSE"]],
}


def is_non_terminal(symbol):
    return symbol.startswith("<") and symbol.endswith(">")


def first_of_sequence(seq, first_sets):
    # Compute FIRST set for a sequence of grammar symbols.
    result = set()
    for sym in seq:
        if sym == "EPSILON":
            result.add("EPSILON")
            return result
        if not is_non_terminal(sym):
            result.add(sym)
            return result
        result.update(first_sets[sym] - {"EPSILON"})
        if "EPSILON" not in first_sets[sym]:
            return result
    result.add("EPSILON")
    return result


def compute_first_sets(grammar):
    first_sets = {nt: set() for nt in grammar}
    changed = True
    while changed:
        changed = False
        for nt, prods in grammar.items():
            for rhs in prods:
                before = len(first_sets[nt])
                first_sets[nt].update(first_of_sequence(rhs, first_sets))
                if len(first_sets[nt]) > before:
                    changed = True
    return first_sets


def compute_follow_sets(grammar, start_symbol, first_sets):
    follow_sets = {nt: set() for nt in grammar}
    follow_sets[start_symbol].add("$")
    changed = True
    while changed:
        changed = False
        for nt, prods in grammar.items():
            for rhs in prods:
                for i, sym in enumerate(rhs):
                    if not is_non_terminal(sym):
                        continue
                    trailer = first_of_sequence(rhs[i + 1:], first_sets)
                    before = len(follow_sets[sym])
                    follow_sets[sym].update(trailer - {"EPSILON"})
                    if "EPSILON" in trailer:
                        follow_sets[sym].update(follow_sets[nt])
                    if len(follow_sets[sym]) > before:
                        changed = True
    return follow_sets


def build_ll1_table(grammar=LL1_GRAMMAR, start_symbol=LL1_START):
    first_sets = compute_first_sets(grammar)
    follow_sets = compute_follow_sets(grammar, start_symbol, first_sets)
    table = {nt: {} for nt in grammar}
    conflicts = []

    for nt, prods in grammar.items():
        for rhs in prods:
            first_rhs = first_of_sequence(rhs, first_sets)
            for term in first_rhs - {"EPSILON"}:
                if term in table[nt]:
                    conflicts.append((nt, term, table[nt][term], rhs))
                table[nt][term] = rhs
            if "EPSILON" in first_rhs:
                for term in follow_sets[nt]:
                    if term in table[nt]:
                        conflicts.append((nt, term, table[nt][term], rhs))
                    table[nt][term] = rhs

    return table, first_sets, follow_sets, conflicts


def parse_ll1(tokens, table, start_symbol=LL1_START):
    # Parse a token list using the LL(1) table and record each step.
    terminals = tokens_to_terminals(tokens)
    stack = ["$", start_symbol]
    pos = 0
    trace = []

    while stack:
        top = stack.pop()
        lookahead = terminals[pos]
        line = tokens[pos]["line"] if pos < len(tokens) else tokens[-1]["line"]

        if top == "$" and lookahead == "$":
            trace.append((" ".join(stack + [top]), " ".join(terminals[pos:]), "ACCEPT"))
            return True, trace, None

        if not is_non_terminal(top):
            if top == lookahead:
                trace.append((" ".join(stack + [top]), " ".join(terminals[pos:]), f"MATCH {top}"))
                pos += 1
            else:
                msg = f"Line {line}: Expected '{top}', found '{lookahead}'"
                trace.append((" ".join(stack + [top]), " ".join(terminals[pos:]), f"ERROR: {msg}"))
                return False, trace, msg
        else:
            prod = table.get(top, {}).get(lookahead)
            if prod is None:
                expected = ", ".join(sorted(table.get(top, {}).keys()))
                msg = f"Line {line}: Unexpected '{lookahead}' for {top} (expected {expected})"
                trace.append((" ".join(stack + [top]), " ".join(terminals[pos:]), f"ERROR: {msg}"))
                return False, trace, msg

            rhs_str = " ".join(prod)
            trace.append((" ".join(stack + [top]), " ".join(terminals[pos:]), f"{top} -> {rhs_str}"))
            if prod != ["EPSILON"]:
                for sym in reversed(prod):
                    stack.append(sym)

    return False, trace, "Unexpected end of stack"
