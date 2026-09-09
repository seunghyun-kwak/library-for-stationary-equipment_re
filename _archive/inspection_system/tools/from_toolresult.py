"""MCP sql 도구가 저장한 결과 파일에서 '~|~' 구분 행을 뽑아 JSON 배열로 만든다.

결과가 크면 도구가 파일로 저장하는데, 그 파일을 그대로 넘기면 된다.
결과가 작아 화면에만 나온 경우에는 그 내용을 텍스트 파일로 저장해 넘겨도 동작한다.

    py -3.12 tools\\from_toolresult.py <결과파일> <출력json> [필드수]

필드수 기본값 13 (일일점검 12개 + 성적서 파일명).
필드수가 맞지 않는 행은 버리고 몇 건 버렸는지 알려준다.
"""
import json
import re
import sys

src = sys.argv[1]
out = sys.argv[2]
nf = int(sys.argv[3]) if len(sys.argv) > 3 else 13

raw = open(src, encoding="utf-8", errors="replace").read()

vals = []
i = raw.find("{")
if i != -1:
    try:
        d = json.loads(raw[i:raw.rfind("}") + 1])
        vals = [r.get("r") for r in d.get("rows", []) if isinstance(r, dict)]
    except Exception:
        vals = []
if not vals:
    # 잘렸거나 JSON 이 아닌 경우 — 온전한 "r": "..." 값만 건져낸다
    for m in re.finditer(r'"r"\s*:\s*"((?:[^"\\]|\\.)*)"', raw):
        try:
            vals.append(json.loads('"' + m.group(1) + '"'))
        except Exception:
            pass

rows, dropped = [], 0
for v in vals:
    if not isinstance(v, str):
        dropped += 1
        continue
    parts = v.split("~|~")
    if len(parts) != nf:
        dropped += 1
        continue
    rows.append(parts)

with open(out, "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False)

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
print(f"{len(rows):,}건 -> {out}" + (f"   (필드수 불일치로 버림 {dropped}건)" if dropped else ""))
