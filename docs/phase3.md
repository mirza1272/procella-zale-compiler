# Phase 3: Syntax Analysis (Parser)

## 1. Implementation Files
- [phase3/token_utils.py](../phase3/token_utils.py) — Maps Phase 2 tokens to Zale grammar terminals.
- [phase3/recursive_descent.py](../phase3/recursive_descent.py) — Top-down recursive descent parser covering all mandatory Zale constructs and syntax error recovery.
- [phase3/ll1_parser.py](../phase3/ll1_parser.py) — LL(1) grammar, automatic `FIRST`/`FOLLOW` computation, LL(1) table builder, and table-driven parser.
- [phase3/operator_precedence.py](../phase3/operator_precedence.py) — Operator precedence relation parser for Zale expressions.
- [phase3/shift_reduce.py](../phase3/shift_reduce.py) — Bottom-up shift-reduce driver (`SHIFT`, `REDUCE`, `ACCEPT`, `ERROR`).
- [phase3/lr_parser.py](../phase3/lr_parser.py) — `LR(0)`, `SLR(1)`, `CLR(1)`, and `LALR(1)` item-set and `ACTION`/`GOTO` table builders.

## 2. Recursive Descent Parsing
- Parses functions (`FUNC`, parameters, array parameters, `RETURN`), `START` block, variable/array declarations and initializations, assignments, arithmetic/relational/logical expressions, `IF`/`IF-ELSE`/nested `IF`, `SWITCH-CASE-DEFAULT`, `FOR`/`WHILE`/`DO-WHILE`, `BREAK`, `INPUT`, and `PRINT`.
- **Syntax Error Handling:** `_expect` and `_report_error` report missing delimiters, missing brackets, and unexpected tokens with line numbers. `_synchronize` advances to `;` or `}` so multiple syntax errors can be reported in one pass.

## 3. Grammar Transformations and LL(1) Parsing
- **Ambiguity & Dangling-Else:** Resolved by requiring `{ ... }` blocks on every `IF`/`ELSE` branch and stratifying expression precedence levels.
- **Left Recursion Eliminated:** `<or_expr>`, `<and_expr>`, `<add_expr>`, and `<mul_expr>` are rewritten using right-recursive primed rules (`<or_expr_p>`, `<and_expr_p>`, `<add_expr_p>`, `<mul_expr_p>`).
- **Left Factoring Applied:**
  - `<decl_stmt> -> <type> ID <decl_tail>` (`;`, `=`, or `[`).
  - `<id_stmt> -> ID <id_stmt_tail> ;` and `<primary> -> ID <primary_tail>` (distinguishing `(`, `[`, and assignment/variable).
  - `<if_stmt>` factors `<else_part> -> ELSE <else_target> | ε`; `<return_stmt>` factors `<return_tail> -> ; | <expr> ;`.

### Sample FIRST and FOLLOW Sets
| Non-Terminal | FIRST Set | FOLLOW Set |
| :--- | :--- | :--- |
| `<program>` | `FUNC`, `START` | `$` |
| `<func_list>` | `FUNC`, `EPSILON` | `START` |
| `<decl_tail>` | `;`, `=`, `[` | Statement starters, `}`, `CASE`, `DEFAULT` |
| `<if_stmt>` | `IF` | Statement starters, `}`, `CASE`, `DEFAULT` |
| `<else_part>` | `ELSE`, `EPSILON` | Statement starters, `}`, `CASE`, `DEFAULT` |
| `<expr>` | `(`, `-`, `NOT`, `ID`, literals | `)`, `,`, `;`, `]`, `}` |
| `<add_expr_p>` | `+`, `-`, `EPSILON` | Relational ops, `AND`, `OR`, `)`, `,`, `;`, `]`, `}` |

### LL(1) Table and Trace
`build_ll1_table()` generates the complete LL(1) table with **0 conflicts**.

Observed trace on `START { INT x = 2 + 3; }` (initial steps):
```text
Stack                                | Input                              | Action
$ <program>                          | START { INT ID = INT_LIT + ... $   | <program> -> <func_list> START <block>
$ <block> START <func_list>          | START { INT ID = INT_LIT + ... $   | <func_list> -> EPSILON
$ <block> START                      | START { INT ID = INT_LIT + ... $   | MATCH START
$ <block>                            | { INT ID = INT_LIT + INT_LIT ; } $ | <block> -> { <stmt_list> }
$ } <stmt_list> {                    | { INT ID = INT_LIT + INT_LIT ; } $ | MATCH {
$ } <stmt_list>                      | INT ID = INT_LIT + INT_LIT ; } $   | <stmt_list> -> <stmt> <stmt_list>
$ } <stmt_list> <stmt>               | INT ID = INT_LIT + INT_LIT ; } $   | <stmt> -> <decl_stmt>
```

## 4. Operator Precedence Parsing
Uses Zale's Phase 1 levels: `OR` (2) < `AND` (3) < `NOT` (4, right) < relational `> < >= <= == !=` (5, non-assoc) < `+ -` (6, left) < `* / %` (7, left) < unary `-` (8, right).
- Lower-precedence top `<.` higher-precedence lookahead shifts; higher-precedence top `.>` lower-precedence lookahead reduces.
- Left-associative operators reduce on equal precedence (`.>`); right-associative (`NOT`, `UMINUS`) shift (`<.`); chained relational operators (`a < b < c`) raise an error.

Observed trace on `a + 2 * b >= 10`:
```text
Op Stack | Lookahead | Action
$        | a         | SHIFT operand
$ +      | +         | SHIFT ($ <. +)
$ +      | 2         | SHIFT operand
$ + *    | *         | SHIFT (+ <. *)
$ + *    | b         | SHIFT operand
$ +      | >=        | REDUCE * -> (2 * b)
$        | >=        | REDUCE + -> (a + (2 * b))
$ >=     | >=        | SHIFT ($ <. >=)
$ >=     | 10        | SHIFT operand
$        | $         | REDUCE >= -> ((a + (2 * b)) >= 10)
$        | $         | ACCEPT
```

## 5. Bottom-Up Shift-Reduce Parsing
`run_shift_reduce` drives `SHIFT`, `REDUCE`, `ACCEPT`, and `ERROR` actions from LR `ACTION`/`GOTO` tables.

Observed trace on `INT x = 2 + 3 * 4;` (`SLR(1)` on `ZALE_LR_GRAMMAR`):
```text
Stack                   | Input                                  | Action
0                       | INT ID = INT_LIT + INT_LIT * INT_LIT ; $ | SHIFT 4
0 4 8 17 15             | + INT_LIT * INT_LIT ; $                | REDUCE <factor> -> INT_LIT
0 4 8 17 12             | + INT_LIT * INT_LIT ; $                | REDUCE <term> -> <factor>
0 4 8 17 13             | + INT_LIT * INT_LIT ; $                | REDUCE <expr> -> <term>
0 4 8 17 24 20 27       | * INT_LIT ; $                          | SHIFT 22
0 4 8 17 24 20 27 22 28 | ; $                                    | REDUCE <term> -> <term> * <factor>
0 4 8 17 24 20 27       | ; $                                    | REDUCE <expr> -> <expr> + <term>
0 4 8 17 24 31          | $                                      | REDUCE <stmt> -> INT ID = <expr> ;
0 1                     | $                                      | ACCEPT
```
Invalid statement `INT x = ;` produces `ERROR: Line 1: Unexpected ';'`.

## 6. LR(0), SLR(1), CLR(1), and LALR(1) Techniques

### Grammar 1: Core Zale Statements & Expressions (`ZALE_LR_GRAMMAR`)
| Technique | Item Sets | Conflicts | Explanation |
| :--- | :--- | :--- | :--- |
| `LR(0)` | 37 | 3 | Shift-reduce in state 13 (`*`), state 27 (`*`), and state 29 (`ELSE`) because LR(0) reduces on all terminals |
| `SLR(1)` | 37 | 0 | `FOLLOW` sets resolve conflicts (`*` not in `FOLLOW(<expr>)`, `ELSE` not in `FOLLOW(<stmt>)`) |
| `CLR(1)` | 78 | 0 | Tracks exact 1-symbol lookahead per LR(1) item |
| `LALR(1)` | 37 | 0 | Merges CLR(1) states sharing the same LR(0) core with 0 conflicts |

### Grammar 2: Zale L-Value Assignment (`SLR_CONFLICT_GRAMMAR`)
Rules: `(0) <S'> -> <assign>`, `(1) <assign> -> <lval> = <rval>`, `(2) <assign> -> <rval>`, `(3) <lval> -> - <rval>`, `(4) <lval> -> ID`, `(5) <rval> -> <lval>`.

| Technique | Item Sets | Conflicts | Explanation |
| :--- | :--- | :--- | :--- |
| `LR(0)` | 10 | 1 | State 3 on `=`: `SHIFT 8` vs `REDUCE 5` (`<rval> -> <lval>`) |
| `SLR(1)` | 10 | 1 | Still conflicts in state 3 on `=` because `=` is in `FOLLOW(<rval>)` via `<lval> -> - <rval>` |
| `CLR(1)` | 14 | 0 | Lookahead restricts reduction `<rval> -> <lval>` in state 3 to `$`, eliminating the conflict |
| `LALR(1)` | 10 | 0 | Merges CLR(1) cores cleanly with 0 conflicts |

#### `SLR(1)` Item Sets and `ACTION` / `GOTO` Table (`SLR_CONFLICT_GRAMMAR`)
- `I0`: `[(0,0), (1,0), (2,0), (3,0), (4,0), (5,0)]`
- `I1`: `[(3,0), (3,1), (4,0), (5,0)]`
- `I2`: `[(0,1)]`, `I3`: `[(1,1), (5,1)]`, `I4`: `[(2,1)]`, `I5`: `[(4,1)]`
- `I6`: `[(5,1)]`, `I7`: `[(3,2)]`, `I8`: `[(1,2), (3,0), (4,0), (5,0)]`, `I9`: `[(1,3)]`

| State | `-` | `ID` | `=` | `$` | `<assign>` | `<lval>` | `<rval>` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 0 | S1 | S5 | | | 2 | 3 | 4 |
| 1 | S1 | S5 | | | | 6 | 7 |
| 2 | | | | ACCEPT | | | |
| 3 | | | S8 / R5 (conflict) | R5 | | | |
| 4 | | | | R2 | | | |
| 5 | | | R4 | R4 | | | |
| 6 | | | R5 | R5 | | | |
| 7 | | | R3 | R3 | | | |
| 8 | S1 | S5 | | | | 6 | 9 |
| 9 | | | | R1 | | | |

## 7. Test Results
- Recursive Descent & LL(1) both pass on [examples/basics_and_control.zale](../examples/basics_and_control.zale) and [examples/loops_arrays_functions.zale](../examples/loops_arrays_functions.zale) (`0` LL(1) conflicts; `704` and `767` LL(1) steps).
- Both Recursive Descent and LL(1) detect syntax errors with line numbers in [tests/invalid_syntax.zale](../tests/invalid_syntax.zale).
- Operator Precedence passes on `NOT (a + 2 * b >= 10) AND flag` (`18` steps) and rejects chained relational expressions (`a < b < c`).
- `SLR(1)`, `CLR(1)`, and `LALR(1)` accept `IF (a + 2 * b) { x = 1 + 2 * 3; } ELSE { PRINT(x); }` (`51` steps) and report `ERROR` on `INT x = ;`.
- All assertions in [tests/test_phase3.py](../tests/test_phase3.py) pass.
