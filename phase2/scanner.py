# This file implements an FSM-based lexical analyzer (scanner) for Zale.
# It reads from the input buffer and outputs tokens and lexical errors.

from phase2.input_buffer import create_buffer, peek_char, next_char, retract_char, EOF_CHAR
from phase2.regex_patterns import (
    ALL_DELIMITERS,
    BOOL_KEYWORDS,
    LOGICAL_KEYWORDS,
    RESERVED_KEYWORDS,
)


def _make_token(token_type, lexeme, line):
    return {"type": token_type, "lexeme": lexeme, "line": line}


def _make_error(line, lexeme, message):
    return {"line": line, "lexeme": lexeme, "message": message}


def _scan_identifier_or_keyword(buf, start_line):
    # FSM for identifiers and keywords: [a-zA-Z_][a-zA-Z0-9_]*
    chars = []
    while True:
        ch = peek_char(buf)
        if ch.isalnum() or ch == "_":
            chars.append(next_char(buf))
        else:
            break
    lexeme = "".join(chars)
    if lexeme in BOOL_KEYWORDS:
        return _make_token("BOOL_LIT", lexeme, start_line)
    if lexeme in LOGICAL_KEYWORDS:
        return _make_token("LOGICAL_OP", lexeme, start_line)
    if lexeme in RESERVED_KEYWORDS:
        return _make_token("KEYWORD", lexeme, start_line)
    return _make_token("ID", lexeme, start_line)


def _scan_number(buf, start_line):
    # FSM for INT_LIT and FLOAT_LIT, also catching malformed numbers.
    chars = []
    while peek_char(buf).isdigit():
        chars.append(next_char(buf))

    if peek_char(buf) == ".":
        chars.append(next_char(buf))
        if not peek_char(buf).isdigit():
            # Drain any attached letters/dots so error message is clear.
            while peek_char(buf).isalnum() or peek_char(buf) in "._":
                chars.append(next_char(buf))
            return None, _make_error(start_line, "".join(chars), "Malformed float literal")
        while peek_char(buf).isdigit():
            chars.append(next_char(buf))
        # Reject extra decimal points or trailing letters like 1.2.3 or 1.2a.
        if peek_char(buf) == "." or peek_char(buf).isalpha() or peek_char(buf) == "_":
            while peek_char(buf).isalnum() or peek_char(buf) in "._":
                chars.append(next_char(buf))
            return None, _make_error(start_line, "".join(chars), "Malformed float literal")
        return _make_token("FLOAT_LIT", "".join(chars), start_line), None

    # Reject digits directly followed by letters like 12abc.
    if peek_char(buf).isalpha() or peek_char(buf) == "_":
        while peek_char(buf).isalnum() or peek_char(buf) == "_":
            chars.append(next_char(buf))
        return None, _make_error(start_line, "".join(chars), "Malformed integer literal")

    return _make_token("INT_LIT", "".join(chars), start_line), None


def _scan_char(buf, start_line):
    # FSM for single-quoted CHAR_LIT.
    chars = [next_char(buf)]  # opening '
    if peek_char(buf) in (EOF_CHAR, "\n"):
        return None, _make_error(start_line, "".join(chars), "Unterminated character literal")

    if peek_char(buf) == "'":
        chars.append(next_char(buf))
        return None, _make_error(start_line, "".join(chars), "Empty character literal")

    ch = next_char(buf)
    chars.append(ch)
    if ch == "\\" and peek_char(buf) not in (EOF_CHAR, "\n"):
        chars.append(next_char(buf))

    if peek_char(buf) == "'":
        chars.append(next_char(buf))
        return _make_token("CHAR_LIT", "".join(chars), start_line), None

    # Consume until closing quote or line end to report the bad literal cleanly.
    while peek_char(buf) not in (EOF_CHAR, "\n", "'"):
        chars.append(next_char(buf))
    if peek_char(buf) == "'":
        chars.append(next_char(buf))
        return None, _make_error(start_line, "".join(chars), "Malformed character literal")
    return None, _make_error(start_line, "".join(chars), "Unterminated character literal")


def _scan_string(buf, start_line):
    # FSM for double-quoted STRING_LIT.
    chars = [next_char(buf)]  # opening "
    while True:
        ch = peek_char(buf)
        if ch in (EOF_CHAR, "\n"):
            return None, _make_error(start_line, "".join(chars), "Unterminated string literal")
        if ch == "\\":
            chars.append(next_char(buf))
            if peek_char(buf) not in (EOF_CHAR, "\n"):
                chars.append(next_char(buf))
            continue
        if ch == '"':
            chars.append(next_char(buf))
            return _make_token("STRING_LIT", "".join(chars), start_line), None
        chars.append(next_char(buf))


def _scan_comment_or_slash(buf, start_line):
    # Handle '/', '/=', '//', and '/* ... */'.
    next_char(buf)  # consume '/'
    nxt = peek_char(buf)
    if nxt == "/":
        while peek_char(buf) not in (EOF_CHAR, "\n"):
            next_char(buf)
        return None, None
    if nxt == "*":
        next_char(buf)  # consume '*'
        while True:
            ch = next_char(buf)
            if ch == EOF_CHAR:
                return None, _make_error(start_line, "/*", "Unterminated multi-line comment")
            if ch == "*" and peek_char(buf) == "/":
                next_char(buf)
                return None, None
    if nxt == "=":
        next_char(buf)
        return _make_token("ASSIGN_OP", "/=", start_line), None
    return _make_token("ARITH_OP", "/", start_line), None


def _scan_operator(buf, start_line):
    # FSM for single- and two-character operators.
    ch = next_char(buf)
    nxt = peek_char(buf)

    if ch in (">", "<", "=") and nxt == "=":
        return _make_token("REL_OP", ch + next_char(buf), start_line), None
    if ch == "!" and nxt == "=":
        return _make_token("REL_OP", ch + next_char(buf), start_line), None
    if ch == "!":
        return None, _make_error(start_line, "!", "Unexpected character '!' (use NOT or !=)")
    if ch in (">", "<"):
        return _make_token("REL_OP", ch, start_line), None
    if ch == "=":
        return _make_token("ASSIGN_OP", "=", start_line), None
    if ch in ("+", "-", "*", "%"):
        if nxt == "=":
            return _make_token("ASSIGN_OP", ch + next_char(buf), start_line), None
        return _make_token("ARITH_OP", ch, start_line), None

    retract_char(buf)
    return None, _make_error(start_line, ch, f"Invalid character '{ch}'")


def tokenize(source_text, buffer_size=64):
    # Scan Zale source text and return (tokens, errors).
    buf = create_buffer(source_text, buffer_size=buffer_size)
    tokens = []
    errors = []

    while True:
        ch = peek_char(buf)
        if ch == EOF_CHAR:
            break

        if ch in " \t\r\n":
            next_char(buf)
            continue

        start_line = buf["line"]

        if ch.isalpha() or ch == "_":
            tokens.append(_scan_identifier_or_keyword(buf, start_line))
        elif ch.isdigit():
            tok, err = _scan_number(buf, start_line)
            if tok:
                tokens.append(tok)
            if err:
                errors.append(err)
        elif ch == "'":
            tok, err = _scan_char(buf, start_line)
            if tok:
                tokens.append(tok)
            if err:
                errors.append(err)
        elif ch == '"':
            tok, err = _scan_string(buf, start_line)
            if tok:
                tokens.append(tok)
            if err:
                errors.append(err)
        elif ch == "/":
            tok, err = _scan_comment_or_slash(buf, start_line)
            if tok:
                tokens.append(tok)
            if err:
                errors.append(err)
        elif ch in ALL_DELIMITERS:
            tokens.append(_make_token("DELIMITER", next_char(buf), start_line))
        elif ch in "+-*%><=!":
            tok, err = _scan_operator(buf, start_line)
            if tok:
                tokens.append(tok)
            if err:
                errors.append(err)
        else:
            bad = next_char(buf)
            errors.append(_make_error(start_line, bad, f"Invalid character '{bad}'"))

    tokens.append(_make_token("EOF", "$", buf["line"]))
    return tokens, errors


def scan_file(file_path, buffer_size=64):
    # Read a Zale source file and return (tokens, errors).
    with open(file_path, "r", encoding="utf-8") as handle:
        source_text = handle.read()
    return tokenize(source_text, buffer_size=buffer_size)
