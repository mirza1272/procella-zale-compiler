# This file maps Phase 2 scanner tokens to the terminal symbols
# used in Zale's grammar and Phase 3 parsers.

VALUE_TOKEN_TYPES = {"ID", "INT_LIT", "FLOAT_LIT", "CHAR_LIT", "STRING_LIT"}


def token_to_terminal(token):
    # Convert one scanner token dict into a grammar terminal string.
    if token["type"] == "EOF":
        return "$"
    if token["type"] in VALUE_TOKEN_TYPES:
        return token["type"]
    return token["lexeme"]


def tokens_to_terminals(tokens):
    # Convert a list of scanner tokens into grammar terminal strings.
    return [token_to_terminal(tok) for tok in tokens]
