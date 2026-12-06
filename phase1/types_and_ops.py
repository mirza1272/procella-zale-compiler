# This file defines Zale's data types, identifier rules,
# literal formats, and operators with precedence and associativity.

# Supported primitive data types in Zale.
DATA_TYPES = {
    "INT": "Whole numbers (e.g., 10, -5, 0)",
    "FLOAT": "Decimal numbers (e.g., 3.14, -0.5)",
    "CHAR": "Single character in single quotes (e.g., 'a', '9')",
    "STRING": "Sequence of characters in double quotes (e.g., \"Hello\")",
    "BOOL": "Truth value: TRUE or FALSE",
}

# Identifier and naming rules.
IDENTIFIER_RULES = {
    "pattern": "[a-zA-Z_][a-zA-Z0-9_]*",
    "case_sensitive": True,
    "cannot_be_keyword": True,
    "naming_convention": "snake_case or camelCase for variables and functions",
}

# Literal token descriptions.
LITERALS = {
    "INT_LIT": "One or more digits, e.g. 0, 42",
    "FLOAT_LIT": "Digits with a decimal point, e.g. 3.14, 0.25",
    "CHAR_LIT": "One character inside single quotes, e.g. 'A'",
    "STRING_LIT": "Zero or more characters inside double quotes, e.g. \"Zale\"",
    "BOOL_LIT": "TRUE or FALSE",
}

# Operators grouped by category.
OPERATORS = {
    "arithmetic": ["+", "-", "*", "/", "%"],
    "relational": [">", "<", ">=", "<=", "==", "!="],
    "logical": ["AND", "OR", "NOT"],
    "assignment": ["=", "+=", "-=", "*=", "/=", "%="],
}

# Operator precedence table ordered from highest (1) to lowest (9).
PRECEDENCE_TABLE = [
    {"level": 1, "operators": ["( )", "[ ]"], "category": "Grouping and Indexing", "associativity": "Left-to-right"},
    {"level": 2, "operators": ["- (unary)"], "category": "Unary Arithmetic", "associativity": "Right-to-left"},
    {"level": 3, "operators": ["*", "/", "%"], "category": "Multiplicative", "associativity": "Left-to-right"},
    {"level": 4, "operators": ["+", "-"], "category": "Additive", "associativity": "Left-to-right"},
    {"level": 5, "operators": [">", "<", ">=", "<=", "==", "!="], "category": "Relational", "associativity": "Non-associative"},
    {"level": 6, "operators": ["NOT"], "category": "Logical NOT", "associativity": "Right-to-left"},
    {"level": 7, "operators": ["AND"], "category": "Logical AND", "associativity": "Left-to-right"},
    {"level": 8, "operators": ["OR"], "category": "Logical OR", "associativity": "Left-to-right"},
    {"level": 9, "operators": ["=", "+=", "-=", "*=", "/=", "%="], "category": "Assignment", "associativity": "Right-to-left"},
]
