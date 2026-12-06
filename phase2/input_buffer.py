# This file implements a simple two-buffer input reader
# to read Zale source code in fixed-size chunks.

EOF_CHAR = ""


def create_buffer(source_text, buffer_size=64):
    # Initialize two alternating buffers and tracking indices.
    buf = {
        "source": source_text,
        "size": buffer_size,
        "source_pos": 0,
        "buffers": ["", ""],
        "active": 0,
        "forward": 0,
        "line": 1,
        "history": [],
    }
    _load_chunk(buf, 0)
    return buf


def _load_chunk(buf, slot):
    # Fill the given buffer slot with the next chunk from source text.
    start = buf["source_pos"]
    end = start + buf["size"]
    buf["buffers"][slot] = buf["source"][start:end]
    buf["source_pos"] = end


def _ensure_ready(buf):
    # Switch to the second buffer when forward reaches the end of the active buffer.
    active = buf["active"]
    if buf["forward"] >= len(buf["buffers"][active]):
        next_slot = 1 - active
        _load_chunk(buf, next_slot)
        buf["active"] = next_slot
        buf["forward"] = 0


def peek_char(buf):
    # Return the current character without moving forward.
    _ensure_ready(buf)
    chunk = buf["buffers"][buf["active"]]
    if not chunk:
        return EOF_CHAR
    return chunk[buf["forward"]]


def next_char(buf):
    # Consume and return the current character, updating line count.
    ch = peek_char(buf)
    if ch == EOF_CHAR:
        return EOF_CHAR
    buf["history"].append((buf["active"], buf["forward"], buf["line"]))
    # Keep history bounded so memory stays small.
    if len(buf["history"]) > 8:
        buf["history"].pop(0)
    buf["forward"] += 1
    if ch == "\n":
        buf["line"] += 1
    return ch


def retract_char(buf):
    # Step back one character using saved buffer position.
    if not buf["history"]:
        return
    prev_active, prev_forward, prev_line = buf["history"].pop()
    buf["active"] = prev_active
    buf["forward"] = prev_forward
    buf["line"] = prev_line
