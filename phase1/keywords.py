# This file defines the keywords, delimiters, and comment syntax
# used in the Zale programming language.

# Reserved keywords grouped by purpose.
KEYWORDS = {
    "START": "Marks the main entry block of a Zale program",
    "FUNC": "Declares a user-defined function",
    "RETURN": "Returns from a function with an optional value",
    "VOID": "Indicates a function does not return a value",
    "INT": "Integer data type",
    "FLOAT": "Floating-point data type",
    "CHAR": "Single character data type",
    "STRING": "Text string data type",
    "BOOL": "Boolean data type",
    "TRUE": "Boolean true literal",
    "FALSE": "Boolean false literal",
    "IF": "Starts a conditional statement",
    "ELSE": "Alternative branch of an IF statement",
    "SWITCH": "Multi-way selection statement",
    "CASE": "Defines a branch inside a SWITCH statement",
    "DEFAULT": "Fallback branch inside a SWITCH statement",
    "BREAK": "Exits a SWITCH case or loop early",
    "FOR": "Counter-controlled loop",
    "WHILE": "Pre-test loop",
    "DO": "Post-test loop (paired with WHILE)",
    "AND": "Logical AND operator",
    "OR": "Logical OR operator",
    "NOT": "Logical NOT operator",
    "INPUT": "Reads input from the user",
    "PRINT": "Displays output to the user",
}

# Delimiter symbols and their roles in Zale.
DELIMITERS = {
    ";": "Statement terminator",
    ",": "Separates parameters, arguments, and array items",
    ":": "Follows CASE and DEFAULT labels in SWITCH",
    "(": "Opens grouping, conditions, and parameter/argument lists",
    ")": "Closes grouping, conditions, and parameter/argument lists",
    "{": "Opens blocks and array initializer lists",
    "}": "Closes blocks and array initializer lists",
    "[": "Opens array size or index",
    "]": "Closes array size or index",
}

# Comment formats ignored during compilation.
COMMENTS = {
    "single_line": "// comment text until end of line",
    "multi_line": "/* comment text across one or more lines */",
}
