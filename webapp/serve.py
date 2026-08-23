"""프로덕션 서버 진입점 — waitress로 app.py를 구동한다.
Flask 내장 개발서버(werkzeug)는 단일 스레드라 여러 동료가 동시에 접속하면
느려지거나 요청이 밀릴 수 있어, 배포 시에는 waitress(순수 파이썬 WSGI 서버,
Windows에서 별도 컴파일 없이 동작)를 사용한다."""
import os
import socket
from waitress import serve
from app import app

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 5000))


def _lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    ip = _lan_ip()
    print("=" * 50)
    print("  고정기계 검사이력 관리 시스템 - 서버 시작")
    print(f"  사내 동료 접속 주소: http://{ip}:{PORT}")
    print(f"  이 PC에서 접속: http://localhost:{PORT}")
    print("  (종료하려면 이 창을 닫거나 Ctrl+C)")
    print("=" * 50)
    serve(app, host=HOST, port=PORT, threads=8)
