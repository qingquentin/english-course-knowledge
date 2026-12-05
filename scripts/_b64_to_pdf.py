# -*- coding: utf-8 -*-
"""把浏览器 browser_evaluate 存下的 「CT:..|LEN:..|base64」 文本解码成 PDF。"""
import base64
import re
import sys

raw = open(sys.argv[1], encoding="utf-8", errors="replace").read().strip()
if raw.startswith('"') and raw.endswith('"'):
    raw = raw[1:-1]
m = re.match(r"CT:([^|]*)\|LEN:(\d+)\|(.*)$", raw, re.S)
if not m:
    print("NO MATCH, head:", raw[:100])
    sys.exit(1)
ct, ln, b64 = m.group(1), int(m.group(2)), m.group(3)
data = base64.b64decode(b64)
open(sys.argv[2], "wb").write(data)
ok = data[:5].lstrip().startswith(b"%PDF")
print(f"ct={ct} declared={ln} decoded={len(data)} pdf={ok} magic={data[:5]!r}")
sys.exit(0 if ok else 2)
