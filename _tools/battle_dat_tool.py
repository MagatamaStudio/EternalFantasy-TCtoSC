#!/usr/bin/env python3
"""
Eternal Fantasy (CIRCUS) - BattleSetting/*.dat decode/encode tool.

Each CNV_BATTLE .dat file keeps its first two header lines as plain ASCII,
and applies a simple +1 byte offset obfuscation to every subsequent line
(excluding CR/LF line endings).

Usage:
  python battle_dat_tool.py decode <input.dat> <output.txt> [--encoding cp932|gbk|utf-8]
  python battle_dat_tool.py encode <input.txt> <output.dat> [--encoding cp932|gbk|utf-8]
  python battle_dat_tool.py decode-dir <in_dir> <out_dir> [--encoding cp932|gbk|utf-8]
  python battle_dat_tool.py encode-dir <in_dir> <out_dir> [--encoding cp932|gbk|utf-8]
"""

from __future__ import annotations

import argparse
from pathlib import Path


def _shift_bytes(data: bytes, delta: int) -> bytes:
    lines = data.split(b"\n")
    out_lines: list[bytes] = []
    for idx, raw_line in enumerate(lines):
        has_cr = raw_line.endswith(b"\r")
        body = raw_line[:-1] if has_cr else raw_line
        if idx < 2 or not body:
            shifted = body
        else:
            shifted = bytes((b + delta) & 0xFF for b in body)
        out_lines.append(shifted + (b"\r" if has_cr else b""))
    return b"\n".join(out_lines)


def _detect_encoding(data: bytes) -> str:
    # Try strict UTF-8 first, then GBK (most existing BattleSetting files), then CP932.
    for enc in ("utf-8", "gbk", "cp932"):
        try:
            data.decode(enc, errors="strict")
            return enc
        except UnicodeDecodeError:
            continue
    return "gbk"


def decode_file(src: Path, dst: Path, encoding: str) -> None:
    raw = src.read_bytes()
    dec = _shift_bytes(raw, -1)
    enc = _detect_encoding(dec) if encoding.lower() == "auto" else encoding
    text = dec.decode(enc, errors="surrogateescape")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(text, encoding="utf-8", newline="")


def encode_file(src: Path, dst: Path, encoding: str) -> None:
    text = src.read_text(encoding="utf-8")
    enc_name = "gbk" if encoding.lower() == "auto" else encoding
    plain = text.encode(enc_name, errors="surrogateescape")
    enc = _shift_bytes(plain, +1)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(enc)


def main() -> None:
    parser = argparse.ArgumentParser(description="Decode/Encode Eternal Fantasy CNV_BATTLE .dat files")
    sub = parser.add_subparsers(dest="cmd", required=True)

    for name in ("decode", "encode", "decode-dir", "encode-dir"):
        sp = sub.add_parser(name)
        sp.add_argument("src", type=Path)
        sp.add_argument("dst", type=Path)
        sp.add_argument("--encoding", default="gbk", help="Text encoding of the .dat content (e.g. gbk, cp932)")

    args = parser.parse_args()
    if args.cmd == "decode":
        decode_file(args.src, args.dst, args.encoding)
    elif args.cmd == "encode":
        encode_file(args.src, args.dst, args.encoding)
    elif args.cmd == "decode-dir":
        for p in sorted(args.src.glob("*.dat")):
            decode_file(p, args.dst / (p.stem + ".txt"), args.encoding)
    elif args.cmd == "encode-dir":
        for p in sorted(args.src.glob("*.txt")):
            encode_file(p, args.dst / (p.stem + ".dat"), args.encoding)


if __name__ == "__main__":
    main()
