# 보수작업 요청서[임시조치]

1. Plant/Unit: NCC팀 / WAO Area
2. Line No.: 2"LC-AA5-H Line (P&ID상 미표기)
3. Inspection Date: 2026.08.30
4. Inspector: 곽승현, 배종욱
TITLE: NCC팀 / WAO Area E1-EA804N 누설 문제점

[개요]
□ NCC팀 / WAO Area E1-EA804N 에서 누설이 확인되어 보수작업을 하고자 함.

[Design Data]
□ 적용법규: 해당없음
□ Line No.: 2"LC-AA5-H Line (P&ID상 미표기)
□ 운전조건 온도 / 압력 / Fluid: 103 °C / 0.5 ㎏/㎠g / Lower Pressure Condensate Service
□ 재질 Spec.: A106 GR.B, SMLS, 2" x SCH.40 (3.91t)
□ 격리가능 여부: 운전 중 격리 불가능

[설비이력]
□ 2025.09 동일 라인 Elbow 부위 CSNRI 복합재 Wrapping 임시조치 시행

[문제점]
□ NCC팀 / WAO Area E1-EA804N 누설 문제점
- 2" LC Line Branch Joint 하부 6시 방향에서 약 3mm 수준의 관통 발생하여 응축수 Leak 되고 있는 상태
- 보온 해체 후 수평 구간 및 Elbow 하부 육안검사 결과 외부부식없이 양호한 상태
- RT 검사 결과 관통부 주변 공칭두께 3.91mm 대비 최소 1.2mm 수준으로 감육 확인
- 측정: 공칭두께 3.91mm / 최소 잔여두께 1.2mm / 결함 길이 120mm

[추정원인]
□ **(작성자 확정 필요)** 아래는 API 571 대조 결과 후보입니다. 근거를 확인해 하나로 확정하고, 나머지는 배제 사유를 남기십시오.

  1순위 `4.3.6` **이산화탄소 부식** (75.5점, 신뢰도 높음)
     - CO2가 물에 녹아 생긴 탄산이 탄소강을 부식시키는 현상. 복수 배관 하부의 홈(grooving) 부식이 특징적.
     - 근거: [재질 +18] 재질 일치: 탄소강 (Carbon Steel)
     - 근거: [온도 +18] 온도 103℃ 가 발생 구간 149℃ 이하 에 해당
     - 근거: [유체 +26] 환경 일치: 증기 / 복수 (Condensate)
     - 근거: [설비 +10] 대표 발생 설비: 배관 (Piping)
     - 감별 필요: 4.3.5, 5.1.1.12

  2순위 `4.3.5` **보일러수 / 복수 부식** (59.0점, 신뢰도 보통)
     - 보일러 급수·보일러수·복수 계통에서 용존산소, pH 관리 불량으로 발생하는 부식. 산소 공식이 대표적.
     - 근거: [재질 +18] 재질 일치: 탄소강 (Carbon Steel)
     - 근거: [온도 0] 온도 조건 없는 손상기구 — 온도로는 좁혀지지 않음
     - 근거: [유체 +26] 환경 일치: 증기 / 복수 (Condensate)
     - 근거: [설비 +10] 대표 발생 설비: 배관 (Piping)
     - 감별 필요: 4.3.6, 4.3.10, 4.2.11

  3순위 `4.5.2` **부식 피로** (41.2점, 신뢰도 보통)
     - 부식 환경에서 반복응력을 받아, 공기 중보다 훨씬 낮은 응력·적은 사이클에서 균열이 발생하는 현상.
     - 근거: [재질 +7] 전 재질 대상 손상기구
     - 근거: [온도 0] 온도 조건 없는 손상기구 — 온도로는 좁혀지지 않음
     - 근거: [유체 +26] 환경 일치: 증기 / 복수 (Condensate)
     - 근거: [설비 +10] 대표 발생 설비: 배관 (Piping)
     - 감별 필요: 4.2.16, 4.2.9, 4.5.1

  4순위 `4.2.12` **이종금속 용접부 균열 (DMW)** (38.6점, 신뢰도 낮음 (참고))
     - 열팽창계수가 크게 다른 이종금속 용접부(탄소강/저합금강 ↔ 오스테나이트계)에서 계면 응력과 탄소 이동으로 균열이 발생하는 현상.
     - 근거: [재질 +18] 재질 일치: 탄소강 (Carbon Steel)
     - 근거: [온도 0] 온도 조건이 정량화되지 않음 (조건부) — 온도로는 좁혀지지 않음
     - 근거: [유체 +12] 환경 무관 (기계적·열적 요인) — 유체로는 배제되지 않음
     - 근거: [설비 +10] 대표 발생 설비: 배관 (Piping)
     - 감별 필요: 4.2.9, 4.2.19, 4.2.8


[대책]
□ 1순위 후보(`4.3.6` 이산화탄소 부식) 기준 검토 항목
- 응축수 pH·CO2·용존산소 분석으로 기구 확정
- 중화아민 주입·탈기 등 수질 관리로 계통 전체 대응
- 배관 하부(6시 방향) 연속 감육 여부를 RT 프로파일로 확인

□ 근거
- API 570 7.1 Corrosion Rate Determination / 7.3 Retirement Thickness Determination
  · 잔여두께만 적는 것으로는 부족하고, 부식률과 폐기두께로 잔여수명을 산출해 다음 검사·교체 시점을 정해야 한다.
- API 570 5.5 Thickness Measurement Locations / 5.6 Thickness Measurement Methods
  · 두께측정 위치(TML)를 지정·기록해야 다음 검사와 비교할 수 있다. '최소 ○mm'만 적으면 추세를 못 만든다.
- API 570 6.3 Inspection Intervals / Table 6-1 Recommended Maximum Inspection Intervals
  · 손상 확인 후 다음 검사 주기를 조정해야 한다. NCR에 차기 검사 시점이 없으면 관리 고리가 끊긴다.

□ 보수 후 시험: ASME PCC-2 Part 5, Article 5.1 Pressure and Tightness Testing of Piping and Equipment / Article 5.2 NDE in Lieu of Pressure Testing
  · 보수 후 시험은 압력시험 또는 이를 대체하는 NDE 중 하나를 근거와 함께 선택해야 한다. NCR 조치결과에 시험 방법·결과를 남긴다.
□ 차기 검사: API 570 6.3 Inspection Intervals / Table 6-1 Recommended Maximum Inspection Intervals — 손상 확인 후 주기 조정 필요

[임시조치결과]
□

---

## 작성 점검 (초안 단계 확인 항목)

기본 항목은 모두 채워져 있습니다.

### 임시조치 문서 필수 항목

- [ ] 영구보수 시점(차기 정수 등)을 명시
      근거: API 570 3.45 temporary repairs
- [ ] 임시보수 설계 근거(누가 설계했는지, 설계 조건)
      근거: API 570 8.1.4 Nonwelding Repairs (On-Stream)
- [ ] 임시보수 이력을 도면·설비이력에 등재
      근거: API 570 5장 (External inspection 서술)
- [ ] 적용 Article 명시 (고위험 4.1 / 저위험 4.2)
      근거: ASME PCC-2 Part 4, Article 4.1 / 4.2
- [ ] 설계수명(repair life) 산정 결과
      근거: ASME PCC-2 Article 4.1, 1.4 Repair Life
- [ ] 모재 결함평가 (B31G / API 579 / BS 7910) — 'shall'
      근거: ASME PCC-2 Article 4.1, 1.5 Defect Assessment
- [ ] 제품 자격시험·시공절차 준수 확인
      근거: ASME PCC-2 Article 4.1, 2.2 Qualification / 2.3 Installation
- [ ] 보수 두께·축방향 길이 산정 근거 (결함길이+겹침+테이퍼)
      근거: ASME PCC-2 Article 4.1, 3.3~3.4 (Required Data / Design Methodology), 3.4.11 Design Output

### 권장 검사

- 초음파 두께측정 (UT-T), 육안검사 (VT), 방사선투과 (RT / Profile RT), 공정·수질 분석 (pH, Cl, TAN, H2S 등)

### 보완 관점

- **재발 관점** — 같은 부위가 다시 손상됐다면 원인이 확정되지 않았을 가능성이 크다. 이전 조치가 임시보수였는지, 원인 판정이 무엇이었는지 확인해 같은 조치를 반복하지 않도록 한다.
- **계통 관점** — 응축수·증기 계통은 같은 손상이 여러 배관에서 반복되는 경향이 있다. 이 건만 보수하기보다 수질(pH·CO2·용존산소)과 트랩 작동을 한 번 확인해 계통 차원의 원인을 배제할지 결정하는 것이 효율적이다.
- **잔여수명 관점** — 잔여두께만 기록하면 다음 검사 시점을 정할 수 없다. 부식률과 폐기두께로 잔여수명을 산출해 차기 검사·교체 시점까지 함께 남기는 것이 좋다. (API 570 7.1 Corrosion Rate Determination / 7.3 Retirement Thickness Determination)

---

> 이 문서는 초안입니다. 추정원인과 대책은 **후보와 근거**이며 확정이 아닙니다. 검사원·재료기술자가 현장 조건으로 확정하십시오.
> 생성: 2026-08-30 · API 571 손상기구 66종 대조 · 인용 근거는 사내 `01 기술자료` 실물 확인분