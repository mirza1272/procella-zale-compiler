# This file checks that Zale's keywords, operators, delimiters, and BNF
# grammar are internally consistent without implementing later compiler phases.

from phase1.keywords import KEYWORDS, DELIMITERS
from phase1.types_and_ops import DATA_TYPES, OPERATORS, PRECEDENCE_TABLE
from phase1.grammar import BNF_PRODUCTIONS, START_SYMBOL

# Non-keyword lexical tokens used in the BNF grammar.
LEXICAL_TOKENS = {"ID", "INT_LIT", "FLOAT_LIT", "CHAR_LIT", "STRING_LIT", "EPSILON"}


def collect_valid_terminals():
    # Gather every terminal symbol defined in Zale's specification.
    terminals = set(KEYWORDS.keys())
    terminals.update(DELIMITERS.keys())
    terminals.update(LEXICAL_TOKENS)
    for op_list in OPERATORS.values():
        terminals.update(op_list)
    return terminals


def check_grammar_consistency():
    # Verify every symbol in the BNF productions is either a defined
    # non-terminal or a defined terminal, and check reachability.
    errors = []
    non_terminals = set(BNF_PRODUCTIONS.keys())
    valid_terminals = collect_valid_terminals()

    if START_SYMBOL not in non_terminals:
        errors.append(f"Start symbol {START_SYMBOL} is not defined.")

    used_non_terminals = {START_SYMBOL}

    for lhs, alternatives in BNF_PRODUCTIONS.items():
        for rhs in alternatives:
            for symbol in rhs.split():
                if symbol.startswith("<") and symbol.endswith(">"):
                    if symbol not in non_terminals:
                        errors.append(f"Undefined non-terminal {symbol} in {lhs}")
                    used_non_terminals.add(symbol)
                elif symbol not in valid_terminals:
                    errors.append(f"Undefined terminal '{symbol}' in {lhs}")

    unused = non_terminals - used_non_terminals
    for symbol in sorted(unused):
        errors.append(f"Unreachable non-terminal {symbol}")

    # Verify every data type is also registered as a keyword.
    for dtype in DATA_TYPES:
        if dtype not in KEYWORDS:
            errors.append(f"Data type {dtype} missing from KEYWORDS")

    return errors


def print_summary():
    # Print a concise Phase 1 specification summary.
    errors = check_grammar_consistency()
    print("Procella Compiler - Phase 1 Specification Check")
    print(f"Keywords: {len(KEYWORDS)}")
    print(f"Data Types: {', '.join(DATA_TYPES.keys())}")
    print(f"Non-Terminals: {len(BNF_PRODUCTIONS)}")
    print(f"Precedence Levels: {len(PRECEDENCE_TABLE)}")

    if errors:
        print("Consistency check FAILED:")
        for err in errors:
            print(f"  - {err}")
        return False

    print("Consistency check PASSED: all grammar symbols and types match.")
    return True
