# This file implements a generic bottom-up shift-reduce parsing driver
# that executes SHIFT, REDUCE, ACCEPT, and ERROR actions from LR tables.

from phase3.token_utils import tokens_to_terminals


def run_shift_reduce(tokens, action_table, goto_table, productions):
    # Drive bottom-up parsing on tokens and record every stack/input/action step.
    terminals = tokens_to_terminals(tokens)
    stack = [0]
    symbols = []
    pos = 0
    trace = []

    while True:
        state = stack[-1]
        lookahead = terminals[pos]
        line = tokens[pos]["line"] if pos < len(tokens) else tokens[-1]["line"]
        action = action_table.get(state, {}).get(lookahead)

        stack_str = " ".join(str(s) for s in stack)
        input_str = " ".join(terminals[pos:])

        if action is None:
            expected = ", ".join(sorted(action_table.get(state, {}).keys()))
            msg = f"Line {line}: Unexpected '{lookahead}' (expected {expected})"
            trace.append((stack_str, input_str, f"ERROR: {msg}"))
            return False, trace, msg

        kind, value = action
        if kind == "SHIFT":
            trace.append((stack_str, input_str, f"SHIFT {value}"))
            symbols.append(lookahead)
            stack.append(value)
            pos += 1
        elif kind == "REDUCE":
            lhs, rhs = productions[value]
            rhs_len = 0 if rhs == ["EPSILON"] else len(rhs)
            for _ in range(rhs_len):
                stack.pop()
                symbols.pop()
            top_state = stack[-1]
            next_state = goto_table.get(top_state, {}).get(lhs)
            if next_state is None:
                msg = f"Line {line}: Missing GOTO for ({top_state}, {lhs})"
                trace.append((stack_str, input_str, f"ERROR: {msg}"))
                return False, trace, msg
            symbols.append(lhs)
            stack.append(next_state)
            trace.append((stack_str, input_str, f"REDUCE {lhs} -> {' '.join(rhs)}"))
        elif kind == "ACCEPT":
            trace.append((stack_str, input_str, "ACCEPT"))
            return True, trace, None
        else:
            msg = f"Line {line}: Parsing conflict or invalid action {action}"
            trace.append((stack_str, input_str, f"ERROR: {msg}"))
            return False, trace, msg
