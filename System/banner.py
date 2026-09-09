# -*- coding: utf-8 -*-
"""서버 시작 안내문 출력.

배치 파일(.bat) 안에 한글을 넣으면 cmd.exe 가 멀티바이트 문자에서 파싱 위치를
잃어버려 그 뒤 명령이 통째로 깨진다(실제로 `powershell`→`rshell`,
`start "" http://…`→`'http:' 명령 아님` 으로 실행됐다).
그래서 .bat 은 순수 ASCII 로만 두고, 한글 안내는 이 스크립트가 출력한다.

사용: python System\banner.py <running|started|error> [LAN_IP]
"""
import socket
import sys

LINE = "=" * 60


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "started"
    ip = sys.argv[2] if len(sys.argv) > 2 else lan_ip()

    if mode == "error":
        print()
        print(LINE)
        print("  서버를 시작하지 못했습니다.")
        print(LINE)
        print("  System\\server.log 의 마지막 부분을 확인하세요.")
        print()
        return

    head = "서버가 이미 실행 중입니다" if mode == "running" else "서버 시작 완료"
    print()
    print(LINE)
    print("  고정기계 검사이력 관리 시스템 — " + head)
    print(LINE)
    print("   이 PC        :  http://localhost:5000")
    print("   동료 접속    :  http://%s:5000" % ip)
    print(LINE)
    print()
    print("   [메뉴] 업무 현황판 · 검사계획 · NCR 추적 · NCR 분석 · 손상기구 판정")
    print()
    print("   동료에게는 위 [동료 접속] 주소를 알려주세요.")
    print("   접속이 안 되면 관리자 권한으로 System\\방화벽_포트열기.bat 실행")
    print("   서버를 끄려면 'Inspector Server' 창을 닫으세요.")
    print()


if __name__ == "__main__":
    main()
