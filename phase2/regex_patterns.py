# This file defines the regular expressions for all Zale token categories
# and reuses keyword and operator sets from Phase 1.

import re
from phase1.keywords import KEYWORDS, DELIMITERS
from phase1.types_and_ops import OPERATORS

# Regular expressions for Zale token categories and ignored elements.
TOKEN_REGEX = {
    "COMMENT_LINE": r"//[^\n]*",
    "COMMENT_MULTI": r"/\*[\s\S]*?\*/",
    "WHITESPACE": r"[ \t\r\n]+",
    "FLOAT_LIT": r"[0-9]+\.[0-9]+",
    "INT_LIT": r"[0-9]+",
    "CHAR_LIT": r"'([^'\\\n]|\\.)'",
    "STRING_LIT": r'"([^"\\\n]|\\.)*"',
    "ID_OR_KEYWORD": r"[a-zA-Z_][a-zA-Z0-9_]*",
    "REL_OP": r">=|<=|==|!=|>|<",
    "ASSIGN_OP": r"\+=|-=|\*=|/=|%=|=",
    "ARITH_OP": r"[+\-*/%]",
    "DELIMITER": r"[;,:\(\)\{\}\[\]]",
}

# Logical operator keywords and boolean literals from Phase 1.
LOGICAL_KEYWORDS = set(OPERATORS["logical"])
BOOL_KEYWORDS = {"TRUE", "FALSE"}
RESERVED_KEYWORDS = set(KEYWORDS.keys())
ALL_DELIMITERS = set(DELIMITERS.keys())


def compile_patterns():
    # Compile regex strings to verify they are valid Python regular expressions.
    return {name: re.compile(pattern) for name, pattern in TOKEN_REGEX.items()}
