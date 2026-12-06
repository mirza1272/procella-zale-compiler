# Phase 4: Syntax-Directed Translation and Semantic Analysis

## 1. Implementation Files
- [phase4/ast_builder.py](../phase4/ast_builder.py) — Builds dictionary-based Abstract Syntax Trees (AST) after verifying syntax with Phase 3's `parse_tokens`.
- [phase4/dag_builder.py](../phase4/dag_builder.py) — Builds expression Directed Acyclic Graphs (DAGs) by sharing identical subexpressions.
- [phase4/sdt.py](../phase4/sdt.py) — Demonstrates Syntax-Directed Definitions (SDD) and Translation Schemes (SDT) using S-attributed and L-attributed evaluation.
- [phase4/symbol_table.py](../phase4/symbol_table.py) — Stack-based scope manager (`global`, function, and block scopes) with function overload resolution.
- [phase4/semantic_analyzer.py](../phase4/semantic_analyzer.py) — Performs scope checks, type equivalence, implicit `INT -> FLOAT` conversion, and semantic error detection.

## 2. AST and DAG Construction
- **AST:** Represents programs (`Program`), functions (`FuncDecl`, `Param`), blocks (`Block`), statements (`VarDecl`, `ArrayDecl`, `Assign`, `If`, `Switch`, `While`, `DoWhile`, `For`, `Return`, `Break`, `Input`, `Print`), and expressions (`BinOp`, `UnaryOp`, `Literal`, `Var`, `ArrayAccess`, `FuncCall`).
- **DAG:** `build_expression_dag` deduplicates repeated operands and subexpressions.

Observed DAG for `(x + 1) * (x + 1)` in [examples/overloading_and_types.zale](../examples/overloading_and_types.zale):
```text
n0: x  [children: -]
n1: 1  [children: -]
n2: +  [children: n0, n1]
n3: *  [children: n2, n2]
```
*(4 DAG nodes instead of 7 tree nodes because `x + 1` is shared at `n2`.)*

## 3. SDD, SDT, S-Attributed, and L-Attributed Evaluation
- **S-Attributed SDD (`eval_s_attributed`):** Evaluates synthesized attributes (`syn.type`, `syn.val`) bottom-up on expression ASTs.

Observed S-attributed trace for `2 + 3 * 4`:
```text
Literal(2) -> syn.type=INT, syn.val=2
Literal(3) -> syn.type=INT, syn.val=3
Literal(4) -> syn.type=INT, syn.val=4
BinOp(*) -> syn.type=INT, syn.val=12
BinOp(+) -> syn.type=INT, syn.val=14
```

- **L-Attributed SDT (`eval_l_attributed`):** Propagates inherited attributes (`inh.type`, `inh.scope_depth`, `inh.ret_type`) top-down/left-to-right across declarations and nested blocks:
```text
SDT Action: enter FUNC add (inh.scope_depth=1, inh.ret_type=INT)
SDT Action: enter FUNC add (inh.scope_depth=1, inh.ret_type=FLOAT)
SDT Action: enter START (inh.scope_depth=1)
L-Attr VarDecl(x): inh.type=INT, inh.scope=1
L-Attr VarDecl(y): inh.type=FLOAT, inh.scope=1
```

## 4. Symbol Table, Type Checking, and Overloading
- **Scopes:** `enter_scope` pushes a new scope for each `FUNC`, `START`, `FOR`, `CASE`, `DEFAULT`, and `{ ... }` block; `lookup_variable` searches from innermost scope outward, allowing inner-block shadowing while rejecting same-scope redeclarations.
- **Type Equivalence and Conversion:**
  - `are_types_equivalent(t1, t2)` requires exact type equality (`INT == INT`).
  - `can_convert_implicitly(src, dst)` allows safe widening `INT -> FLOAT` (used in declarations, assignments, mixed arithmetic/relational ops, arguments, and return values). Narrowing `FLOAT -> INT` or incompatible assignments (`STRING` to `INT`) are rejected.
- **Operator & Function Overloading / Polymorphism:**
  - Arithmetic operators `+`, `-`, `*`, `/` are overloaded for `INT` and `FLOAT`; `==` and `!=` are polymorphic across compatible types; `<`, `>`, `<=`, `>=` work on numeric types and `CHAR`.
  - Functions support overloading by parameter signature (e.g., `add(INT, INT)` -> `add_INT_INT` and `add(FLOAT, FLOAT)` -> `add_FLOAT_FLOAT`), while duplicate signatures are rejected.

## 5. Semantic Error Handling and Test Results
Tested on [tests/invalid_semantic.zale](../tests/invalid_semantic.zale):
```text
Line 2: Return type mismatch: expected INT, got STRING
Line 7: Redeclared identifier 'x' (already declared at line 6)
Line 8: Undeclared variable 'y'
Line 9: Type mismatch: cannot initialize INT 'z' with STRING
Line 11: Array index must be INT, got STRING
Line 12: IF condition must be BOOL, got INT
Line 15: BREAK used outside a loop or SWITCH
Line 16: No matching overload for 'bad_ret' with argument types ['INT', 'INT']
```
All valid examples ([basics_and_control.zale](../examples/basics_and_control.zale), [loops_arrays_functions.zale](../examples/loops_arrays_functions.zale), [overloading_and_types.zale](../examples/overloading_and_types.zale)) pass with `0` semantic errors, and all checks in [tests/test_phase4.py](../tests/test_phase4.py) pass.
