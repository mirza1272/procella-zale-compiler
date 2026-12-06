# Phase 1: Language Specification and Grammar Design

## 1. Language Overview
- **Language Name:** Zale
- **Compiler Name:** Procella
- **Purpose:** A simple, statically-typed imperative programming language using uppercase keywords and `{ ... }` code blocks.

## 2. Keywords (25 Reserved Words)
Keywords are written in **UPPERCASE** and cannot be used as identifiers.

| Keyword | Category | Purpose |
| :--- | :--- | :--- |
| `START` | Program Structure | Marks the main entry block of a Zale program |
| `FUNC` | Functions | Declares a user-defined function |
| `RETURN` | Functions | Returns from a function (with or without a value) |
| `VOID` | Functions | Return type for functions that return no value |
| `INT` | Data Type | Integer number type |
| `FLOAT` | Data Type | Floating-point number type |
| `CHAR` | Data Type | Single character type |
| `STRING` | Data Type | Text string type |
| `BOOL` | Data Type | Boolean truth-value type |
| `TRUE` | Literal | Boolean true value |
| `FALSE` | Literal | Boolean false value |
| `IF` | Conditional | Starts a conditional branch |
| `ELSE` | Conditional | Starts an alternative branch |
| `SWITCH` | Selection | Starts a multi-way selection statement |
| `CASE` | Selection | Defines a branch inside `SWITCH` |
| `DEFAULT` | Selection | Defines the fallback branch inside `SWITCH` |
| `BREAK` | Control Transfer | Exits a `SWITCH` case or loop early |
| `FOR` | Loop | Counter-controlled loop |
| `WHILE` | Loop | Pre-test loop |
| `DO` | Loop | Post-test loop (paired with `WHILE`) |
| `AND` | Logical Operator | Logical conjunction |
| `OR` | Logical Operator | Logical disjunction |
| `NOT` | Logical Operator | Logical negation |
| `INPUT` | I/O | Reads user input into a variable or array element |
| `PRINT` | I/O | Displays one or more expressions |

## 3. Identifiers, Data Types, and Operators

### Identifiers
- **Pattern:** `[a-zA-Z_][a-zA-Z0-9_]*` (starts with a letter or `_`, followed by letters, digits, or `_`).
- **Rules:** Case-sensitive; cannot match any keyword; `snake_case` or `camelCase` recommended (e.g., `age`, `total_sum`).

### Data Types and Literals

| Type | Meaning | Example Literals |
| :--- | :--- | :--- |
| `INT` | Whole numbers (negative values via unary `-`) | `0`, `42`, `-7` |
| `FLOAT` | Decimal numbers | `3.14`, `-0.5` |
| `CHAR` | Single character in single quotes | `'a'`, `'9'` |
| `STRING` | Sequence of characters in double quotes | `"Hello"`, `"Zale"` |
| `BOOL` | Truth value | `TRUE`, `FALSE` |

### Operators

| Category | Operators |
| :--- | :--- |
| Arithmetic | `+`, `-`, `*`, `/`, `%`, unary `-` |
| Relational | `>`, `<`, `>=`, `<=`, `==`, `!=` |
| Logical | `AND`, `OR`, `NOT` |
| Assignment | `=`, `+=`, `-=`, `*=`, `/=`, `%=` |

### Comments and Delimiters
- **Single-line comment:** `// text until end of line`
- **Multi-line comment:** `/* text across one or more lines */`
- **Delimiters:** `;` (statement end), `,` (list separator), `:` (`CASE`/`DEFAULT`), `( )` (grouping/headers), `{ }` (blocks/initializers), `[ ]` (arrays).

## 4. Syntax Examples for Mandatory Constructs

### Variables, Operators, and I/O
```zale
INT age;
INT score = 80;
FLOAT gpa = 3.5;
CHAR grade = 'A';
STRING name = "Ali";
BOOL ok = TRUE;

INPUT(age);
score += 5;
BOOL valid = (score >= 50) AND NOT (age < 18);
PRINT("Name: ", name, " Valid: ", valid);
```

### IF, IF-ELSE, Nested IF, and SWITCH-CASE-DEFAULT
```zale
IF (score >= 50) {
    IF (score >= 85) {
        PRINT("Grade A");
    } ELSE {
        PRINT("Passed");
    }
} ELSE {
    PRINT("Failed");
}

SWITCH (grade) {
    CASE 'A':
        PRINT("Excellent");
        BREAK;
    DEFAULT:
        PRINT("Pass");
}
```

### FOR, WHILE, and DO-WHILE Loops
```zale
FOR (INT i = 0; i < 3; i = i + 1) {
    PRINT(i);
}

INT count = 0;
WHILE (count < 2) {
    count += 1;
}

DO {
    count -= 1;
} WHILE (count > 0);
```

### Functions and Arrays
```zale
FUNC INT add(INT a, INT b) {
    RETURN a + b;
}

FUNC VOID greet(STRING user) {
    PRINT("Hi ", user);
    RETURN;
}

START {
    INT nums[3] = {10, 20, 30};
    INT empty_arr[2];
    empty_arr[0] = add(nums[0], nums[1]);
    greet("Sara");
    PRINT(empty_arr[0]);
}
```

## 5. Complete BNF Grammar
- **Terminals:** All 25 keywords, operators (`+`, `-`, `*`, `/`, `%`, `>`, `<`, `>=`, `<=`, `==`, `!=`, `=`, `+=`, `-=`, `*=`, `/=`, `%=`), delimiters (`(`, `)`, `{`, `}`, `[`, `]`, `;`, `,`, `:`), lexical tokens (`ID`, `INT_LIT`, `FLOAT_LIT`, `CHAR_LIT`, `STRING_LIT`), and empty string `ε`.
- **Non-Terminals:** Enclosed in `< >`; start symbol is `<program>`.

```bnf
<program>        ::= <func_list> START <block>

<func_list>      ::= <func_decl> <func_list> | ε
<func_decl>      ::= FUNC <return_type> ID ( <param_list_opt> ) <block>
<return_type>    ::= <type> | VOID
<type>           ::= INT | FLOAT | CHAR | STRING | BOOL

<param_list_opt> ::= <param_list> | ε
<param_list>     ::= <param> | <param> , <param_list>
<param>          ::= <type> ID | <type> ID [ ]

<block>          ::= { <stmt_list> }
<stmt_list>      ::= <stmt> <stmt_list> | ε

<stmt>           ::= <var_decl> | <array_decl> | <assign_stmt>
                   | <if_stmt> | <switch_stmt>
                   | <while_stmt> | <do_while_stmt> | <for_stmt>
                   | <func_call_stmt> | <return_stmt> | <break_stmt>
                   | <input_stmt> | <output_stmt> | <block>

<var_decl>       ::= <type> ID ; | <type> ID = <expr> ;
<array_decl>     ::= <type> ID [ INT_LIT ] ;
                   | <type> ID [ INT_LIT ] = { <expr_list> } ;
                   | <type> ID [ ] = { <expr_list> } ;

<assign_stmt>    ::= <assign_expr> ;
<assign_expr>    ::= <lvalue> <assign_op> <expr>
<lvalue>         ::= ID | ID [ <expr> ]
<assign_op>      ::= = | += | -= | *= | /= | %=

<if_stmt>        ::= IF ( <expr> ) <block>
                   | IF ( <expr> ) <block> ELSE <block>
                   | IF ( <expr> ) <block> ELSE <if_stmt>

<switch_stmt>    ::= SWITCH ( <expr> ) { <case_list> <default_opt> }
<case_list>      ::= <case_clause> <case_list> | <case_clause>
<case_clause>    ::= CASE <literal> : <stmt_list>
<default_opt>    ::= DEFAULT : <stmt_list> | ε

<while_stmt>     ::= WHILE ( <expr> ) <block>
<do_while_stmt>  ::= DO <block> WHILE ( <expr> ) ;
<for_stmt>       ::= FOR ( <for_init_opt> ; <expr_opt> ; <for_update_opt> ) <block>
<for_init_opt>   ::= <type> ID = <expr> | <assign_expr> | ε
<expr_opt>       ::= <expr> | ε
<for_update_opt> ::= <assign_expr> | ε

<func_call_stmt> ::= <func_call> ;
<func_call>      ::= ID ( <arg_list_opt> )
<arg_list_opt>   ::= <expr_list> | ε
<expr_list>      ::= <expr> | <expr> , <expr_list>

<return_stmt>    ::= RETURN ; | RETURN <expr> ;
<break_stmt>     ::= BREAK ;
<input_stmt>     ::= INPUT ( <lvalue> ) ;
<output_stmt>    ::= PRINT ( <expr_list> ) ;

<expr>           ::= <or_expr>
<or_expr>        ::= <or_expr> OR <and_expr> | <and_expr>
<and_expr>       ::= <and_expr> AND <not_expr> | <not_expr>
<not_expr>       ::= NOT <not_expr> | <rel_expr>
<rel_expr>       ::= <add_expr> <rel_op> <add_expr> | <add_expr>
<rel_op>         ::= > | < | >= | <= | == | !=
<add_expr>       ::= <add_expr> + <mul_expr> | <add_expr> - <mul_expr> | <mul_expr>
<mul_expr>       ::= <mul_expr> * <unary_expr> | <mul_expr> / <unary_expr> | <mul_expr> % <unary_expr> | <unary_expr>
<unary_expr>     ::= - <unary_expr> | <primary>
<primary>        ::= ( <expr> ) | <literal> | <func_call> | <array_access> | ID
<array_access>   ::= ID [ <expr> ]
<literal>        ::= INT_LIT | FLOAT_LIT | CHAR_LIT | STRING_LIT | TRUE | FALSE
```

## 6. Operator Precedence and Associativity
Ordered from **highest (1)** to **lowest (9)**:

| Level | Operators | Category | Associativity |
| :--- | :--- | :--- | :--- |
| 1 | `( )`, `[ ]` | Grouping and Indexing | Left-to-right |
| 2 | `-` (unary) | Unary Arithmetic | Right-to-left |
| 3 | `*`, `/`, `%` | Multiplicative | Left-to-right |
| 4 | `+`, `-` | Additive | Left-to-right |
| 5 | `>`, `<`, `>=`, `<=`, `==`, `!=` | Relational | Non-associative |
| 6 | `NOT` | Logical NOT | Right-to-left |
| 7 | `AND` | Logical AND | Left-to-right |
| 8 | `OR` | Logical OR | Left-to-right |
| 9 | `=`, `+=`, `-=`, `*=`, `/=`, `%=` | Assignment | Right-to-left |

## 7. Grammar Ambiguity Resolution

### Expression Precedence and Associativity
- **Problem:** A flat rule `<expr> ::= <expr> + <expr> | <expr> * <expr>` gives two parse trees for `a + b * c` and `a - b - c`.
- **Resolution:** Expressions are stratified into precedence levels (`<or_expr>` down to `<primary>`). Left recursion (`<add_expr> + <mul_expr>`) enforces left-to-right associativity; right recursion (`NOT <not_expr>`, `- <unary_expr>`) enforces right-to-left associativity; `<rel_expr>` disallows chained relational operators.

### Dangling-Else Problem
- **Problem:** Without explicit block delimiters, `IF (a) IF (b) s1 ELSE s2` leaves unclear which `IF` owns `ELSE`.
- **Resolution:** Zale requires `{ ... }` around every `IF` and `ELSE` body (`<block>`), so an inner `IF` always closes with `}` before any outer `ELSE`.

## 8. Chomsky Hierarchy Classification
- **Classification:** **Type-2 — Context-Free Grammar (CFG)**
- **Justification:**
  1. Every production has a single non-terminal on the left-hand side (`A -> α`, `|A| = 1`).
  2. It is not Type-3 (Regular) because Zale allows nested blocks `{ ... }`, parenthesized expressions `( ... )`, and nested control structures.
  3. Type-1 rules are unnecessary because context-sensitive checks (declarations, scope, types) belong in Semantic Analysis.

## 9. Procella Compiler Architecture

```text
Zale Source Code
  -> [1. Lexical Analysis]            (Token Stream)
  -> [2. Syntax Analysis]             (Parse Tree / AST)
  -> [3. Semantic Analysis]           (Annotated AST)          <--> Symbol Table
  -> [4. Syntax-Directed Translation] (Attributes / AST / DAG) <--> Error Handler
  -> [5. Intermediate Code Gen]       (Three-Address Code)
  -> [6. Code Optimization]           (Optimized TAC)
  -> [7. Target Code Generation]      (Target Instructions)
```

| Phase | Input | Output | Purpose |
| :--- | :--- | :--- | :--- |
| 1. Lexical Analysis | Source characters | Token stream | Skips whitespace/comments and turns lexemes into tokens. |
| 2. Syntax Analysis | Token stream | Parse Tree / AST | Verifies token order against Zale's BNF grammar. |
| 3. Semantic Analysis | AST + Symbol Table | Annotated AST | Checks declarations, scopes, types, and function signatures. |
| 4. Syntax-Directed Translation | Grammar + AST | Attributes / DAGs | Evaluates SDD/SDT rules and builds DAGs. |
| 5. Intermediate Code Generation | Annotated AST / DAG | Three-Address Code (TAC) | Translates constructs into linear TAC. |
| 6. Code Optimization | Original TAC | Optimized TAC | Builds CFG/basic blocks and removes redundant code. |
| 7. Target Code Generation | Optimized TAC | Target instructions | Selects instructions and allocates registers. |

- **Symbol Table:** Tracks variable names, types, scopes, array lengths, and function signatures across phases.
- **Error Handler:** Reports lexical, syntax, and semantic errors clearly with line locations.

*(Implemented in [phase1/](../phase1/) and verified via `python main.py`: `25` keywords, `5` types, `48` non-terminals, `9` precedence levels, `Consistency check PASSED`.)*
