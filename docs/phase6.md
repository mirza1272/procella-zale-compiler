# Phase 6: Code Optimization

## 1. Implementation Files
- [phase6/cfg.py](../phase6/cfg.py) — Splits TAC per function, identifies basic blocks using leaders, and builds Control-Flow Graphs (CFG).
- [phase6/local_opts.py](../phase6/local_opts.py) — Implements constant folding, constant propagation, copy propagation, and DAG-based Common Subexpression Elimination (CSE) per block.
- [phase6/global_opts.py](../phase6/global_opts.py) — Implements loop-invariant code motion, global unreachable-block removal, global dead-code elimination, and machine-dependent peepholes/strength reduction.
- [phase6/optimizer.py](../phase6/optimizer.py) — Iteratively runs all passes and provides `compare_tac`.

## 2. Optimization Techniques Applied

| Technique | What It Changes | Improvement |
| :--- | :--- | :--- |
| Basic Blocks & CFG | Splits TAC at leaders/jumps and links predecessor/successor blocks | Enables local and global CFG analysis |
| Constant Folding | Evaluates constant expressions at compile time (`2 + 3 * 4` -> `14`) | Removes runtime arithmetic |
| Constant Propagation | Replaces variables holding constants with literal values (`a + 1` -> `14 + 1`) | Unlocks further folding and dead-code removal |
| Copy Propagation | Replaces copied variables with original source (`y = x; y + 1` -> `x + 1`) | Removes redundant copy instructions |
| DAG-Based CSE | Shares identical block expressions (`t6 = x + 1` reuses `t5`) | Computes shared subexpressions only once |
| Loop Optimization | Hoists loop-invariant `t12 = x + 5` out before loop label `L1:` | Avoids recomputing invariant values every iteration |
| Global Unreachable Code | Uses CFG BFS from `B0` to drop unreachable blocks (`PRINT 999` after `RETURN`) | Shrinks code size |
| Dead-Code Elimination | Removes assignments whose results are never read (`unused = 100`) | Eliminates wasted work and temporaries |
| Machine-Dependent Opts | Algebraic identities (`x + 0`, `x * 1`) and strength reduction (`n * 2` -> `n + n`) | Replaces slow `MUL` with faster `ADD` |

## 3. Original vs Optimized TAC Comparison
Tested on [examples/optimization_demo.zale](../examples/optimization_demo.zale):

### Original TAC (43 instructions)
```text
FUNC_BEGIN double_val_INT
  PARAM n
  t1 = n * 2
  RETURN t1
  PRINT 999
FUNC_END double_val_INT
FUNC_BEGIN START
  t2 = 3 * 4
  t3 = 2 + t2
  a = t3
  t4 = a + 1
  b = t4
  unused = 100
  READ x
  y = x
  t5 = y + 1
  t6 = y + 1
  t7 = t5 * t6
  cse_val = t7
  t8 = x + 0
  t9 = t8 * 1
  alg_val = t9
  ARG alg_val
  t10 = CALL double_val_INT, 1
  dbl = t10
  i = 0
  sum = 0
L1:
  t11 = i < 3
  IF_FALSE t11 GOTO L2
  t12 = x + 5
  t13 = t12 + i
  t14 = sum + t13
  sum = t14
  t15 = i + 1
  i = t15
  GOTO L1
L2:
  PRINT b
  PRINT cse_val
  PRINT dbl
  PRINT sum
FUNC_END START
```

### Optimized TAC (32 instructions)
```text
FUNC_BEGIN double_val_INT
  PARAM n
  t1 = n + n
  RETURN t1
FUNC_END double_val_INT
FUNC_BEGIN START
  b = 15
  READ x
  t5 = x + 1
  t7 = t5 * t5
  cse_val = t7
  ARG x
  t10 = CALL double_val_INT, 1
  dbl = t10
  i = 0
  sum = 0
  t12 = x + 5
L1:
  t11 = i < 3
  IF_FALSE t11 GOTO L2
  t13 = t12 + i
  t14 = sum + t13
  sum = t14
  t15 = i + 1
  i = t15
  GOTO L1
L2:
  PRINT b
  PRINT cse_val
  PRINT dbl
  PRINT sum
FUNC_END START
```

### Observed CFG (`START` after optimization)
```text
B0 -> [B1] (12 insts)
B1 -> [B2, B3] (3 insts)
B2 -> [B1] (6 insts)
B3 -> [B4] (5 insts)
B4 -> [END] (1 insts)
```

## 4. Test Results
All checks in [tests/test_phase6.py](../tests/test_phase6.py) pass (`const_fold=3`, `const_prop=4`, `copy_prop=6`, `cse=1`, `loop_hoisted=1`, `unreachable_removed=1`, `dead_code=10`, `machine_peephole=3` on `optimization_demo.zale`).
