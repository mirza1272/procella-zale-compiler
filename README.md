# Procella Compiler (Zale Programming Language)

**Procella** is a complete seven-phase compiler written in Python for **Zale**, a custom statically-typed imperative programming language created for the **CS 4031 Compiler Construction** semester project.

---

## Zale Language Overview
Zale uses readable **uppercase keywords** (`START`, `FUNC`, `INT`, `IF`, `WHILE`, `PRINT`, `INPUT`), curly-brace `{ ... }` code blocks, and semicolons `;` to terminate statements. It supports:
- **Data Types:** `INT`, `FLOAT`, `CHAR`, `STRING`, `BOOL` (plus `VOID` for functions)
- **Operators:** Arithmetic (`+`, `-`, `*`, `/`, `%`, unary `-`), Relational (`>`, `<`, `>=`, `<=`, `==`, `!=`), Logical (`AND`, `OR`, `NOT`), Assignment (`=`, `+=`, `-=`, `*=`, `/=`, `%=`)
- **Control Flow:** `IF`, `IF-ELSE`, nested `IF`, `SWITCH-CASE-DEFAULT`, `BREAK`
- **Loops:** `FOR`, `WHILE`, `DO-WHILE`
- **Functions & Arrays:** Function definitions, parameters, overloading, `RETURN`, array declarations, initialization, and indexing
- **I/O & Comments:** `INPUT(...)`, `PRINT(...)`, single-line (`//`) and multi-line (`/* ... */`) comments

---

## Technologies Used
- **Language:** Python 3 (tested on Python 3.13 and 3.14)
- **Dependencies:** Python standard library only (`re`) — no external libraries required

---

## Compiler Phases

| Phase | Folder | Responsibility | Documentation |
| :--- | :--- | :--- | :--- |
| 1. Language Specification & Grammar | `phase1/` | Keywords, data types, operators, BNF grammar, ambiguity resolution, Type-2 CFG classification | [docs/phase1.md](docs/phase1.md) |
| 2. Lexical Analysis | `phase2/` | Regex rules, two-buffer input reader, FSM scanner, lexical error detection | [docs/phase2.md](docs/phase2.md) |
| 3. Syntax Analysis | `phase3/` | Recursive Descent, LL(1) (`FIRST`/`FOLLOW`, 0-conflict table), Operator Precedence, Shift-Reduce, `LR(0)`/`SLR(1)`/`CLR(1)`/`LALR(1)` | [docs/phase3.md](docs/phase3.md) |
| 4. SDT & Semantic Analysis | `phase4/` | AST, DAG, S-/L-attributed SDT, symbol table & scopes, type checking, `INT -> FLOAT` widening, overloading | [docs/phase4.md](docs/phase4.md) |
| 5. Intermediate Code Generation | `phase5/` | Translates annotated AST into linear Three-Address Code (TAC) | [docs/phase5.md](docs/phase5.md) |
| 6. Code Optimization | `phase6/` | Basic blocks, CFG, constant folding/propagation, copy propagation, DAG CSE, loop hoisting, dead-code & unreachable removal, peepholes | [docs/phase6.md](docs/phase6.md) |
| 7. Target Code Generation | `phase7/` | Target ISA (`R0`–`R3`), cost calculation, register allocation, DAG codegen, and target simulator | [docs/phase7.md](docs/phase7.md) |

---

## Folder Structure

```text
procella-zale-compiler/
├── main.py                  # Entry point: runs all 7 compiler phases end-to-end
├── phase1/                  # Language spec: keywords, types/operators, BNF grammar, consistency check
├── phase2/                  # Lexer: regex patterns, two-buffer input, FSM scanner
├── phase3/                  # Parsers: recursive descent, LL(1), operator precedence, shift-reduce, LR family
├── phase4/                  # AST, DAG, SDT, symbol table, semantic analyzer
├── phase5/                  # Three-Address Code (TAC) generator
├── phase6/                  # Basic blocks, CFG, local & global optimizations
├── phase7/                  # Target ISA, register allocator, code generator, simulator
├── examples/                # Valid Zale sample programs (.zale)
├── tests/                   # Automated phase tests + invalid lexical/syntax/semantic inputs
├── docs/
│   ├── phase1.md … phase7.md  # Detailed documentation of each phase
│   └── viva_guide.html        # Interactive 30-minute study guide (open in a browser)
└── Semester Project.pdf     # Course project guidelines
```

---

## Installation and Setup
1. Ensure **Python 3.10+** is installed:
   ```bash
   python --version
   ```
2. Clone the repository and enter it. No `pip install` or virtual environment is required:
   ```bash
   git clone https://github.com/mirza1272/procella-zale-compiler.git
   cd procella-zale-compiler
   ```

---

## How to Run the Compiler

### 1. Run All Predefined Examples
```bash
python main.py
```
This runs the Phase 1 specification check and processes the four predefined example programs (`basics_and_control.zale`, `loops_arrays_functions.zale`, `overloading_and_types.zale`, and `optimization_demo.zale`) through Phases 2–7, displaying optimization metrics and simulated outputs.

### 2. Compile and Simulate a Custom `.zale` Program
```bash
python main.py examples/my_program.zale
```
When a `.zale` file path is passed, Procella validates the file and processes it through **Phases 2–7** (Lexical Analysis, Syntax Analysis, Semantic Analysis, TAC Generation, Code Optimization, and Target Code Generation & Simulation), then displays the generated TAC, optimized TAC, target instructions, and simulated program output. If any phase fails, compilation stops and displays the error.

---

## How to Create a New `.zale` File
1. Create a new file inside the `examples/` folder (for example, `examples/my_program.zale`).
2. Write valid Zale code in it.
3. Save the file.
4. Run it using the command-line argument:
   ```bash
   python main.py examples/my_program.zale
   ```

---

## How to Run Tests
Run each phase's test suite from the project root using Python module execution:
```bash
python -m tests.test_phase2
python -m tests.test_phase3
python -m tests.test_phase4
python -m tests.test_phase5
python -m tests.test_phase6
python -m tests.test_phase7
```

---

## Example Custom `.zale` Program and Output
From [examples/my_program.zale](examples/my_program.zale):
```zale
FUNC INT square(INT n) {
    RETURN n * n;
}

START {
    INT base = 3 + 2;
    INT total = 0;

    FOR (INT i = 1; i <= 3; i = i + 1) {
        total += square(i);
    }

    IF (total > 10) {
        PRINT("Square of base:", square(base));
        PRINT("Total:", total);
    } ELSE {
        PRINT("Small total:", total);
    }
}
```
Running `python main.py examples/my_program.zale` compiles through Phases 2–7 (`35 -> 34` TAC instructions, target cost `81 -> 77`) and prints:
```text
=== PROGRAM OUTPUT ===
Square of base:
25
Total:
14
```

---

## Study Guide
Open [docs/viva_guide.html](docs/viva_guide.html) in any browser for a step-by-step, 30-minute walkthrough of all seven phases with examples from this project.
