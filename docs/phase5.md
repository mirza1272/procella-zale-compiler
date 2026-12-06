# Phase 5: Intermediate Code Generation (Three-Address Code)

## 1. Implementation Files
- [phase5/tac_utils.py](../phase5/tac_utils.py) — Generates sequential temporaries (`t1`, `t2`, ...), labels (`L1`, `L2`, ...), and formats TAC instructions.
- [phase5/tac_generator.py](../phase5/tac_generator.py) — Translates a Phase 4 annotated AST into Three-Address Code (TAC).

## 2. Supported Zale Constructs in TAC

| Construct | TAC Representation |
| :--- | :--- |
| Declarations & Assignments | `x = 4`, `t1 = x + 1`, `x = t1` |
| Arithmetic, Relational & Logical | `t1 = a * b`, `t2 = c + t1`, `t3 = a < b`, `t4 = UNARY NOT t3` |
| `IF-ELSE` & Nested Conditions | `IF_FALSE cond GOTO L1` ... `GOTO L2` ... `L1:` ... `L2:` |
| `SWITCH-CASE` & `DEFAULT` | Equality checks (`t1 = val == lit`) jumping to case labels; `BREAK` jumps to end label |
| `WHILE` / `DO-WHILE` / `FOR` | Loop start label, `IF_FALSE cond GOTO end_label`, body, update (for `FOR`), `GOTO start_label` |
| Functions & Calls | `FUNC_BEGIN name`, `PARAM p`, `ARG v`, `t = CALL name, n`, `RETURN v`, `FUNC_END name` |
| Array Operations | `ARRAY arr, INT, 3`, `arr[0] = 10`, `t1 = arr[i]` |
| Input / Output | `READ x`, `PRINT val` |

## 3. Sample Observed TAC Output
Generated from [examples/overloading_and_types.zale](../examples/overloading_and_types.zale):
```text
FUNC_BEGIN add_INT_INT
  PARAM a
  PARAM b
  t1 = a + b
  RETURN t1
FUNC_END add_INT_INT
FUNC_BEGIN add_FLOAT_FLOAT
  PARAM a
  PARAM b
  t2 = a + b
  RETURN t2
FUNC_END add_FLOAT_FLOAT
FUNC_BEGIN START
  x = 4
  t3 = x + 2.5
  y = t3
  ARG x
  ARG 6
  t4 = CALL add_INT_INT, 2
  s1 = t4
  ARG y
  ARG 1.5
  t5 = CALL add_FLOAT_FLOAT, 2
  s2 = t5
  t6 = x + 1
  t7 = x + 1
  t8 = t6 * t7
  dup = t8
  x = 99
  PRINT x
  PRINT s1
  PRINT s2
  PRINT dup
FUNC_END START
```

## 4. Test Results
All checks in [tests/test_phase5.py](../tests/test_phase5.py) pass across:
- [examples/basics_and_control.zale](../examples/basics_and_control.zale) (variables, expressions, `IF-ELSE`, nested `IF`, `SWITCH-CASE`, `READ`/`PRINT`).
- [examples/loops_arrays_functions.zale](../examples/loops_arrays_functions.zale) (`FUNC`, `PARAM`, `CALL`, `RETURN`, `ARRAY`, `ARRAY_LOAD`/`ARRAY_STORE`, `FOR`, `WHILE`, `DO-WHILE`).
- [examples/overloading_and_types.zale](../examples/overloading_and_types.zale) (overloaded `add_INT_INT` and `add_FLOAT_FLOAT` TAC calls).
