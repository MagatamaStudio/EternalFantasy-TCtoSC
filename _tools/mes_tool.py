#!/usr/bin/env python3
"""
Eternal Fantasy (CIRCUS ef / 0x466A) .mes script export/import tool.

Format:
  - u32 jump_count
  - u32 jumps[jump_count]  (offsets relative to code_start = 4 + jump_count * 4)
  - code bytes:
      * 0x00..0x28: [op][u8][u8]              (uint8x2)
      * 0x29      : [op]                      (0 args; not in uint8x2 or uint8str in ef info)
      * 0x2A..0x2F: [op][u8][cstr]            (uint8str)
      * 0x30..0x4A: [op][cstr]                (string; 0x46 is optunenc)
      * 0x4B..0x4E: [op][enc_cstr]            (encstr; byte = (plain - 0x20) & 0xFF; 0x4C is name)
      * 0x4F..0xFF: [op][u16][u16][u16][u16]  (uint16x4)

Usage:
  python mes_tool.py export <input.mes> <output.json> [--encoding gbk|cp932]
  python mes_tool.py import <input.mes> <input.json> <output.mes> [--encoding gbk|cp932] [--out-encoding gbk|cp932]
"""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

DEC_KEY = 0x20
NAME_OPCODE = 0x4C
OPT_UNENC_OPCODE = 0x46


def parse_mes(data: bytes) -> tuple[list[int], int, list[tuple[int, int, bytes]]]:
    """Return (jumps, code_start, tokens) where each token is (offset_from_code_start, opcode, payload_bytes)."""
    (jump_count,) = struct.unpack_from("<I", data, 0)
    code_start = 4 + jump_count * 4
    jumps = list(struct.unpack_from(f"<{jump_count}I", data, 4)) if jump_count else []
    code = data[code_start:]

    tokens: list[tuple[int, int, bytes]] = []
    pos = 0
    n = len(code)

    # First 3 bytes are version u16 (0x466A) + 1 byte header flag
    if n >= 3:
        tokens.append((0, -1, code[0:3]))
        pos = 3

    while pos < n:
        op = code[pos]
        start = pos
        if 0x00 <= op <= 0x28:
            end = min(pos + 3, n)
        elif op == 0x29:
            end = pos + 1
        elif 0x2A <= op <= 0x2F:
            # [op][u8][cstr\0]
            nul = code.find(b"\x00", pos + 2)
            end = (nul + 1) if nul != -1 else n
        elif 0x30 <= op <= 0x4A:
            # [op][cstr\0]
            nul = code.find(b"\x00", pos + 1)
            end = (nul + 1) if nul != -1 else n
        elif 0x4B <= op <= 0x4E:
            # [op][enc_cstr\0]
            nul = code.find(b"\x00", pos + 1)
            end = (nul + 1) if nul != -1 else n
        else:
            # 0x4F..0xFF: [op][u16 x 4]
            end = min(pos + 9, n)
        tokens.append((start, op, code[start:end]))
        pos = end

    return jumps, code_start, tokens


def _dec_str(raw: bytes, encoding: str) -> str:
    body = raw.rstrip(b"\x00")
    dec = bytes((b + DEC_KEY) & 0xFF for b in body)
    return dec.decode(encoding, errors="surrogateescape")


def _enc_str(text: str, encoding: str) -> bytes:
    plain = text.encode(encoding, errors="surrogateescape")
    return bytes((b - DEC_KEY) & 0xFF for b in plain) + b"\x00"


def _detect_encoding(chunks: list[bytes]) -> str:
    """Auto-detect whether plaintext chunks are CP932 (Japanese) or GBK (Chinese)."""
    blob = b"".join(chunks)
    if not blob:
        return "gbk"

    scores: dict[str, float] = {}
    for enc in ("cp932", "gbk"):
        try:
            text = blob.decode(enc, errors="strict")
            strict_bonus = 100.0
        except UnicodeDecodeError:
            text = blob.decode(enc, errors="ignore")
            strict_bonus = -50.0
        if not text:
            scores[enc] = -1000.0
            continue
        kana = sum(1 for ch in text if "\u3040" <= ch <= "\u30FF")
        cjk = sum(1 for ch in text if "\u4E00" <= ch <= "\u9FFF")
        scores[enc] = strict_bonus + kana * 5.0 + cjk * 0.5
    return "cp932" if scores["cp932"] > scores["gbk"] else "gbk"


def export_mes(src: Path, dst: Path, encoding: str) -> tuple[int, str]:
    data = src.read_bytes()
    _jumps, _code_start, tokens = parse_mes(data)
    if encoding == "auto":
        chunks: list[bytes] = []
        for _off, op, raw in tokens:
            if 0x4B <= op <= 0x4E:
                chunks.append(bytes((b + DEC_KEY) & 0xFF for b in raw[1:].rstrip(b"\x00")))
            elif op == OPT_UNENC_OPCODE:
                chunks.append(raw[1:].rstrip(b"\x00"))
        encoding = _detect_encoding(chunks)

    entries: list[dict[str, object]] = []
    for idx, (_off, op, raw) in enumerate(tokens):
        if 0x4B <= op <= 0x4E:
            text = _dec_str(raw[1:], encoding)
            ctx = "name" if op == NAME_OPCODE else f"op=0x{op:02X}"
            entries.append({
                "key": f"{idx}:{op}",
                "original": text,
                "translation": "",
                "context": ctx,
            })
        elif op == OPT_UNENC_OPCODE:
            text = raw[1:].rstrip(b"\x00").decode(encoding, errors="surrogateescape")
            entries.append({
                "key": f"{idx}:{op}",
                "original": text,
                "translation": "",
                "context": "unenc",
            })
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(entries), encoding


def import_mes(src: Path, js_path: Path, dst: Path, out_encoding: str) -> None:
    data = src.read_bytes()
    jumps, _code_start, tokens = parse_mes(data)
    entries = json.loads(js_path.read_text(encoding="utf-8"))
    replacements: dict[int, bytes] = {}
    for item in entries:
        if "key" in item:
            idx_str, op_str = str(item["key"]).split(":", 1)
            idx = int(idx_str)
            op = int(op_str)
            trans = str(item.get("translation", ""))
            orig = str(item.get("original", ""))
            msg = trans if trans != "" else orig
        else:
            idx = int(item["idx"])
            op = int(item["op"])
            msg = str(item["message"])
        if 0x4B <= op <= 0x4E:
            replacements[idx] = bytes([op]) + _enc_str(msg, out_encoding)
        elif op == OPT_UNENC_OPCODE:
            replacements[idx] = bytes([op]) + msg.encode(out_encoding, errors="surrogateescape") + b"\x00"

    old_to_new: dict[int, int] = {}
    out_code = bytearray()
    for idx, (old_off, _op, raw) in enumerate(tokens):
        old_to_new[old_off] = len(out_code)
        new_raw = replacements.get(idx, raw)
        out_code.extend(new_raw)

    new_jumps: list[int] = []
    for j in jumps:
        if j in old_to_new:
            new_jumps.append(old_to_new[j])
        else:
            # Fallback: find the nearest token containing j
            mapped = j
            for old_off, _op, raw in tokens:
                if old_off <= j < old_off + len(raw):
                    mapped = old_to_new[old_off] + (j - old_off)
                    break
            new_jumps.append(mapped)

    header = struct.pack(f"<I{len(new_jumps)}I", len(new_jumps), *new_jumps)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(header + bytes(out_code))


def main() -> None:
    parser = argparse.ArgumentParser(description="Eternal Fantasy (ef/0x466A) .mes export/import tool")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sp_e = sub.add_parser("export")
    sp_e.add_argument("src", type=Path)
    sp_e.add_argument("dst", type=Path)
    sp_e.add_argument("--encoding", default="auto")

    sp_i = sub.add_parser("import")
    sp_i.add_argument("src", type=Path)
    sp_i.add_argument("json", type=Path)
    sp_i.add_argument("dst", type=Path)
    sp_i.add_argument("--out-encoding", default="gbk")

    args = parser.parse_args()
    if args.cmd == "export":
        count, used_enc = export_mes(args.src, args.dst, args.encoding)
        print(f"Exported {count} entries ({used_enc}) -> {args.dst}")
    elif args.cmd == "import":
        import_mes(args.src, args.json, args.dst, args.out_encoding)
        print(f"Imported -> {args.dst}")


if __name__ == "__main__":
    main()
