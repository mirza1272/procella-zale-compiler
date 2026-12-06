# This file implements an operator precedence parser for Zale expressions
# using the precedence and associativity levels defined in Phase 1.

from phase3.token_utils import token_to_terminal

BINARY_OPS = {"+", "-", "*", "/", "%", ">", "<", ">=", "<=", "==", "!=", "AND", "OR"}
REL_OPS = {">", "<", ">=", "<=", "==", "!="}
OPERAND_TERMS = {"ID", "INT_LIT", "FLOAT_LIT", "CHAR_LIT", "STRING_LIT", "TRUE", "FALSE"}

# Precedence numbers from Phase 1 (higher number binds tighter).
OP_PREC = {
    "OR": 2,
    "AND": 3,
    "NOT": 4,
    ">": 5, "<": 5, ">=": 5, "<=": 5, "==": 5, "!=": 5,
    "+": 6, "-": 6,
    "*": 7, "/": 7, "%": 7,
    "UMINUS": 8,
}
RIGHT_ASSOC = {"NOT", "UMINUS"}


def get_relation(top_op, next_op):
    # Return '<', '=', '>', or None (error) between two operator symbols.
    if top_op == "$" and next_op == "$":
        return "="
    if top_op == "(" and next_op == ")":
        return "="
    if top_op == "$":
        return "<"
    if next_op == "$":
        return ">"
    if top_op == "(":
        return "<"
    if next_op == "(":
        return "<"
    if next_op == ")":
        return ">"
    if top_op == ")":
        return ">"

    p_top = OP_PREC[top_op]
    p_next = OP_PREC[next_op]
    if top_op in REL_OPS and next_op in REL_OPS:
        return None  # Relational operators are non-associative.
    if p_top < p_next:
        return "<"
    if p_top > p_next:
        return ">"
    return "<" if next_op in RIGHT_ASSOC else ">"


def _normalize_expr_tokens(tokens):
    # Convert operands to 'id' and distinguish unary '-' ('UMINUS') from binary '-'.
    items = []
    prev_was_operand = False
    for tok in tokens:
        if tok["type"] == "EOF":
            continue
        term = token_to_terminal(tok)
        if term in OPERAND_TERMS:
            if prev_was_operand:
                return None, f"Line {tok['line']}: Missing operator before '{tok['lexeme']}'"
            items.append(("id", tok["lexeme"], tok["line"]))
            prev_was_operand = True
        elif term == "-" and not prev_was_operand:
            items.append(("UMINUS", "-", tok["line"]))
            prev_was_operand = False
        elif term == "(":
            if prev_was_operand:
                return None, f"Line {tok['line']}: Missing operator before '('"
            items.append((term, tok["lexeme"], tok["line"]))
            prev_was_operand = False
        elif term == ")":
            if not prev_was_operand:
                return None, f"Line {tok['line']}: Unexpected ')'"
            items.append((term, tok["lexeme"], tok["line"]))
            prev_was_operand = True
        elif term == "NOT":
            if prev_was_operand:
                return None, f"Line {tok['line']}: Missing operator before 'NOT'"
            items.append((term, tok["lexeme"], tok["line"]))
            prev_was_operand = False
        elif term in BINARY_OPS:
            if not prev_was_operand:
                return None, f"Line {tok['line']}: Missing left operand for '{tok['lexeme']}'"
            items.append((term, tok["lexeme"], tok["line"]))
            prev_was_operand = False
        else:
            return None, f"Line {tok['line']}: Unexpected token '{tok['lexeme']}' in expression"
    items.append(("$", "$", tokens[-1]["line"] if tokens else 1))
    return items, None


def parse_expression_precedence(tokens):
    # Parse an expression using operator precedence relations and return (ok, trace, error).
    items, err = _normalize_expr_tokens(tokens)
    if err:
        return False, [], err

    op_stack = ["$"]
    val_stack = []
    trace = []
    idx = 0

    while idx < len(items):
        sym, lex, line = items[idx]
        if sym == "id":
            val_stack.append(lex)
            trace.append((" ".join(op_stack), lex, "SHIFT operand"))
            idx += 1
            continue

        top_op = op_stack[-1]
        rel = get_relation(top_op, sym)
        if rel is None:
            msg = f"Line {line}: Non-associative relational operator '{sym}' cannot be chained"
            trace.append((" ".join(op_stack), sym, f"ERROR: {msg}"))
            return False, trace, msg

        if rel == "<":
            op_stack.append(sym)
            trace.append((" ".join(op_stack), sym, f"SHIFT ({top_op} <. {sym})"))
            idx += 1
        elif rel == "=":
            if top_op == "$" and sym == "$":
                if len(val_stack) != 1:
                    return False, trace, "Invalid expression structure"
                trace.append((" ".join(op_stack), sym, "ACCEPT"))
                return True, trace, None
            op_stack.pop()
            trace.append((" ".join(op_stack), sym, "MATCH ')'"))
            idx += 1
        else:  # rel == ">" -> REDUCE
            op = op_stack.pop()
            if op in {"NOT", "UMINUS"}:
                if len(val_stack) < 1:
                    return False, trace, f"Line {line}: Missing operand for '{op}'"
                a = val_stack.pop()
                val_stack.append(f"({op} {a})")
            else:
                if len(val_stack) < 2:
                    return False, trace, f"Line {line}: Missing operand for '{op}'"
                b = val_stack.pop()
                a = val_stack.pop()
                val_stack.append(f"({a} {op} {b})")
            trace.append((" ".join(op_stack), sym, f"REDUCE {op} -> {val_stack[-1]}"))

    return False, trace, "Incomplete expression"
