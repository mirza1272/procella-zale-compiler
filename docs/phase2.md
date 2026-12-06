# Phase 2: Lexical Analysis (Scanner)

## 1. Implementation Files
- [phase2/regex_patterns.py](../phase2/regex_patterns.py) — Regular expressions for all Zale token categories, reusing Phase 1 `KEYWORDS`, `DELIMITERS`, and `OPERATORS`.
- [phase2/input_buffer.py](../phase2/input_buffer.py) — Two-buffer chunked reader (`buffer_size=64` by default) with `peek_char`, `next_char`, and `retract_char`, tracking line numbers across chunks.
- [phase2/scanner.py](../phase2/scanner.py) — FSM-based lexical analyzer returning `(tokens, errors)` where each token is `{"type", "lexeme", "line"}`.

## 2. Token Categories and Regular Expressions

| Token Type | Regular Expression | Examples |
| :--- | :--- | :--- |
| `KEYWORD` | `[a-zA-Z_][a-zA-Z0-9_]*` matched in `KEYWORDS` | `START`, `INT`, `IF`, `WHILE`, `PRINT` |
| `BOOL_LIT` | `TRUE \| FALSE` | `TRUE`, `FALSE` |
| `LOGICAL_OP` | `AND \| OR \| NOT` | `AND`, `OR`, `NOT` |
| `ID` | `[a-zA-Z_][a-zA-Z0-9_]*` not in `KEYWORDS` | `age`, `total_sum` |
| `INT_LIT` | `[0-9]+` | `0`, `42` |
| `FLOAT_LIT` | `[0-9]+\.[0-9]+` | `3.14`, `0.25` |
| `CHAR_LIT` | `'([^'\\\n]\|\\.)'` | `'A'`, `'\n'` |
| `STRING_LIT` | `"([^"\\\n]\|\\.)*"` | `"Hello"`, `"Zale"` |
| `REL_OP` | `>=\|<=\|==\|!=\|>\|<` | `>=`, `==`, `<` |
| `ASSIGN_OP` | `\+=\|-=\|\*=\|/=\|%=\|=` | `=`, `+=`, `-=` |
| `ARITH_OP` | `[+\-*/%]` | `+`, `-`, `*`, `/`, `%` |
| `DELIMITER` | `[;,:\(\)\{\}\[\]]` | `;`, `(`, `)`, `{`, `}` |
| Comments (skipped) | `//[^\n]*` and `/\*[\s\S]*?\*/` | `// note`, `/* block */` |

## 3. Finite State Machines (FSM)

### Identifiers and Keywords
```text
(START) --[a-zA-Z_]--> (IN_ID) --[a-zA-Z0-9_]--> (IN_ID)
                          |
                   [other / delimit]
                          v
             Lookup in KEYWORDS -> KEYWORD / BOOL_LIT / LOGICAL_OP / ID
```

### Integer and Float Literals
```text
(START) --[0-9]--> (IN_INT) --[0-9]--> (IN_INT)
                      |                   |
                 [other]                ['.']
                      v                   v
                   INT_LIT            (IN_DOT) --[0-9]--> (IN_FLOAT) --[0-9]--> (IN_FLOAT)
                                          |                                         |
                                    [non-digit]                                [other]
                                          v                                         v
                                    ERROR (malformed)                           FLOAT_LIT
```
*(Digits followed immediately by letters/underscores like `12abc` enter an error branch and report `Malformed integer literal`.)*

### Strings, Characters, Operators, and Comments
```text
Strings:   (START) --["]--> (IN_STR) --[char or \x]--> (IN_STR) --["]--> STRING_LIT
                                |
                          [EOF or \n] --> ERROR (Unterminated string literal)

Chars:     (START) --[']--> (C1) --[char or \x]--> (C2) --[']--> CHAR_LIT
                              |                     |
                         [''] / [EOF]         [non-' / EOF]
                              v                     v
                       ERROR (empty/unterm.)  ERROR (malformed/unterm.)

Comments:  (START) --[/]--> (SLASH) --[/]--> (LINE_CMT) --[\n/EOF]--> skip
                              |--[=]--> ASSIGN_OP (/=)
                              |--[other]--> ARITH_OP (/)
                              |
                             [*] --> (BLK_CMT) --[*]--> (STAR) --[/]--> skip
                                         |
                                       [EOF] --> ERROR (Unterminated multi-line comment)

Operators: (START) --[> < = !]--> check next '=' -> REL_OP (>= <= == !=) or ASSIGN_OP (=) / REL_OP (> <)
           (START) --[+ - * %]--> check next '=' -> ASSIGN_OP (+= -= *= %=) or ARITH_OP (+ - * %)
```

## 4. Input Buffering and Scanner Working
- `create_buffer(source_text, buffer_size=64)` maintains two alternating buffer slots (`buffers[0]` and `buffers[1]`).
- When `forward` reaches the end of the active buffer, `_ensure_ready` loads the next fixed-size chunk into the alternate slot and resets `forward` to `0`.
- `next_char` saves a short position history so `retract_char` can step back safely, and increments `line` on every `\n`.
- `tokenize` skips whitespace and comments, dispatches to the matching FSM routine based on the peeked character, distinguishes reserved keywords (`KEYWORD`, `BOOL_LIT`, `LOGICAL_OP`) from identifiers (`ID`), and appends an `EOF` token (`$`) at the end.

## 5. Lexical Error Handling
Tested on [tests/invalid_lexical.zale](../tests/invalid_lexical.zale):

| Line | Lexeme | Reported Error |
| :--- | :--- | :--- |
| 2 | `12abc` | `Malformed integer literal` |
| 3 | `12.xyz` | `Malformed float literal` |
| 4 | `1.2.3` | `Malformed float literal` |
| 5 | `''` | `Empty character literal` |
| 6 | `'ab'` | `Malformed character literal` |
| 7 | `@` | `Invalid character '@'` |
| 8 | `"unterminated` | `Unterminated string literal` |
| 9 | `/*` | `Unterminated multi-line comment` |

## 6. Sample Scanner Output and Test Results
Scanning [examples/basics_and_control.zale](../examples/basics_and_control.zale) produces **151 tokens** and **0 lexical errors** (first 6 tokens):
```text
{'type': 'KEYWORD', 'lexeme': 'START', 'line': 8}
{'type': 'DELIMITER', 'lexeme': '{', 'line': 8}
{'type': 'KEYWORD', 'lexeme': 'INT', 'line': 9}
{'type': 'ID', 'lexeme': 'age', 'line': 9}
{'type': 'DELIMITER', 'lexeme': ';', 'line': 9}
{'type': 'KEYWORD', 'lexeme': 'INT', 'line': 10}
```
Scanning [examples/loops_arrays_functions.zale](../examples/loops_arrays_functions.zale) produces **164 tokens** and **0 lexical errors**. All assertions in [tests/test_phase2.py](../tests/test_phase2.py) (regex compilation, small `buffer_size=8` boundary scanning, all token types, and invalid lexical inputs) pass.
