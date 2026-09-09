# 석유화학 검사팀 참조 코드 카탈로그

API 571 손상기구 KB 와 짝을 이루는 코드·규격·법규 정리본입니다.
손상기구가 *무엇이 왜 손상되었나* 라면, 이 문서는 *그래서 무엇을 근거로 어떻게 조치하나* 에 해당합니다.

> **판(edition) 주의** — 최신판 기준으로 정리했습니다. 사내 보유본이 구판일 수 있으므로 NCR 에 조항을 인용할 때는 보유 판의 조항 번호를 반드시 대조하십시오. 조항 번호는 판이 바뀌면 이동합니다.

## 검사 코드

### API-510 — 압력용기 검사 코드

- **정식명칭** : Pressure Vessel Inspection Code: In-Service Inspection, Rating, Repair, and Alteration
- **발행** : API / 11th ed. (2022.10)
- **적용범위** : 운전 중 압력용기의 검사·등급재산정·수리·개조. 압력용기를 보호하는 안전밸브 포함.
- **대상설비** : 압력용기 (Vessel), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 반응기 (Reactor), 열교환기 (Shell & Tube), 응축기 (Overhead Condenser), 구형탱크 (Sphere, 가압저장)
- **다루는 손상형태** : 전면 감육 (Uniform Thinning), 국부 감육 (Local Thinning), 공식 (Pitting), 균열 (Crack), 블리스터 / 부풀음, 벌징 / 팽창 / 변형
- **대표 조항**
    - `§5` **검사·시험 실무** — 내부·외부·운전중 검사의 방법, 두께측정 위치(CML) 선정, 압력시험 요건.
    - `§6` **검사 주기** — 외부 육안검사는 5년 이내. 내부 또는 운전중 검사는 잔여수명의 1/2 또는 10년 중 짧은 쪽을 넘지 않는다. RBI(API 580/581) 적용 시 조정 가능.
    - `§7` **검사 데이터 평가** — 부식률(장기 LTCR·단기 STCR) 산정, 잔여수명 = (t현재 − t최소) / 부식률, MAWP 재계산. t현재가 t최소 이하이면 잔여수명 0 — 즉시 공학적 평가 필요.
    - `§8` **수리·개조·등급재산정** — 수리는 검사원 승인 절차를 따른다. 등급재산정(rerating)은 계산 근거와 검사 이력이 뒷받침될 때만 가능.
- **NCR 인용 방법** : 압력용기 감육 NCR의 기본 근거. [문제점]에 측정두께 대 t최소, [대책]에 잔여수명 기반 차기 검사주기 재산정을 인용한다.
- **관련 손상기구** : 4.3.3, 4.4.2, 5.1.1.2, 5.1.1.7
- 출처 : https://www.api.org/products-and-services/standards/important-standards-announcements/tradeannouncement-api510

### API-570 — 배관 검사 코드

- **정식명칭** : Piping Inspection Code: In-service Inspection, Rating, Repair, and Alteration of Piping Systems
- **발행** : API / 5th ed.
- **적용범위** : 운전 중 공정배관의 검사·등급재산정·수리·개조.
- **대상설비** : 배관 (Piping), 지중배관 (Underground Piping), 계장 튜빙 / 소구경 배관, 밸브 / 제어밸브 / 안전밸브
- **다루는 손상형태** : 전면 감육 (Uniform Thinning), 국부 감육 (Local Thinning), 공식 (Pitting), 홈 부식 (Grooving / Channeling), 침식 패턴 (말굽·물결·유선형), 균열 (Crack)
- **대표 조항**
    - `§5` **검사 실무** — CML 선정, 주입점·혼합점·데드렉 등 취약부 집중 검사, 소구경 배관·계장 튜빙 관리. 5판에서 염화물 환경 스테인리스 튜빙 지침 보강.
    - `§6` **검사 주기 (배관 등급별)** — 배관을 Class 1~3(및 5)로 분류하여 두께측정·육안검사 주기를 차등 적용. 주기는 잔여수명의 1/2 을 넘지 않는다.
    - `§7` **데이터 평가** — 부식률·잔여수명·최소요구두께 산정. t최소는 압력설계두께와 구조적 최소두께 중 큰 값.
    - `§8` **수리·개조** — 임시 수리(클램프·박스)와 영구 수리의 구분, 용접 수리 요건.
- **NCR 인용 방법** : 배관 NCR의 기본 근거. 주입점·데드렉 손상이면 §5의 취약부 관리 미흡을 재발방지 대책으로 연결한다.
- **관련 손상기구** : 4.2.14, 4.3.3, 5.1.1.3, 5.1.1.7, 5.1.1.2
- 출처 : https://www.api.org/products-and-services/standards/important-standards-announcements/570-574-tradepress

### API-653 — 상압 저장탱크 검사 코드

- **정식명칭** : Tank Inspection, Repair, Alteration, and Reconstruction
- **발행** : API / 5th ed.
- **적용범위** : API 650(및 구 API 12C) 상압 저장탱크의 검사·수리·개조·재건설.
- **대상설비** : 저장탱크 (Storage Tank, 상압)
- **다루는 손상형태** : 전면 감육 (Uniform Thinning), 국부 감육 (Local Thinning), 공식 (Pitting), 균열 (Crack), 누설 (Leak), 변형 / 처짐 / 뒤틀림
- **대표 조항**
    - `§4` **적합성 판정** — 쉘·바닥판·지붕의 최소 허용두께, 침하 평가.
    - `§6` **검사 주기** — 외부 육안 5년 이내, 내부 개방검사는 바닥판 부식률 기반 최대 20년.
    - `§9` **수리·개조** — 바닥판 패치·쉘 판 교체 요건.
- **NCR 인용 방법** : 저장탱크 NCR. 바닥판 부식·누설 시 개방검사 주기 재산정 근거.
- **관련 손상기구** : 4.3.8, 4.3.9, 4.5.7, 4.3.2
- 출처 : https://ndttanknicians.com/api-510-vs-653-vs-570-which-code-applies/

### API-RP-572 — 압력용기 검사 실무

- **정식명칭** : Inspection Practices for Pressure Vessels
- **발행** : API / —
- **적용범위** : 압력용기 검사 방법·기법의 실무 지침 (API 510 의 보조).
- **대상설비** : 압력용기 (Vessel), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 반응기 (Reactor), 구형탱크 (Sphere, 가압저장)
- **대표 조항**
    - `—` **검사 기법** — 용기 부위별 검사 항목·기법 선정 지침.
- **NCR 인용 방법** : 검사 방법의 적정성을 논할 때 보조 근거.
- 출처 : https://inspectioneering.com/tag/api+rp+572

### API-RP-573 — 가열로·보일러 검사

- **정식명칭** : Inspection of Fired Boilers and Heaters
- **발행** : API / —
- **적용범위** : 가열로·보일러의 튜브·내화물·연소계통 검사.
- **대상설비** : 가열로 (Fired Heater) / 가열로 튜브, 보일러 / 폐열회수보일러 (WHB, HRSG), 스택 / 덕트 / 배기계통
- **다루는 손상형태** : 벌징 / 팽창 / 변형, 파열 / 파단 (Fishmouth), 스케일 / 산화막 / 침적물, 박리 / 탈락, 전면 감육 (Uniform Thinning), 변형 / 처짐 / 뒤틀림
- **대표 조항**
    - `—` **튜브 검사** — 튜브 외경 팽창률(크리프 신율) 측정, 두께측정, 튜브스킨 온도 관리, 내화물 상태 점검.
- **NCR 인용 방법** : 가열로 튜브 벌징·과열 NCR 의 검사 방법 근거. 팽창률 판정기준 인용.
- **관련 손상기구** : 4.2.8, 4.2.10, 4.2.11, 4.4.1, 4.4.6, 4.2.18
- 출처 : https://inspectioneering.com/tag/api+rp+573

### API-RP-574 — 배관 부품 검사 실무

- **정식명칭** : Inspection Practices for Piping System Components
- **발행** : API / 5th ed.
- **적용범위** : 배관 부품(밸브·플랜지·피팅 등) 검사 실무. API 570 의 보조.
- **대상설비** : 배관 (Piping), 지중배관 (Underground Piping), 밸브 / 제어밸브 / 안전밸브, 계장 튜빙 / 소구경 배관
- **다루는 손상형태** : 전면 감육 (Uniform Thinning), 국부 감육 (Local Thinning), 침식 패턴 (말굽·물결·유선형)
- **대표 조항**
    - `—` **검사 위치 선정** — 5판에서 검사 활동·위치 선정 지침 확대, 염화물 환경 스테인리스 튜빙 지침 추가, 검사결과 평가·FFS·재평가·수리 안내 보강.
- **NCR 인용 방법** : 배관 CML 선정의 적정성, 소구경 튜빙 손상 시 근거.
- **관련 손상기구** : 4.5.1, 4.2.17
- 출처 : https://www.api.org/products-and-services/standards/important-standards-announcements/570-574-tradepress

### API-RP-576 — 안전밸브 검사

- **정식명칭** : Inspection of Pressure-Relieving Devices
- **발행** : API / —
- **적용범위** : 안전밸브·파열판 등 압력방출장치의 검사·시험·정비.
- **대상설비** : 밸브 / 제어밸브 / 안전밸브
- **다루는 손상형태** : 누설 (Leak), 파울링 / 막힘, 공식 (Pitting)
- **대표 조항**
    - `—` **검사·시험 주기** — 서비스 심각도에 따른 분해점검·설정압 시험 주기.
- **NCR 인용 방법** : 안전밸브 누설·고착 NCR 근거.
- 출처 : https://inspectioneering.com/

## 평가 · 진단

### API-RP-571 — 고정설비 손상기구

- **정식명칭** : Damage Mechanisms Affecting Fixed Equipment in the Refining Industry
- **발행** : API / 3rd ed. (2020.03)  ※ 사내 보유본은 2nd ed. (2011)
- **적용범위** : 정유·석유화학 고정설비에 발생하는 손상기구 66종의 원인·형태·예방·검사.
- **대표 조항**
    - `§4` **산업 공통 손상기구** — 4.2 기계·야금 / 4.3 감육 / 4.4 고온부식 / 4.5 환경조력균열.
    - `§5` **정유공정 특정 손상기구** — 5.1.1 감육 / 5.1.2 환경조력균열 / 5.1.3 기타(HTHA, Ti 수소화).
- **NCR 인용 방법** : [원인] 절의 근거. 손상기구 번호·명칭과 Critical Factors 를 인용한다.
- 출처 : https://inspectioneering.com/tag/api+rp+571

### API-579 — 적합성 평가 (FFS)

- **정식명칭** : API 579-1/ASME FFS-1 Fitness-For-Service
- **발행** : API / ASME / 4th ed. (2021.12)
- **적용범위** : 손상이 확인된 설비를 계속 사용할 수 있는지 정량 평가. 손상 유형별 Part 구성.
- **대상설비** : 압력용기 (Vessel), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 반응기 (Reactor), 열교환기 (Shell & Tube), 배관 (Piping), 저장탱크 (Storage Tank, 상압), 구형탱크 (Sphere, 가압저장), 응축기 (Overhead Condenser), 공랭식 열교환기 (Air Cooler / REAC)
- **다루는 손상형태** : 전면 감육 (Uniform Thinning), 국부 감육 (Local Thinning), 공식 (Pitting), 균열 (Crack), 블리스터 / 부풀음, 벌징 / 팽창 / 변형, 변형 / 처짐 / 뒤틀림, 파열 / 파단 (Fishmouth)
- **대표 조항**
    - `Part 3` **취성파괴** — MAT 평가, 저온 취성파괴 회피.
    - `Part 4` **전면 감육** — 균일 감육의 허용 여부·잔여수명.
    - `Part 5` **국부 감육** — 국부 두께감소(LTA)의 평가.
    - `Part 6` **공식** — 공식 손상의 평가.
    - `Part 7` **블리스터·HIC/SOHIC** — 수소 유기 손상의 평가.
    - `Part 8` **용접 부정합·변형** — misalignment, 쉘 변형.
    - `Part 9` **균열형 결함** — 균열의 허용 여부(FAD) 평가.
    - `Part 10` **크리프** — 고온 크리프 손상 평가.
    - `Part 11` **화재 손상** — 화재 노출 설비 평가.
    - `Part 12` **덴트·거우지** — 기계적 함몰·홈.
    - `Part 13` **라미네이션** — 층상 결함.
    - `Part 14` **피로** — 반복하중 손상 평가.
- **NCR 인용 방법** : t최소 미달·균열 발견 시 [대책]의 핵심. 손상 형태에 맞는 Part 를 지정해 '계속 사용 가부를 FFS Level n 으로 평가' 로 쓴다.
- **관련 손상기구** : 4.2.7, 5.1.2.3, 4.2.8
- 출처 : https://blog.ansi.org/ansi/fitness-for-service-api-579-asme-ffs-1-2021/

### API-RP-583 — 보온재 하부 부식 (CUI)

- **정식명칭** : Corrosion Under Insulation and Fireproofing
- **발행** : API / —
- **적용범위** : CUI·CUF 의 설계·유지·검사·완화 실무.
- **대상설비** : 배관 (Piping), 압력용기 (Vessel), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 저장탱크 (Storage Tank, 상압), 열교환기 (Shell & Tube), 구형탱크 (Sphere, 가압저장)
- **다루는 손상형태** : 국부 감육 (Local Thinning), 공식 (Pitting), 전면 감육 (Uniform Thinning), 가지형 균열 (Branching Crack), 도장·라이닝 손상
- **대표 조항**
    - `—` **CUI 관리** — CUI 취약 온도역 설비 목록화, 보온재·재킷·도장 사양, 검사 우선순위 선정과 보온 제거 범위 결정.
- **NCR 인용 방법** : CUI(4.3.3) NCR 의 [대책] 근거 — 도장 사양 상향, 방수 재킷 보수, CUI 검사 프로그램 편입.
- **관련 손상기구** : 4.3.3, 4.5.1, 4.3.2
- 출처 : https://inspectioneering.com/tag/api+rp+583

### API-RP-584 — 건전성 운전 범위 (IOW)

- **정식명칭** : Integrity Operating Windows
- **발행** : API / —
- **적용범위** : 설비 건전성을 위협하는 공정변수의 운전 한계(IOW) 설정·감시·대응.
- **대표 조항**
    - `—` **IOW 설정** — 손상기구별 임계 공정변수(온도·유속·TAN·염화물·pH·NH4HS 농도 등)에 한계값을 정하고 이탈 시 대응 절차를 규정.
- **NCR 인용 방법** : 운전조건 이탈이 원인일 때 [대책]의 재발방지 — 해당 변수의 IOW 설정·감시.
- **관련 손상기구** : 5.1.1.7, 5.1.1.2, 5.1.1.3, 4.4.2, 5.1.3.1
- 출처 : https://inspectioneering.com/journal/2011-09-01/23/new-and-revised-api-inspection

### API-RP-585 — 설비 건전성 사고조사

- **정식명칭** : Pressure Equipment Integrity Incident Investigation
- **발행** : API / —
- **적용범위** : 압력설비 건전성 사고의 조사 절차와 근본원인 분석.
- **다루는 손상형태** : 파열 / 파단 (Fishmouth), 누설 (Leak)
- **대표 조항**
    - `—` **조사 절차** — 증거 보전, 파면·시편 분석, 근본원인 도출, 재발방지 도출.
- **NCR 인용 방법** : 누출·파열 등 중대 손상 NCR 에서 조사 절차의 근거.
- 출처 : https://inspectioneering.com/tag/api+rp+585

## 위험기반검사

### API-RP-580 — 위험기반검사(RBI) 요소

- **정식명칭** : Elements of a Risk-Based Inspection Program
- **발행** : API / —
- **적용범위** : RBI 프로그램의 구성 요소와 최소 요건(정성적 틀).
- **대표 조항**
    - `—` **RBI 요소** — 손상기구 식별 → 파손확률·결과 평가 → 위험 산정 → 검사계획.
- **NCR 인용 방법** : 검사주기 조정의 절차적 근거. API 510/570/653 이 RBI 적용을 허용한다.
- 출처 : https://inspectioneering.com/tag/api+rp+580

### API-RP-581 — 위험기반검사(RBI) 정량 기술

- **정식명칭** : Risk-Based Inspection Technology
- **발행** : API / 3rd ed.
- **적용범위** : RBI 의 정량 계산 방법론(손상계수, 파손확률, 결과 면적).
- **대표 조항**
    - `—` **정량 RBI** — 손상기구별 손상계수(DF) 산정과 검사 유효성 반영.
- **NCR 인용 방법** : 검사주기 재산정을 정량 근거로 제시할 때.
- 출처 : https://inspectioneering.com/tag/api+rp+581

## 수리 · 용접

### ASME-IX — 용접 자격 (BPVC Sec. IX)

- **정식명칭** : BPVC Section IX — Welding, Brazing, and Fusing Qualifications
- **발행** : ASME / 2023
- **적용범위** : 용접절차서(WPS)·절차자격(PQR)·용접사 자격.
- **다루는 손상형태** : 용접부·HAZ 균열
- **대표 조항**
    - `QW` **용접 자격** — WPS/PQR 요건과 용접사 기량 자격.
- **NCR 인용 방법** : 수리 용접을 지시할 때 자격 요건의 근거.
- 출처 : https://www.asme.org/codes-standards

### ASME-PCC-2 — 압력설비·배관 수리

- **정식명칭** : PCC-2 Repair of Pressure Equipment and Piping
- **발행** : ASME / 2022
- **적용범위** : 운전 중이거나 정지 중인 압력설비·배관의 수리 방법(용접/기계식/비금속).
- **대상설비** : 압력용기 (Vessel), 배관 (Piping), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 열교환기 (Shell & Tube), 저장탱크 (Storage Tank, 상압), 구형탱크 (Sphere, 가압저장)
- **다루는 손상형태** : 전면 감육 (Uniform Thinning), 국부 감육 (Local Thinning), 공식 (Pitting), 누설 (Leak), 균열 (Crack)
- **대표 조항**
    - `Art. 2.1` **삽입판 용접** — Butt-welded insert plate 수리.
    - `Art. 2.10` **용접 덧살·오버레이** — weld buildup / overlay / clad restoration — 감육부 육성 수리.
    - `Art. 3.5` **전둘레 보강 슬리브** — full encirclement steel reinforcing sleeve.
    - `Art. 4.1` **비금속 복합재 수리** — composite repair system — 임시·영구 수리.
- **NCR 인용 방법** : [대책]의 수리 공법 지정 근거. 임시조치(클램프·복합재)와 영구조치(삽입판·오버레이)를 구분해 제시한다.
- 출처 : https://www.asme.org/codes-standards/find-codes-standards/repair-of-pressure-equipment-and-piping

## 비파괴검사

### API-RP-577 — 용접 검사·야금

- **정식명칭** : Welding Processes, Inspection, and Metallurgy
- **발행** : API / —
- **적용범위** : 용접 공정·검사·야금 기초. 용접 결함 판별과 검사원 지침.
- **다루는 손상형태** : 용접부·HAZ 균열, 균열 (Crack), 경도 변화
- **대표 조항**
    - `—` **용접 결함과 검사** — 용접 결함 유형, 검사 기법 선정, 용접부 경도·PWHT 의 의미.
- **NCR 인용 방법** : 용접부 균열·경도 초과 NCR 의 기술 근거. 수리 용접 절차 요건과 함께 인용.
- **관련 손상기구** : 4.2.19, 4.2.12, 5.1.2.2, 5.1.2.4, 5.1.2.5, 4.5.3
- 출처 : https://inspectioneering.com/

### ASME-V — 비파괴검사 (BPVC Sec. V)

- **정식명칭** : BPVC Section V — Nondestructive Examination
- **발행** : ASME / 2023
- **적용범위** : UT·RT·PT·MT·ET 등 비파괴검사 방법과 절차 요건.
- **대표 조항**
    - `Art. 4` **초음파** — UT 검사 절차·교정.
    - `Art. 2` **방사선** — RT 검사 절차·상질.
    - `Art. 6/7` **PT / MT** — 침투·자분탐상 절차.
- **NCR 인용 방법** : [대책]의 추가 검사 지시에 검사 방법의 절차 근거로 인용.
- 출처 : https://www.asme.org/codes-standards

## 재질 · 부식방지

### API-RP-578 — 재질 확인 (PMI)

- **정식명칭** : Material Verification Program for New and Existing Assets
- **발행** : API / —
- **적용범위** : 신규·기존 설비의 재질 확인(PMI) 프로그램. 재질 혼입(mix-up) 방지.
- **다루는 손상형태** : 전면 감육 (Uniform Thinning), 국부 감육 (Local Thinning)
- **대표 조항**
    - `—` **PMI 대상·범위** — 합금 설비의 재질 확인 범위와 빈도. 황화부식 환경의 저실리콘 탄소강, 고온 수소 환경의 Cr-Mo 강 등 오시공이 치명적인 계통을 우선한다.
- **NCR 인용 방법** : 재질 혼입이 원인일 때 [대책]에 PMI 전수조사를 인용한다. 황화부식(4.4.2) NCR 의 단골 근거.
- **관련 손상기구** : 4.4.2, 5.1.1.5, 5.1.1.7, 5.1.3.1
- 출처 : https://inspectioneering.com/

### API-RP-941 — 고온 수소 침식 (Nelson 곡선)

- **정식명칭** : Steels for Hydrogen Service at Elevated Temperatures and Pressures
- **발행** : API / —
- **적용범위** : 고온·고압 수소 환경에서 강재의 사용 한계(Nelson 곡선).
- **대상설비** : 반응기 (Reactor), 열교환기 (Shell & Tube), 배관 (Piping), 압력용기 (Vessel), 가열로 (Fired Heater) / 가열로 튜브
- **다루는 손상형태** : 입계 균열 (Intergranular), 블리스터 / 부풀음, 파열 / 파단 (Fishmouth)
- **대표 조항**
    - `—` **Nelson 곡선** — 재질별 온도-수소분압 안전 사용 한계. C-0.5Mo 강은 곡선에서 제외되어 별도 취급한다.
- **NCR 인용 방법** : HTHA(5.1.3.1) NCR 의 핵심 근거. 운전 온도·수소분압 이력을 곡선에 대조.
- **관련 손상기구** : 5.1.3.1, 4.4.4
- 출처 : https://inspectioneering.com/

### API-RP-939C — 황화부식 손상 예방

- **정식명칭** : Guidelines for Avoiding Sulfidation (Sulfidic) Corrosion Failures in Oil Refineries
- **발행** : API / —
- **적용범위** : 정유설비 황화부식 파손 예방 지침.
- **대상설비** : 가열로 (Fired Heater) / 가열로 튜브, 배관 (Piping), 압력용기 (Vessel), 탑조 / 컬럼 (Tower, Column), 열교환기 (Shell & Tube)
- **다루는 손상형태** : 전면 감육 (Uniform Thinning)
- **대표 조항**
    - `—` **저실리콘 탄소강** — Si 0.10% 미만 탄소강은 예측보다 훨씬 빠르게 황화부식된다. PMI 로 전수 확인하고 교체 대상을 선별한다.
- **NCR 인용 방법** : 황화부식(4.4.2) NCR 에서 저Si 탄소강 혼입 여부 확인을 [대책]에 인용.
- **관련 손상기구** : 4.4.2, 5.1.1.5
- 출처 : https://inspectioneering.com/

### AMPP-SP0198 — 보온재 하부 부식 방지

- **정식명칭** : SP0198 Control of Corrosion Under Thermal Insulation and Fireproofing Materials — A Systems Approach
- **발행** : AMPP (NACE) / 2017
- **적용범위** : CUI 방지를 위한 시스템적 접근 — 부식기구, 기계설계, 보호도장, 보온재, 검사·유지.
- **대상설비** : 배관 (Piping), 압력용기 (Vessel), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 저장탱크 (Storage Tank, 상압), 열교환기 (Shell & Tube), 구형탱크 (Sphere, 가압저장)
- **다루는 손상형태** : 국부 감육 (Local Thinning), 공식 (Pitting), 도장·라이닝 손상
- **대표 조항**
    - `—` **도장 사양** — CUI 온도역별 보호도장 선정(고온용 실리콘, TSA 등)과 보온재·재킷 사양.
- **NCR 인용 방법** : CUI NCR 의 도장·보온 사양 개선 근거. API RP 583 과 함께 인용.
- **관련 손상기구** : 4.3.3, 4.5.1
- 출처 : https://store.ampp.org/sp0198-2017-sg-control-of-corrosion-under-thermal-insulation-and-fireproofing-materials-a-systems-approach-

### NACE-MR0175 — 사워 서비스 재질 요건

- **정식명칭** : NACE MR0175 / ISO 15156 — Materials for use in H2S-containing environments
- **발행** : AMPP / ISO / ISO 15156 (최신판 확인 필요)
- **적용범위** : H2S 함유 환경에서 SSC·HIC 를 피하기 위한 재질 선정·경도 한계.
- **대상설비** : 압력용기 (Vessel), 배관 (Piping), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 열교환기 (Shell & Tube)
- **다루는 손상형태** : 균열 (Crack), 용접부·HAZ 균열, 블리스터 / 부풀음, 경도 변화
- **대표 조항**
    - `—` **경도 한계** — 사워 환경 탄소강·저합금강의 경도를 제한(통상 HRC 22 / 237HB 이하). 용접부·HAZ 포함.
- **NCR 인용 방법** : 습성 H2S 손상(5.1.2.3)·수소응력균열(5.1.2.4) NCR 에서 용접부 경도 관리와 PWHT 요구의 근거.
- **관련 손상기구** : 5.1.2.3, 5.1.2.4, 4.5.6
- 출처 : https://www.ampp.org/

### NACE-SP0472 — 탄소강 용접부 사워 균열 방지

- **정식명칭** : SP0472 Methods and Controls to Prevent In-Service Environmental Cracking of Carbon Steel Weldments in Corrosive Petroleum Refining Environments
- **발행** : AMPP (NACE) / —
- **적용범위** : 정유 부식환경에서 탄소강 용접부의 환경균열 방지 — 경도 관리, PWHT.
- **대상설비** : 압력용기 (Vessel), 배관 (Piping), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 열교환기 (Shell & Tube)
- **다루는 손상형태** : 용접부·HAZ 균열, 입계 균열 (Intergranular)
- **대표 조항**
    - `—` **용접부 경도·PWHT** — 환경균열 감수성 서비스에서 탄소강 용접부 경도 상한과 응력제거 열처리 요건.
- **NCR 인용 방법** : 아민 SCC(5.1.2.2)·탄산염 SCC(5.1.2.5)·가성 SCC(4.5.3) NCR 의 [대책] — PWHT 미실시 용접부 조사와 응력제거 시행 근거.
- **관련 손상기구** : 5.1.2.2, 5.1.2.5, 4.5.3, 5.1.2.3
- 출처 : https://www.ampp.org/

## 설계 (최소두께 근거)

### ASME-VIII-1 — 압력용기 설계 (BPVC Sec. VIII Div.1)

- **정식명칭** : BPVC Section VIII Division 1 — Rules for Construction of Pressure Vessels
- **발행** : ASME / 2023
- **적용범위** : 압력용기 설계·제작·검사 규정. 최소요구두께 산정의 원전거.
- **대상설비** : 압력용기 (Vessel), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 반응기 (Reactor), 열교환기 (Shell & Tube), 구형탱크 (Sphere, 가압저장), 응축기 (Overhead Condenser)
- **다루는 손상형태** : 전면 감육 (Uniform Thinning), 국부 감육 (Local Thinning)
- **대표 조항**
    - `UG-27` **쉘 두께 계산** — 내압을 받는 원통·구형 쉘의 최소요구두께 산정식.
    - `UG-99/100` **압력시험** — 수압·기압 시험 요건.
- **NCR 인용 방법** : t최소의 산출 근거. [문제점]에서 측정두께를 t최소와 비교할 때 인용.
- 출처 : https://www.asme.org/codes-standards

### ASME-B31.3 — 공정 배관 (B31.3)

- **정식명칭** : Process Piping
- **발행** : ASME / 2022
- **적용범위** : 공정배관의 설계·재료·제작·검사·시험.
- **대상설비** : 배관 (Piping), 계장 튜빙 / 소구경 배관, 밸브 / 제어밸브 / 안전밸브
- **다루는 손상형태** : 전면 감육 (Uniform Thinning), 국부 감육 (Local Thinning)
- **대표 조항**
    - `§304` **압력설계** — 직관·엘보·분기의 최소요구두께 산정.
    - `§341` **검사·시험** — 제작 후 검사 및 압력시험 요건.
- **NCR 인용 방법** : 배관 t최소의 산출 근거. 수리 후 재시험 요건.
- 출처 : https://www.asme.org/codes-standards

### ASME-B31.1 — 동력 배관 (B31.1)

- **정식명칭** : Power Piping
- **발행** : ASME / 2022
- **적용범위** : 보일러 외부 배관 등 동력계통 배관.
- **대상설비** : 배관 (Piping), 보일러 / 폐열회수보일러 (WHB, HRSG)
- **다루는 손상형태** : 전면 감육 (Uniform Thinning)
- **대표 조항**
    - `§104` **압력설계** — 최소요구두께 산정.
- **NCR 인용 방법** : 스팀·보일러 계통 배관 t최소 근거.
- **관련 손상기구** : 4.3.5, 4.3.6
- 출처 : https://www.asme.org/codes-standards

## 국내 법규

### KR-고압가스 — 고압가스 안전관리법

- **정식명칭** : High-Pressure Gas Safety Control Act
- **발행** : 산업통상자원부 / 한국가스안전공사 / 현행
- **적용범위** : 고압가스 제조·저장·사용 시설의 허가·검사. 정기검사 및 정밀안전검진 의무.
- **대상설비** : 압력용기 (Vessel), 구형탱크 (Sphere, 가압저장), 드럼 (Drum, Separator, KO Drum), 탑조 / 컬럼 (Tower, Column), 배관 (Piping), 저장탱크 (Storage Tank, 상압), 반응기 (Reactor)
- **대표 조항**
    - `정기검사` **법정 정기검사** — 고압가스 시설은 법에서 정한 주기로 정기검사를 받는다.
    - `정밀안전검진` **노후시설 정밀안전검진** — 완성검사증명서를 받은 날부터 15년이 지난 노후시설 중 산업통상자원부령이 정하는 종류·규모의 시설이 대상.
- **NCR 인용 방법** : 법정검사 대상 설비의 NCR 이면 [대책]에 차기 법정검사 반영을 명시한다. 조치 시한이 법정검사 일정에 구속되는지 확인할 것.
- 출처 : https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%EA%B3%A0%EC%95%95%EA%B0%80%EC%8A%A4%EC%95%88%EC%A0%84%EA%B4%80%EB%A6%AC%EB%B2%95

### KR-KGS — KGS 코드 (가스 상세기준)

- **정식명칭** : KGS Code
- **발행** : 한국가스안전공사 / 현행
- **적용범위** : 가스 관계 법령의 시설·기술·검사 기술기준을 코드화한 상세기준.
- **대상설비** : 압력용기 (Vessel), 구형탱크 (Sphere, 가압저장), 배관 (Piping), 저장탱크 (Storage Tank, 상압), 드럼 (Drum, Separator, KO Drum)
- **대표 조항**
    - `—` **상세기준** — 가스기술기준위원회 심의·산업통상자원부 승인 기술기준.
- **NCR 인용 방법** : 고압가스 설비 NCR 의 국내 기술기준 근거.
- 출처 : https://www.data.go.kr/data/15064125/fileData.do

### KR-산안법-PSM — 산업안전보건법 공정안전보고서 (PSM)

- **정식명칭** : Process Safety Management (Korea OSH Act)
- **발행** : 고용노동부 / 안전보건공단 / 현행
- **적용범위** : 유해·위험물질 규정량 이상 취급 사업장의 중대산업사고 예방 제도. 공정안전자료·위험성평가·안전운전계획·비상조치계획으로 구성.
- **대표 조항**
    - `안전운전계획` **설비 자체검사·정비** — 설비의 자체검사 계획과 정비 절차가 안전운전계획에 포함된다.
    - `변경관리` **MOC** — 재질·운전조건·설계 변경은 변경관리 절차를 거친다.
- **NCR 인용 방법** : 재질 변경·운전조건 변경을 대책으로 제시하면 **반드시 MOC 를 거쳐야** 한다. [대책]에 변경관리 절차 이행을 명시.
- 출처 : https://www.law.go.kr/admRulLsInfoP.do?admRulSeq=2100000090715

---

## 손상 형태 → API 579 평가 Part

| 손상 형태 | 평가 Part |
|---|---|
| 취화 / 인성저하 (육안 무변화) | Part 3 (취성파괴) |
| 전면 감육 (Uniform Thinning) | Part 4 (전면 감육) |
| 국부 감육 (Local Thinning) | Part 5 (국부 감육) |
| 홈 부식 (Grooving / Channeling) | Part 5 (국부 감육) |
| 침식 패턴 (말굽·물결·유선형) | Part 5 (국부 감육) |
| 공식 (Pitting) | Part 6 (공식) |
| 블리스터 / 부풀음 | Part 7 (블리스터 · HIC/SOHIC) |
| 벌징 / 팽창 / 변형 | Part 8 (변형) |
| 변형 / 처짐 / 뒤틀림 | Part 8 (변형) |
| 균열 (Crack) | Part 9 (균열형 결함) |
| 가지형 균열 (Branching Crack) | Part 9 (균열형 결함) |
| 입계 균열 (Intergranular) | Part 9 (균열형 결함) |
| 입내 균열 (Transgranular) | Part 9 (균열형 결함) |
| 용접부·HAZ 균열 | Part 9 (균열형 결함) |
| 파열 / 파단 (Fishmouth) | Part 9 (균열형 결함) |

## 설비 → 지배 검사 코드

| 설비 | 지배 코드 |
|---|---|
| 압력용기 (Vessel) | API-510 압력용기 검사 코드 |
| 드럼 (Drum, Separator, KO Drum) | API-510 압력용기 검사 코드 |
| 탑조 / 컬럼 (Tower, Column) | API-510 압력용기 검사 코드 |
| 반응기 (Reactor) | API-510 압력용기 검사 코드 |
| 열교환기 (Shell & Tube) | API-510 압력용기 검사 코드 |
| 응축기 (Overhead Condenser) | API-510 압력용기 검사 코드 |
| 구형탱크 (Sphere, 가압저장) | API-510 압력용기 검사 코드 |
| 공랭식 열교환기 (Air Cooler / REAC) | API-510 압력용기 검사 코드 |
| 배관 (Piping) | API-570 배관 검사 코드 |
| 지중배관 (Underground Piping) | API-570 배관 검사 코드 |
| 계장 튜빙 / 소구경 배관 | API-570 배관 검사 코드 |
| 밸브 / 제어밸브 / 안전밸브 | API-570 배관 검사 코드 |
| 저장탱크 (Storage Tank, 상압) | API-653 상압 저장탱크 검사 코드 |
| 가열로 (Fired Heater) / 가열로 튜브 | API-RP-573 가열로·보일러 검사 |
| 보일러 / 폐열회수보일러 (WHB, HRSG) | API-RP-573 가열로·보일러 검사 |
| 스택 / 덕트 / 배기계통 | API-RP-573 가열로·보일러 검사 |
