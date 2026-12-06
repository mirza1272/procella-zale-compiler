# This file defines the seven phases of the Procella compiler
# and explains how data flows from one phase to the next.

COMPILER_NAME = "Procella"
SOURCE_LANGUAGE = "Zale"

# Ordered list of Procella compiler phases.
COMPILER_PHASES = [
    {
        "phase": 1,
        "name": "Lexical Analysis",
        "input": "Zale source code (character stream)",
        "output": "Stream of tokens (keywords, identifiers, literals, operators, delimiters)",
        "role": "Removes whitespace and comments, recognizes valid tokens, and reports lexical errors.",
    },
    {
        "phase": 2,
        "name": "Syntax Analysis",
        "input": "Token stream",
        "output": "Parse Tree / Abstract Syntax Tree (AST)",
        "role": "Checks token order against Zale's BNF grammar and reports syntax errors.",
    },
    {
        "phase": 3,
        "name": "Semantic Analysis",
        "input": "AST and Symbol Table",
        "output": "Annotated AST",
        "role": "Checks variable declarations, scopes, type compatibility, and function arguments/returns.",
    },
    {
        "phase": 4,
        "name": "Syntax-Directed Translation",
        "input": "Grammar productions and AST",
        "output": "Evaluated attributes, AST, and DAGs",
        "role": "Applies SDD/SDT rules to compute attributes and prepare intermediate representation.",
    },
    {
        "phase": 5,
        "name": "Intermediate Code Generation",
        "input": "Annotated AST / SDT output",
        "output": "Three-Address Code (TAC)",
        "role": "Translates expressions, branches, loops, arrays, and functions into linear TAC.",
    },
    {
        "phase": 6,
        "name": "Code Optimization",
        "input": "Original Three-Address Code (TAC)",
        "output": "Optimized Three-Address Code",
        "role": "Improves TAC via constant folding, copy propagation, dead-code elimination, and CFG/loop optimization.",
    },
    {
        "phase": 7,
        "name": "Target Code Generation",
        "input": "Optimized Three-Address Code",
        "output": "Target assembly / simulated machine instructions",
        "role": "Performs instruction selection, register allocation, and emits final target instructions.",
    },
]

# Shared supporting modules used across multiple phases.
SUPPORT_COMPONENTS = {
    "Symbol Table": "Stores identifiers, types, scopes, array sizes, and function signatures across phases.",
    "Error Handler": "Reports lexical, syntax, and semantic errors clearly with location details.",
}
