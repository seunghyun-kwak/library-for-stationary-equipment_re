# -*- coding: utf-8 -*-
"""일시 실패 기록을 지워 재추출 대상으로 되돌린다.

Word 가 죽어서 난 'RPC 서버를 사용할 수 없습니다' 류는 문서 결함이 아니라
추출기 사정이다. 그런 기록을 남겨 두면 done 집합에 들어가 영구 누락이 된다.
"""
import glob
import json
import os
import sys

FULL = sys.argv[1] if len(sys.argv) > 1 else \
    r"D:\Cowork\library_for_stationary_equipment\NCR_Audit\data\full"

removed = kept = 0
for f in glob.glob(os.path.join(FULL, "part*.jsonl")):
    keep = []
    for line in open(f, encoding="utf-8"):
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("error"):
            removed += 1
        else:
            keep.append(line.rstrip("\n"))
            kept += 1
    with open(f, "w", encoding="utf-8", newline="\n") as out:
        for line in keep:
            out.write(line + "\n")

print(f"실패 기록 {removed}건 제거 / 성공 {kept}건 유지 — 재추출 대상으로 되돌림")
