# /moc — 변경관리(MOC/EWR) 조회

설비 번호나 EWR 번호로 EDISON 변경관리(MOC) 를 읽는 레시피. 원천은 사내 MCP(htc-mcp) 의 `sql(source='edison', db='moc')`
(MS SQL, 읽기 전용). 작업허가서(/ptw) 와 호출 통로(`skills/ptw/ptw_direct.py` 의 `Session`)를 같이 쓴다.

## 1. 무엇을 얻는가 (실측 2026-11-26, C1-DA101BM)

| 묶음 | 테이블 | 내용 |
|---|---|---|
| 변경요청 본문 | MOC_MAIN | 제목, 발의구분(A 일반·B 비상·C 임시·D 계획투자·E 비계획투자·F 증설·G 긴급·H 노후투자), 우선순위 1~4, 현재 단계(MC010 발의 → MC070 완료), 기각 여부, 변경개요·개선방안·주요위험성·변경효과 서술문, 요청일·착공예정·필수종료·가동일·최종완료(varchar8 YYYYMMDD), 위험성평가 대상·점수, SOP 검토 여부 |
| 단계별 결재 | MOC_APPR_STATUS | 발의·공정검토·P&ID IF·환경안전인허가·상세설계·Pre As-Built·가동전점검·완료 각 상태(2 완료, -1 반려/취소, 1 진행)와 결재일 |
| 가동전점검(PSSR) | MOC_POC | 점검 항목·결과·완료 여부 |
| 첨부 목록 | MOC_PRC_RSLT → MOC_ATTACH | 단계별 파일명·형식·크기·서버 내부 경로 |

`m6_find_moc` 도구는 기간 365일 제한(그 이상은 TooBroad), 기간 없으면 503, `tag` 인자 무시 → 설비별 이력엔 못 쓴다. SQL 로 간다.

## 2. 설비 번호로 찾는 법

MOC 에는 설비 태그 컬럼이 없다. 제목·개요·방안·효과 텍스트에 LIKE 로 건다. 표기가 섞여 있어(DA101B / DA-101B / DA101BM / DA-101AM/BM)
`moc_direct.py` 가 변형을 만든다: `C1-DA101BM` → C1-DA101BM, DA101BM, DA-101BM, DA101B, DA-101B. 숫자까지만 남기는 변형(DA101)은 너무 넓어 뺀다.

- 표의 `일치=정확` 은 전체 태그가 본문에 있는 건, `유사` 는 변형만 걸린 건(다른 공장의 같은 번호일 수 있음 — 제목의 공장명으로 가린다).
- 같은 EWR 이 버전(VER_SN)마다 행이 있다(EWR_ID = EWR_NO + 3자리 VER_SN). 항상 `MAX(VER_SN)` 만, `DEL_YN='N'` 필수.
- `PLAN` 컬럼은 MS SQL 예약어 → `[PLAN]`.
- MOC_APPR_DETAIL(결재자 사번·이름), MOC_SOP_MST·MOC_SPO_PNID_APPR 의 EMP_* 는 PII → SELECT 하지 않는다.

## 3. Cowork 에서 부르기 (표준 호출)

```bash
py -3.12 -X utf8 D:\Cowork\library_for_stationary_equipment\skills\moc\moc_direct.py search C1-DA101BM
py -3.12 -X utf8 D:\Cowork\library_for_stationary_equipment\skills\moc\moc_direct.py detail EWR150252
py -3.12 -X utf8 D:\Cowork\library_for_stationary_equipment\skills\moc\moc_direct.py attach EWR150252 EWR140468
```

- `search` 는 최신 버전 목록 표(EWR·요청일·완료일·구분·우선·단계·일치·제목). `detail` 은 본문 네 서술문 + 단계별 결재 + PSSR 요약 + 첨부 표. `--json` 이면 원본 행.
- 출력을 그대로 채팅에 붙이고 두세 줄만 덧붙인다. 파일로 저장하지 않는다. 같은 턴에서 재조회·시간 측정을 반복하지 않는다.
- 시간(실측): 고정 비용 약 4.5s + search 4s(텍스트 4열 LIKE) ≈ 8.5s, detail ≈ 4.5s.

## 4. 첨부 파일 — 경로 복사로는 못 열고, MOC 웹 세션으로 내려받는다 (2026-11-26 실측)

- `MOC_ATTACH.FILE_PATH` 는 MOC 서버 내부 상대경로(`\MIG\ZTMOC1016\<EWR_ID>_<단계>_<순번>_P\`, 최근 건은 `\SOP\<번호>\`)다.
  공유폴더(UNC)가 아니라 복사해도 열리지 않는다.
- 내려받기 주소: `POST https://moc.hanwha-total.net:14001/Common/AttachFile/DownloadAttachFile` form `AttachId=<ATTACH_ID>&Seq=<SEQ>`.
  MOC 웹 세션 쿠키가 있어야 하고, 세션은 Circle 로그인 → MySystem(SLO) → EP 의
  `controller.IViewInfo?type=URL2&target=<MOC /Login/SloLogon?ReturnUrl=...>&param=authType=2` 로만 만들어진다
  (MOC 의 SloLogon 을 직접 열면 Service Unavailable). 응답은 content-type application/unknown, 파일명은 content-disposition filename*.
- 스크립트: `py -3.12 -X utf8 skills/moc/moc_fetch.py EWR150252 [--only pdf] [--out 폴더]` 또는 `--attach 4222:3`.
  Edge 창을 띄워 사용자가 로그인하면 나머지는 자동. 기본 저장 위치 `skills/moc/downloads/<EWR>/`. 쿠키는 저장하지 않는다.
- 받은 파일 앞 4바이트가 `SCDS` 면 SoftCamp DRM 포장(EWR150252 의 pptx 가 그랬다) → /krm 으로 평문 사본.
- `*.DWG(Rev.NNN)` 행은 파일이 아니라 EDISON 도면번호+리비전 참조(SIZE 0, FILE_PATH NULL). MOC 웹에서도 `GetFileViewUrl`(OBID) 로
  EDISON viewAndMarkup 을 여는 링크일 뿐이다. 리비전·연결 태그는 `edison_find_drawing {"docno": "DK3552-C1005D", "latest_only": false}`,
  실물은 EDISON 도면 수집기(`EDISON/collect_fms_drawings.py TAG`)로 받는다. 이미 받은 도면은 `EDISON/data/fms_collect/state.jsonl` 에 docno 로 있다.
- 첨부 목록 자체는 MOC 웹 `POST /Common/AttachFile/GetAttachFileList` 로도 나오지만 MCP sql(MOC_PRC_RSLT→MOC_ATTACH) 이 로그인 없이 되므로 그쪽을 쓴다.

## 5. VIBEHub 앱 연동

/ptw SKILL.md 3장과 같은 `db/mcp_helper.call("sql", {"source": "edison", "db": "moc", "query": ...})`. 서비스 계정의 edison/moc 권한은
첫 배포 때 401/403 으로 확인한다. 쿼리는 `moc_direct.py` 의 `search`/`detail`/`attachments` 함수의 SQL 을 그대로 옮긴다(변형 생성은 `tag_variants`).

## 확인 이력

- 2026-11-26 C1-DA101BM 12건(정확 1: EWR150252 가배관, 유사 중 EWR140468 DA-101B HIC·EWR150305 DA-101AM/BM B/V), H1-GF301 16건.
  EWR150252 detail: 결재 8단계, PSSR 15/15, 첨부 11건(PDF 6·PPTX 1·DWG 참조 4).
