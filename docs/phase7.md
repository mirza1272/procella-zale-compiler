# Phase 7: Target Code Generation

## 1. Implementation Files
- [phase7/target_isa.py](../phase7/target_isa.py) — Target instruction set (`R0..R3`), instruction cost table, and formatter.
- [phase7/register_allocator.py](../phase7/register_allocator.py) — Register descriptor/allocation, temporary register assignment, spilling, and dirty-register flushing.
- [phase7/dag_codegen.py](../phase7/dag_codegen.py) — Generates target instructions directly from Phase 4 expression DAGs.
- [phase7/codegen.py](../phase7/codegen.py) — Selects target instructions from optimized TAC.
- [phase7/simulator.py](../phase7/simulator.py) — Executes generated target instructions on a simulated register machine.

## 2. Target Instruction Set and Cost Model

| Instruction | Meaning | Cost |
| :--- | :--- | :--- |
| `LOAD_IMM Rd, val` | Load immediate literal into `Rd` | 1 |
| `LOAD_MEM Rd, var` | Load memory variable into `Rd` | 2 |
| `STORE var, Rs` | Store register `Rs` into memory `var` | 2 |
| `MOV Rd, Rs` | Copy register `Rs` to `Rd` | 1 |
| `ADD`, `SUB`, `CMP`, `NEG`, `NOT` | Arithmetic, relational/logical, unary ops | 1 |
| `MUL` | Multiply two registers | 3 |
| `DIV`, `MOD` | Integer/float divide or modulo | 4 |
| `ALLOC`, `ALOAD`, `ASTORE` | Array allocation, indexed load, indexed store | 1 / 2 / 2 |
| `JMP`, `JZ`, `PARAM`, `ARG`, `RET`, `IN`, `OUT` | Control flow, call setup, I/O | 1 |
| `CALL fn, n, [Rd]` | Invoke function and optionally store return value | 2 |
| `FUNC`, `ENDFUNC`, `LABEL` | Procedure and branch markers | 0 |

## 3. Register Allocation and DAG-Based Code Generation
- **Register Allocation:** `get_reg` assigns free registers (`R0`–`R3`) to variables and temporaries (`t1 -> R1`, `t5 -> R1`, `t7 -> R2`, `t10 -> R0`), spills the oldest register when all 4 are busy, and flushes dirty registers before branches and function calls.
- **DAG-Based Code Generation (`generate_from_dag`):** On `(y + 1) * (y + 1)`, the DAG shares `y + 1`, producing one `ADD` instead of two:
```text
  LOAD_MEM R0, y                   ; cost=2
  LOAD_IMM R1, 1                   ; cost=1
  ADD R2, R0, R1                   ; cost=1
  MUL R3, R2, R2                   ; cost=3
```
*(Total DAG expression cost = `7`.)*

## 4. Target Code Output and Cost Comparison
For [examples/optimization_demo.zale](../examples/optimization_demo.zale):
- **Unoptimized TAC target cost:** `136`
- **Optimized TAC target cost:** `90` (reduced by `46`)

Sample generated target instructions (first 26 lines):
```text
FUNC double_val_INT                ; cost=0
  PARAM n                          ; cost=1
  LOAD_MEM R0, n                   ; cost=2
  ADD R1, R0, R0                   ; cost=1
  STORE t1, R1                     ; cost=2
  RET R1                           ; cost=1
ENDFUNC double_val_INT             ; cost=0
FUNC START                         ; cost=0
  LOAD_IMM R0, 15                  ; cost=1
  MOV R1, R0                       ; cost=1
  STORE b, R1                      ; cost=2
  IN x                             ; cost=1
  LOAD_MEM R0, x                   ; cost=2
  LOAD_IMM R1, 1                   ; cost=1
  ADD R1, R0, R1                   ; cost=1
  MUL R2, R1, R1                   ; cost=3
  MOV R3, R2                       ; cost=1
  STORE t5, R1                     ; cost=2
  STORE t7, R2                     ; cost=2
  STORE cse_val, R3                ; cost=2
  ARG x                            ; cost=1
  CALL double_val_INT, 1, R0       ; cost=2
  MOV R1, R0                       ; cost=1
  LOAD_IMM R2, 0                   ; cost=1
  MOV R3, R2                       ; cost=1
  LOAD_IMM R2, 0                   ; cost=1
```

## 5. Simulated Execution Results
`simulate_target_code` executes both unoptimized and optimized target programs and verifies identical output in [tests/test_phase7.py](../tests/test_phase7.py):
- `basics_and_control.zale` (input `22`): `['Student: ', 'Sara', ' GPA: ', 3.75, ' Rem: ', 2, 'Eligible for Honors', 'Excellent']` (`cost 126 -> 94`)
- `loops_arrays_functions.zale`: `['Sum: ', 60, 3, 2, 1, 'Step: ', 1, 'Step: ', 2]` (`cost 122 -> 119`)
- `overloading_and_types.zale`: `[99, 10, 8.0, 25]` (`cost 79 -> 71`)
- `optimization_demo.zale` (input `4`): `[15, 25, 8, 30]` (`cost 136 -> 90`)
