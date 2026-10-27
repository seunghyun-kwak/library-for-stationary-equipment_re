# -*- coding: utf-8 -*-
"""FMS(fixed-equipment-inspection) 앱용 RBI 축약 DB 를 만든다.

원천은 htc-rbi 앱의 축약 DB(`htc-rbi/data/rbi_slim.db.gz`, 233 MB 메모리) 인데 FMS 는 설비 태그 하나를
조회할 뿐이라 필요한 표만 더 줄인다 — 부품 기본 정보·실행 결과(4종 실행)·KGS 등급·회로 이름·두께 요약.
산출: `Fixed-equipment-inspection/fixed-equipment-inspection/core/RBI/rbi_slim.db.gz` (앱이 메모리에 올려 읽기 전용으로 쓴다).

    py -3 RBI/_work/deploy/build_fms_rbi.py            # htc-rbi 축약 DB 에서
    py -3 RBI/_work/deploy/build_fms_rbi.py --full     # RBI/data/rbi.db(원본 1.4 GB) 에서
"""
import gzip
import pathlib
import sqlite3
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[3]
SRC_GZ = REPO / "htc-rbi" / "data" / "rbi_slim.db.gz"
SRC_FULL = REPO / "RBI" / "data" / "rbi.db"
OUT = REPO / "Fixed-equipment-inspection" / "fixed-equipment-inspection" / "core" / "RBI" / "rbi_slim.db.gz"

COMPONENT_COLS = ["id", "plant", "unit", "equipment_id", "rep_equipment", "description", "equipment_type", "comp_type",
                  "loop_id", "rep_fluid", "material_name", "p_oper", "t_oper", "t_nom", "t_min", "install_date",
                  "insp_period", "next_reg_insp_date", "no_assessment"]
RESULT_COLS = ["component_id", "run_id", "rbi_date", "plan_date", "df_thin", "df_scc", "df_ext", "df_htha", "df_brit", "df_mfat",
               "df_total", "pof", "pof_cat", "cof_area", "cof_area_cat", "cof_fin", "cof_fin_cat", "risk_area", "risk_fin",
               "rank_area", "rank_fin", "target_date", "recommended_effectiveness", "plan_exceeded", "plan_target_years"]
KGS_COLS = ["plant", "equipment_id", "unit", "rank_area", "rank_fin", "area_grade", "fin_grade", "thin_dm", "scc_dm", "pof", "cof_area"]


def open_source(full):
    if full:
        con = sqlite3.connect(f"file:{SRC_FULL}?mode=ro", uri=True)
        return con, str(SRC_FULL)
    con = sqlite3.connect(":memory:")
    con.deserialize(gzip.open(SRC_GZ, "rb").read())
    return con, str(SRC_GZ)


def main():
    full = "--full" in sys.argv
    t0 = time.time()
    src, src_name = open_source(full)
    have = {r[1] for r in src.execute("PRAGMA table_info(rbi_result)")}
    rcols = [c for c in RESULT_COLS if c in have]          # 원본 DB 엔 plan_exceeded 가 없다
    out = sqlite3.connect(":memory:")
    out.executescript(f"""
        CREATE TABLE component ({", ".join(COMPONENT_COLS)});
        CREATE TABLE rbi_result ({", ".join(rcols)});
        CREATE TABLE kgs_result ({", ".join(KGS_COLS)});
        CREATE TABLE corrosion_loop (plant, loop_id, name, dm_desc);
        CREATE TABLE thickness_summary (plant, equipment_id, n, first_date, last_date, t_min_read);
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
    """)
    out.executemany(f"INSERT INTO component VALUES ({','.join('?' * len(COMPONENT_COLS))})",
                    src.execute(f"SELECT {', '.join(COMPONENT_COLS)} FROM component"))
    out.executemany(f"INSERT INTO rbi_result VALUES ({','.join('?' * len(rcols))})",
                    src.execute(f"SELECT {', '.join(rcols)} FROM rbi_result"))
    out.executemany(f"INSERT INTO kgs_result VALUES ({','.join('?' * len(KGS_COLS))})",
                    src.execute(f"SELECT {', '.join(KGS_COLS)} FROM kgs_result"))
    out.executemany("INSERT INTO corrosion_loop VALUES (?,?,?,?)",
                    src.execute("SELECT plant, loop_id, name, dm_desc FROM corrosion_loop"))
    out.executemany("INSERT INTO thickness_summary VALUES (?,?,?,?,?,?)",
                    src.execute("SELECT plant, equipment_id, count(*), min(read_date), max(read_date), min(t_min_read) "
                                "FROM thickness_reading GROUP BY plant, equipment_id"))
    out.executescript("""
        CREATE INDEX ix_comp_eq ON component (equipment_id);
        CREATE INDEX ix_comp_rep ON component (rep_equipment);
        CREATE INDEX ix_res_comp ON rbi_result (component_id, run_id);
        CREATE INDEX ix_kgs_eq ON kgs_result (equipment_id);
        CREATE INDEX ix_thk_eq ON thickness_summary (equipment_id);
    """)
    runs = sorted({r[0] for r in out.execute("SELECT DISTINCT run_id FROM rbi_result")})
    out.executemany("INSERT INTO meta VALUES (?,?)", [
        ("built_at", time.strftime("%Y-%m-%d %H:%M")), ("source", src_name), ("runs", ",".join(runs)),
        ("components", str(out.execute("SELECT count(*) FROM component").fetchone()[0])),
        ("rbi_date", out.execute("SELECT max(rbi_date) FROM rbi_result WHERE run_id LIKE '%ed2025'").fetchone()[0] or ""),
    ])
    out.commit()
    out.execute("VACUUM")
    data = out.serialize()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wb", compresslevel=9) as f:
        f.write(data)
    print(f"{OUT}  raw {len(data)/1e6:.1f} MB → gz {OUT.stat().st_size/1e6:.1f} MB · 실행 {runs} · {time.time()-t0:.0f}초")


if __name__ == "__main__":
    main()
