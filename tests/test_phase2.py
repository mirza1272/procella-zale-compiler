# This file tests Phase 2 (Lexical Analysis) independently on valid
# and invalid Zale programs and across small input buffer chunks.

from phase2.regex_patterns import compile_patterns
from phase2.scanner import scan_file, tokenize


def run_phase2_tests():
    # 1. Verify all regex patterns compile cleanly.
    compiled = compile_patterns()
    assert len(compiled) >= 10

    # 2. Verify valid example programs scan with zero lexical errors.
    for path in ("examples/basics_and_control.zale", "examples/loops_arrays_functions.zale"):
        tokens, errors = scan_file(path, buffer_size=16)
        assert not errors, f"Unexpected lexical errors in {path}: {errors}"
        assert tokens[-1]["type"] == "EOF"

    # 3. Verify all 5 literal types, keywords vs IDs, operators, and comments.
    sample = """
    // single line comment
    /* multi
       line comment */
    INT count = 42;
    FLOAT avg = 3.5;
    CHAR ch = 'Z';
    STRING msg = "Ok";
    BOOL flag = TRUE;
    count += 1;
    BOOL check = (count >= 10) AND NOT FALSE;
    """
    tokens, errors = tokenize(sample, buffer_size=8)
    assert not errors
    types = {tok["type"] for tok in tokens}
    for expected_type in ("KEYWORD", "ID", "INT_LIT", "FLOAT_LIT", "CHAR_LIT", "STRING_LIT", "BOOL_LIT", "ASSIGN_OP", "REL_OP", "LOGICAL_OP", "DELIMITER"):
        assert expected_type in types, f"Missing token type {expected_type}"

    # 4. Verify lexical errors are detected with line numbers.
    _, bad_errors = scan_file("tests/invalid_lexical.zale")
    messages = [e["message"] for e in bad_errors]
    assert len(bad_errors) >= 7, f"Expected >= 7 errors, got {bad_errors}"
    assert any("Malformed integer" in m for m in messages)
    assert any("Malformed float" in m for m in messages)
    assert any("Empty character" in m for m in messages)
    assert any("Malformed character" in m for m in messages)
    assert any("Invalid character" in m for m in messages)
    assert any("Unterminated string" in m for m in messages)
    assert any("Unterminated multi-line comment" in m for m in messages)
    assert all(e["line"] >= 1 for e in bad_errors)

    print("Phase 2 tests PASSED.")


if __name__ == "__main__":
    run_phase2_tests()
