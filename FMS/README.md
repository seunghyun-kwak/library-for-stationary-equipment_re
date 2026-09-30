# FMS — 공무 설비관리시스템 (고정장치 360 통합조회)

`stitch_ (3)/code.html` 디자인을 실제 데이터로 채운 **별도 서버**. 기존 검사이력 시스템(포트 5000)과 독립이며
둘을 동시에 띄울 수 있다. 데이터는 **기존 모듈을 불러 쓰기만** 한다 — 복사하지 않았다(`adapter.py`).

```
FMS_server_start.bat   더블클릭  →  "FMS Server" 창 + http://localhost:5100
```
끄기: FMS Server 창 닫기. 코드 반영: 그 창에서 Ctrl+C → 5초 뒤 자동 재시작. 로그: `FMS/fms_server.log`.

## 다른 사람 접속 — 공유 링크

서버는 이 PC 의 모든 네트워크 인터페이스(0.0.0.0)에 열려 있고, 방화벽은 `D:\Cowork\System\Python\python.exe`
인바운드가 이미 허용돼 있어 **같은 사내망(hanwha.com 도메인)의 PC 라면 아래 주소로 바로 열린다.**

```
http://1108190-PC:5100            ← 이걸 전달 (호스트명은 고정)
http://1108190-PC.htg.hanwha.com:5100
http://10.41.82.249:5100          ← IP 는 Wi-Fi DHCP 라 바뀔 수 있음
```

- `FMS_server_start.bat` 을 실행하면 창 아래에 공유 링크를 찍고, `FMS/FMS_link.url`(더블클릭 바로가기) 을 새로 쓴다.
  메일·메신저로 링크나 이 .url 파일을 보내면 된다. `/api/status` 의 `share_urls` 로도 확인 가능.
- **디자인 원본(stitch code.html) 도 같은 서버에서**: `http://1108190-PC:5100/design` (바로가기 `FMS/FMS_design_link.url`).
  `stitch_/stitch_ (3)/code.html` 을 수정 없이 그대로 내보내며 Tailwind 만 서버 사본으로 바꿔 넣는다. `/design/DESIGN.md` 도 열린다.
  예시 이미지·Inter 폰트는 원본대로 구글 서버에서 오므로 인터넷이 막힌 PC 에선 그 부분만 비어 보인다.
- **조건**: 이 PC 가 켜져 있고 FMS Server 창이 살아 있어야 한다(노트북 덮으면 끊김). 보안 프로그램·VPN 으로
  붙은 PC 는 막힐 수 있다 — 상대 PC 에서 `ping 1108190-PC` 가 되면 열린다.
- **알아둘 것**: ① 헤더의 사용자 이름은 `config.json` 값(곽승현)이 모두에게 그대로 보인다 — 로그인 개념 없음.
  ② 점검일지·보고서 기록·NCR 발행은 누가 눌러도 이 PC 의 `inspection.db` 에 저장된다.
  ③ MAPS·NCR 첨부의 "탐색기로 열기"(`/open`) 는 **서버 PC** 에서 탐색기를 띄우므로 남이 누르면 자기 화면엔 아무 일도 없다.

## 화면 — 설비 하나를 고르면 6개 탭

| 탭 / 카드 | 붙인 데이터 | 출처 모듈 |
|---|---|---|
| 요약 스트립 | 태그·이름·공장(팀)·종류·재질·유체·운전조건, 타일 4개 | `ecms_cache`(일일점검·고정기계 이력), `equipment.json`, `ecms_browse.T`(분류·팀 합치기) |
| EDISON 도면·설계정보 | 설계·운전조건, 재질, 태그와 맞는 도면 파일 | 고정기계 이력 → `equipment.json`, `Back_Data/EDISON` (태그 매칭된 파일만) |
| ECMS 일별점검 | 판정·점검항목·검사자·조치결과·성적서 소견 본문, 고정기계 이력(문제점·원인·대책) | `ecms_cache.daily_rows / stationary_rows` |
| NCR 조치현황 | ① 업무흐름 DB의 NCR(상태·기한·작업현황) ② 아카이브 미결 판정(재발·미결·서류미비) ③ 본문(문제점·원인·대책) ④ 손상기구(확정/추정) | `workflow.service`, `ncr_open.for_equipment`, `ncr_body.sqlite`, `dm_link.for_equipment` |
| MAPS 검사보고서 | 보고서 목록·상태·첨부(탐색기로 열기) | `search_all.search_maps` (공유폴더 읽기전용) |
| Damage Mechanism | NCR 이력의 기구(확정/추정) + **최근 소견 원문으로 엔진 즉석 판정**(신뢰도·근거·배제) | `dm_link`, `dm_screener` |
| RBI 위험도 | **미연동** — 등급을 만들지 않는다. 평가 입력 참고값(NCR 사건·기구·조치필요 이력·재질·운전)만 | — |
| 요약창 [설비 현황] | 고정장치 12,254종 분류·공장별 분포·최근 조치필요 | `ecms_browse` |
| 요약창 [업무 현황] | 검사계획 실시율·미조치 NCR·알람·오늘 eCMS 등록 | `workflow.analysis.dashboard` |
| 요약창 [분석] | 최근 30일 Trouble(조치필요·이상)·취약설비·손상기구별 설비 수 | `ecms_browse`, `workflow.analysis`, `dm_link` |

## 쓰기 기능 — 어디에 저장되나

사내 eCMS·MAPS 원본에는 **쓰지 않는다.** 모두 업무흐름 DB(`webapp/data/inspection.db`)에 남고 기존 서버의 업무 현황판·NCR 추적·설비 타임라인에 그대로 보인다.

| 버튼 | 저장 | 자동 처리 |
|---|---|---|
| 점검일지 작성 | `result` (source `FMS 점검일지`) | 판정 조치필요 → 3일, 경향관리 → 14일 내 NCR 발행 알람 |
| 검사보고서 기록 | `result` (source `FMS 보고서 기록`) | 〃 |
| NCR 초안 작성 → 초안 생성 | 저장 없음 — `ncr_draft.build` 가 [문제점]/[원인]/[대책]/[조치결과] + 인용 코드 생성 | 소견은 최근 조치필요 성적서 본문으로 미리 채움 |
| NCR 초안 작성 → NCR 발행 | `ncr` (번호 자동 `NCR-YY-NNN`, 시급도별 기한) | 손상기구·초안 본문을 sections 에 보존 |

## 파일

| 파일 | 역할 |
|---|---|
| `app.py` | Flask 라우트. `python FMS/app.py [port]` (기본 5100, waitress) |
| `adapter.py` | 탭별 데이터 조립 — 기존 모듈 import, 원본 없으면 `available:false` |
| `templates/fms.html` | 디자인 HTML(헤더·탭·카드·모달 4개). Tailwind 설정은 원본 그대로 |
| `static/fms.js` | 검색·탭·카드 렌더·모달 동작 |
| `static/vendor/tailwind.js` | Tailwind Play CDN 스크립트 로컬 사본(사내망 대비), 실패 시 CDN 폴백 |
| `config.json` | 기본 공장·기본 설비·T/A 일자(`ta_date`, 헤더 D-day)·사용자 표시명 |
| `FMS_server_start.bat` / `fms_server_loop.bat` | 실행기(순수 ASCII — cmd 파서 문제 회피) |

## 알아 둘 것

- 첫 요청은 30초쯤 걸릴 수 있다 — NCR 아카이브(공유폴더) 스캔. 서버 기동 시 백그라운드로 미리 돌리므로 보통은 바로 뜬다.
- 검색은 eCMS 설비 14,984종 + MAPS/NCR 태그. 라인번호(`3"P92109`)도 된다.
- **Q&A(헤더 우측 상단)** — 사용자가 불만사항·오류 신고·개선 요청·질문을 남기는 곳(`qna_store.py`, 이 PC 의 `FMS/data/fms_qna.sqlite`,
  git 제외). 누구나 쓰고 답글을 달며 접수 → 답변완료 → 처리완료. API `/api/qna`(GET·POST), `/api/qna/<id>/reply`, `/api/qna/<id>/status`.
  VIBEHub 판은 같은 화면·API 가 앱 PostgreSQL(`fms_qna`)에 쓴다.
- 손상기구 즉석 판정의 입력은 "성적서 소견 본문 > 고정기계 이력 문제점 > NCR 본문 문제점" 순으로 있는 것을 쓴다. 신뢰도 '낮음' 이하는 참고값이다.
- 디자인의 `회전기계/전기/계장 360`, `RBI Grade`, `EDISON DMS 직접 연동`, `공정안전 심의 승인요청`은 원본 데이터·시스템이 없어 **버튼만 비활성**으로 두었다.
- 포트 5101 은 개발 미리보기용(`API/.claude/launch.json`).
