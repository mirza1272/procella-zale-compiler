# This file implements simple register allocation and spilling over R0..R3,
# tracking register contents and assigning registers to temporary variables.

from phase6.local_opts import parse_const
from phase7.target_isa import REGISTERS, make_target


def create_reg_state():
    return {
        "regs": {r: None for r in REGISTERS},   # reg -> variable/temp name
        "dirty": set(),                         # variables whose latest value is only in a reg
        "order": [],                            # FIFO order for simple spilling
        "temp_map": {},                         # temp/var -> assigned register history
    }


def _touch(state, reg):
    if reg in state["order"]:
        state["order"].remove(reg)
    state["order"].append(reg)


def find_reg(state, var_name):
    for r, holder in state["regs"].items():
        if holder == var_name:
            return r
    return None


def _spill_reg(state, reg, out):
    holder = state["regs"][reg]
    if holder is not None and holder in state["dirty"]:
        out.append(make_target("STORE", holder, reg))
        state["dirty"].discard(holder)
    state["regs"][reg] = None


def get_reg(state, var_name, out, avoid=()):
    # Return a register holding or allocated for var_name, spilling if full.
    existing = find_reg(state, var_name)
    if existing and existing not in avoid:
        _touch(state, existing)
        return existing

    for r in REGISTERS:
        if state["regs"][r] is None and r not in avoid:
            state["regs"][r] = var_name
            state["temp_map"].setdefault(var_name, r)
            _touch(state, r)
            return r

    # Pick oldest register not in avoid list to spill.
    for victim in state["order"]:
        if victim not in avoid:
            _spill_reg(state, victim, out)
            state["regs"][victim] = var_name
            state["temp_map"].setdefault(var_name, victim)
            _touch(state, victim)
            return victim

    victim = REGISTERS[0]
    _spill_reg(state, victim, out)
    state["regs"][victim] = var_name
    _touch(state, victim)
    return victim


def load_operand(state, operand, out, avoid=()):
    # Load an immediate constant or memory variable into a register.
    is_c, _ = parse_const(operand)
    if is_c:
        temp_key = f"#lit:{operand}"
        reg = get_reg(state, temp_key, out, avoid=avoid)
        # Always reload literal slot safely if reassigned.
        out.append(make_target("LOAD_IMM", reg, operand))
        state["regs"][reg] = None  # literal doesn't stay bound as a variable
        return reg

    existing = find_reg(state, operand)
    if existing:
        _touch(state, existing)
        return existing

    reg = get_reg(state, operand, out, avoid=avoid)
    out.append(make_target("LOAD_MEM", reg, operand))
    return reg


def assign_reg(state, var_name, reg):
    # Record that var_name now holds its latest value in reg (dirty).
    old = find_reg(state, var_name)
    if old and old != reg:
        state["regs"][old] = None
    state["regs"][reg] = var_name
    state["dirty"].add(var_name)
    state["temp_map"].setdefault(var_name, reg)
    _touch(state, reg)


def flush_dirty(state, out, clear=True):
    # Write dirty register variables back to memory before branches or calls.
    for r in REGISTERS:
        holder = state["regs"][r]
        if holder is not None and holder in state["dirty"]:
            out.append(make_target("STORE", holder, r))
            state["dirty"].discard(holder)
        if clear:
            state["regs"][r] = None
    if clear:
        state["order"].clear()
