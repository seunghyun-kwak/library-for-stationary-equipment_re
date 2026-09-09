# -*- coding: utf-8 -*-
"""전량 추출 관리자 — 워커를 배치 단위로 돌리고 멈추면 죽여서 넘긴다.

Word COM 자동화는 문서 하나에서 모달 대기로 멈추면 스스로 못 빠져나온다.
그래서 워커를 자식 프로세스로 띄우고 **벽시계 타임아웃**으로 감시한다.
멈추면 자식과 그 Word 를 죽이고, 멈춘 문서(`cur<N>.txt`)를 건너뛰기 목록에 넣고
다음 배치를 다시 띄운다.

실패에서 배운 것
  · **로그 출력이 작업을 죽였다.** stdout 을 파일로 리다이렉트하면 기본 인코딩이
    cp949 가 되고, 워커 출력에 섞인 U+FFFD 를 찍다가 UnicodeEncodeError 로
    runner 가 종료됐다. 그래서 1,812건에서 추출이 멈췄다. 출력 스트림을 UTF-8 로
    고정하고, `say()` 는 어떤 예외도 밖으로 내보내지 않는다.
  · 라운드 하나에서 난 예외로 전체가 끊기지 않게 라운드를 감싼다.
  · Word 는 DCOM 으로 뜨므로 파이썬 자식이 아니다. 전역 `taskkill /IM WINWORD`
    를 쓰면 다른 워커의 Word 까지 죽으므로, 워커가 남긴 PID 만 죽인다.

사용법
  python src/extract_runner.py <portfolio.json> <출력dir> <워커수> [배치] [타임아웃초]
  (워커 번호는 환경변수 NCR_WID)
"""

from __future__ import annotations

import os
import subprocess
import sys
import time

# 로그를 파일로 리다이렉트하면 stdout 기본 인코딩이 cp949 가 된다.
# 워커 출력에는 U+FFFD 가 섞이므로 UTF-8 로 고정해야 죽지 않는다.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PY = sys.executable
HERE = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.join(HERE, "extract_worker.py")


def kill_tree(proc: subprocess.Popen) -> None:
    for fn in (lambda: subprocess.run(["taskkill", "/T", "/F", "/PID",
                                       str(proc.pid)], capture_output=True),
               proc.kill):
        try:
            fn()
        except Exception:
            pass


def kill_my_word(pid_path: str) -> str:
    """이 워커가 띄운 Word 만 죽인다 (전역 taskkill 은 다른 워커까지 죽인다)."""
    try:
        pid = open(pid_path, encoding="utf-8").read().strip()
    except Exception:
        return "Word PID 미확인"
    if not pid.isdigit():
        return "Word PID 미확인"
    subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
    try:
        os.remove(pid_path)
    except Exception:
        pass
    return f"Word PID {pid} 종료"


def count_lines(path: str) -> int:
    if not os.path.exists(path):
        return 0
    try:
        with open(path, "rb") as f:
            return sum(1 for _ in f)
    except Exception:
        return 0


def main() -> None:
    pf, outdir = sys.argv[1], sys.argv[2]
    wcount = int(sys.argv[3])
    batch = int(sys.argv[4]) if len(sys.argv) > 4 else 200
    timeout = int(sys.argv[5]) if len(sys.argv) > 5 else 600
    workroot = os.path.join(outdir, "_work")
    os.makedirs(workroot, exist_ok=True)

    wid = int(os.environ.get("NCR_WID", "0"))
    out_path = os.path.join(outdir, f"part{wid}.jsonl")
    skip_path = os.path.join(outdir, f"skip{wid}.txt")
    cur_path = os.path.join(outdir, f"cur{wid}.txt")
    pid_path = os.path.join(outdir, f"word{wid}.pid")
    log = os.path.join(outdir, f"runner{wid}.log")

    def say(msg: str) -> None:
        """진행 로그. 어떤 예외도 밖으로 내보내지 않는다 —
        로그 한 줄 때문에 몇 시간짜리 작업이 멈추면 안 된다."""
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        try:
            print(line, flush=True)
        except Exception:
            try:
                print(line.encode("ascii", "replace").decode("ascii"), flush=True)
            except Exception:
                pass
        try:
            with open(log, "a", encoding="utf-8", errors="replace") as f:
                f.write(line + "\n")
        except Exception:
            pass

    def one_round() -> tuple[bool, int, int, bool]:
        """배치 하나를 돌린다 → (완료여부, 시작건수, 끝건수, 멈춤여부)"""
        before = count_lines(out_path)
        proc = subprocess.Popen(
            [PY, "-u", WORKER, pf, outdir, str(wid), str(wcount),
             workroot, str(batch)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace")

        last_grow, seen, stalled = time.time(), before, False
        while proc.poll() is None:
            time.sleep(5)
            now = count_lines(out_path)
            if now > seen:
                seen, last_grow = now, time.time()
            if time.time() - last_grow > timeout:
                hung = ""
                try:
                    hung = open(cur_path, encoding="utf-8").read().strip()
                except Exception:
                    pass
                say(f"멈춤 감지 — 죽이고 건너뜀: {hung[:88]}")
                kill_tree(proc)
                say("  " + kill_my_word(pid_path))
                if hung:
                    try:
                        with open(skip_path, "a", encoding="utf-8") as f:
                            f.write(hung + "\n")
                    except Exception:
                        pass
                stalled = True
                break

        try:
            out = proc.stdout.read() if proc.stdout else ""
        except Exception:
            out = ""
        drained = "DRAINED" in (out or "")
        for ln in (out or "").splitlines()[-2:]:
            if ln.strip():
                say("  " + ln.strip())
        return drained, before, count_lines(out_path), stalled

    say(f"runner w{wid} 시작 (배치 {batch}, 무진행 타임아웃 {timeout}s)")
    rounds = quiet = stalls = 0

    while True:
        rounds += 1
        try:
            drained, before, after, stalled = one_round()
        except Exception as e:
            say(f"라운드 예외 — 계속 진행: {type(e).__name__}: {e}"[:170])
            time.sleep(10)
            continue

        stalls += 1 if stalled else 0
        say(f"라운드 {rounds}: {before} -> {after} (+{after - before}), "
            f"멈춤 누적 {stalls}")

        if drained:
            say("DRAINED — 담당 분량 완료")
            break
        if after == before:
            quiet += 1
            if quiet >= 3:
                say("세 라운드 연속 진행 없음 — 중단")
                break
            time.sleep(20)
        else:
            quiet = 0
        if rounds > 400:
            say("라운드 상한 도달 — 중단")
            break

    say(f"runner w{wid} 종료 (총 {count_lines(out_path)}건, 멈춤 {stalls})")


if __name__ == "__main__":
    main()
