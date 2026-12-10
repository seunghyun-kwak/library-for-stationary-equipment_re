# 증상(손상 형상)별 손상기구 색인

검사 소견에 기록된 **눈에 보이는 현상**에서 출발해 후보 손상기구를 좁히는 표.
형상만으로는 확정할 수 없으므로, 후보를 추린 뒤 반드시 **재질 · 온도 · 유체**로 교차 검증한다.

## 전면 감육 (Uniform Thinning)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.3.2 | **대기 부식** | CS, CMo, LAS, AL | AIR_ATM | 120℃ 이하 |
| 4.3.4 | **냉각수 부식** | CS, SS300, SS400, CU | COOLING_WATER | 조건부 |
| 4.3.5 | **보일러수 / 복수 부식** | CS, CMo, LAS, SS300 | BOILER_WATER, STEAM, CO2 | 온도 무관 |
| 4.3.6 | **이산화탄소 부식** | CS, CMo, LAS | CO2, STEAM, BOILER_WATER | 149℃ 이하 |
| 4.3.7 | **연소가스 이슬점 부식** | CS, CMo, LAS, SS300 | FLUE_GAS | 140℃ 이하 |
| 4.3.11 | **탈합금** | CU, A400, CI | COOLING_WATER, BOILER_WATER, CHLORIDE | 온도 무관 |
| 4.3.12 | **흑연화 부식** | CI | COOLING_WATER, SOIL, BOILER_WATER, CHLORIDE | 온도 무관 |
| 4.4.1 | **산화** | CS, CMo, LAS, SS300 | AIR_ATM, FLUE_GAS | 538℃ 이상 |
| 4.4.2 | **황화 부식** | CS, CMo, LAS, SS300 | SULFUR_HT, SOUR_HC | 260℃ 이상 |
| 4.4.4 | **탈탄** | CS, CMo, LAS | H2 | 조건부 |
| 4.4.6 | **연료회 부식** | CS, CMo, LAS, SS300 | FUEL_ASH | 371℃ 이상 |
| 5.1.1.1 | **아민 부식** | CS | AMINE | 조건부 |
| 5.1.1.2 | **황화수소암모늄 부식 (NH4HS)** | CS, SS300, DSS, AL | NH4HS | 49~66℃ |
| 5.1.1.4 | **염산 부식** | CS, CMo, LAS, SS300 | HCL | 조건부 |
| 5.1.1.5 | **고온 H2/H2S 부식** | CS, CMo, LAS, SS400 | H2S_HT, H2 | 260℃ 이상 |
| 5.1.1.6 | **불산 부식** | CS, CMo, CU, A400 | HF | 조건부 |
| 5.1.1.8 | **페놀 부식** | CS, SS300, NI | PHENOL | 온도 무관 |
| 5.1.1.9 | **인산 부식** | CS, SS300, NI | H3PO4 | 온도 무관 |
| 5.1.1.10 | **산성 사워워터 부식** | CS | SOUR_WATER | 온도 무관 |
| 5.1.1.11 | **황산 부식** | CS, SS300, NI, CI | H2SO4 | 온도 무관 |
| 5.1.1.12 | **유기산 부식** | CS | ORGANIC_ACID | 조건부 |
| 5.1.3.1 | **고온 수소침식 (HTHA)** | CS, CMo, LAS | H2 | 204℃ 이상 |

## 국부 감육 (Local Thinning)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.8 | **크리프 / 응력파단** | ALL | 환경 무관 | 370℃ 이상 |
| 4.2.10 | **단기 과열 - 응력파단** | ALL | 환경 무관 | 조건부 |
| 4.2.14 | **침식 / 침식-부식** | ALL, REF | 환경 무관 | 온도 무관 |
| 4.2.15 | **캐비테이션** | CU, CI, CS, CMo | 환경 무관 | 온도 무관 |
| 4.2.20 | **산소 분위기 발화·연소** | CS, CMo, LAS, SS300 | OXYGEN | 온도 무관 |
| 4.3.1 | **갈바닉 부식** | ALL | COOLING_WATER, CHLORIDE, SOIL, BOILER_WATER, AIR_ATM | 온도 무관 |
| 4.3.2 | **대기 부식** | CS, CMo, LAS, AL | AIR_ATM | 120℃ 이하 |
| 4.3.3 | **보온재 하부 부식 (CUI)** | CS, CMo, LAS, SS300 | AIR_ATM | -12~175℃ |
| 4.3.4 | **냉각수 부식** | CS, SS300, SS400, CU | COOLING_WATER | 조건부 |
| 4.3.7 | **연소가스 이슬점 부식** | CS, CMo, LAS, SS300 | FLUE_GAS | 140℃ 이하 |
| 4.3.8 | **미생물 부식 (MIC)** | CS, CMo, LAS, SS300 | COOLING_WATER, SOIL, BOILER_WATER | 110℃ 이하 |
| 4.3.9 | **토양 부식** | CS, CI | SOIL | 온도 무관 |
| 4.3.10 | **가성 부식 (농축)** | CS, CMo, LAS, SS300 | CAUSTIC, BOILER_WATER | 조건부 |
| 4.3.11 | **탈합금** | CU, A400, CI | COOLING_WATER, BOILER_WATER, CHLORIDE | 온도 무관 |
| 4.4.2 | **황화 부식** | CS, CMo, LAS, SS300 | SULFUR_HT, SOUR_HC | 260℃ 이상 |
| 4.4.5 | **메탈 더스팅** | LAS, SS300, NI, HKHP | CARBURIZING | 480~815℃ |
| 4.4.6 | **연료회 부식** | CS, CMo, LAS, SS300 | FUEL_ASH | 371℃ 이상 |
| 5.1.1.1 | **아민 부식** | CS | AMINE | 조건부 |
| 5.1.1.2 | **황화수소암모늄 부식 (NH4HS)** | CS, SS300, DSS, AL | NH4HS | 49~66℃ |
| 5.1.1.3 | **염화암모늄 부식 (NH4Cl)** | CS, CMo, LAS, SS300 | NH4CL | 조건부 |
| 5.1.1.4 | **염산 부식** | CS, CMo, LAS, SS300 | HCL | 조건부 |
| 5.1.1.5 | **고온 H2/H2S 부식** | CS, CMo, LAS, SS400 | H2S_HT, H2 | 260℃ 이상 |
| 5.1.1.6 | **불산 부식** | CS, CMo, CU, A400 | HF | 조건부 |
| 5.1.1.7 | **나프텐산 부식 (NAC)** | CS, CMo, LAS, SS300 | NAPHTHENIC | 220~427℃ |
| 5.1.1.8 | **페놀 부식** | CS, SS300, NI | PHENOL | 온도 무관 |
| 5.1.1.9 | **인산 부식** | CS, SS300, NI | H3PO4 | 온도 무관 |
| 5.1.1.10 | **산성 사워워터 부식** | CS | SOUR_WATER | 온도 무관 |
| 5.1.1.11 | **황산 부식** | CS, SS300, NI, CI | H2SO4 | 온도 무관 |
| 5.1.1.12 | **유기산 부식** | CS | ORGANIC_ACID | 조건부 |

## 공식 (Pitting)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.15 | **캐비테이션** | CU, CI, CS, CMo | 환경 무관 | 온도 무관 |
| 4.3.1 | **갈바닉 부식** | ALL | COOLING_WATER, CHLORIDE, SOIL, BOILER_WATER, AIR_ATM | 온도 무관 |
| 4.3.2 | **대기 부식** | CS, CMo, LAS, AL | AIR_ATM | 120℃ 이하 |
| 4.3.3 | **보온재 하부 부식 (CUI)** | CS, CMo, LAS, SS300 | AIR_ATM | -12~175℃ |
| 4.3.4 | **냉각수 부식** | CS, SS300, SS400, CU | COOLING_WATER | 조건부 |
| 4.3.5 | **보일러수 / 복수 부식** | CS, CMo, LAS, SS300 | BOILER_WATER, STEAM, CO2 | 온도 무관 |
| 4.3.6 | **이산화탄소 부식** | CS, CMo, LAS | CO2, STEAM, BOILER_WATER | 149℃ 이하 |
| 4.3.7 | **연소가스 이슬점 부식** | CS, CMo, LAS, SS300 | FLUE_GAS | 140℃ 이하 |
| 4.3.8 | **미생물 부식 (MIC)** | CS, CMo, LAS, SS300 | COOLING_WATER, SOIL, BOILER_WATER | 110℃ 이하 |
| 4.3.9 | **토양 부식** | CS, CI | SOIL | 온도 무관 |
| 4.4.5 | **메탈 더스팅** | LAS, SS300, NI, HKHP | CARBURIZING | 480~815℃ |
| 4.5.2 | **부식 피로** | ALL | BOILER_WATER, COOLING_WATER, STEAM | 온도 무관 |
| 5.1.1.3 | **염화암모늄 부식 (NH4Cl)** | CS, CMo, LAS, SS300 | NH4CL | 조건부 |
| 5.1.1.4 | **염산 부식** | CS, CMo, LAS, SS300 | HCL | 조건부 |
| 5.1.1.6 | **불산 부식** | CS, CMo, CU, A400 | HF | 조건부 |
| 5.1.1.9 | **인산 부식** | CS, SS300, NI | H3PO4 | 온도 무관 |
| 5.1.1.10 | **산성 사워워터 부식** | CS | SOUR_WATER | 온도 무관 |
| 5.1.1.12 | **유기산 부식** | CS | ORGANIC_ACID | 조건부 |

## 홈 부식 (Grooving / Channeling)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.14 | **침식 / 침식-부식** | ALL, REF | 환경 무관 | 온도 무관 |
| 4.3.1 | **갈바닉 부식** | ALL | COOLING_WATER, CHLORIDE, SOIL, BOILER_WATER, AIR_ATM | 온도 무관 |
| 4.3.5 | **보일러수 / 복수 부식** | CS, CMo, LAS, SS300 | BOILER_WATER, STEAM, CO2 | 온도 무관 |
| 4.3.6 | **이산화탄소 부식** | CS, CMo, LAS | CO2, STEAM, BOILER_WATER | 149℃ 이하 |
| 4.3.10 | **가성 부식 (농축)** | CS, CMo, LAS, SS300 | CAUSTIC, BOILER_WATER | 조건부 |
| 5.1.1.1 | **아민 부식** | CS | AMINE | 조건부 |
| 5.1.1.7 | **나프텐산 부식 (NAC)** | CS, CMo, LAS, SS300 | NAPHTHENIC | 220~427℃ |
| 5.1.1.11 | **황산 부식** | CS, SS300, NI, CI | H2SO4 | 온도 무관 |

## 균열 (Crack)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.1 | **흑연화** | CS, CMo | 환경 무관 | 427~593℃ |
| 4.2.4 | **변형시효** | CS, CMo | 환경 무관 | 온도 무관 |
| 4.2.5 | **885°F(475℃) 취화** | SS400, DSS | 환경 무관 | 316~540℃ |
| 4.2.6 | **시그마상 취화** | SS300, SS400, DSS, HKHP | 환경 무관 | 540~950℃ |
| 4.2.8 | **크리프 / 응력파단** | ALL | 환경 무관 | 370℃ 이상 |
| 4.2.9 | **열피로** | ALL | STEAM | 온도 무관 |
| 4.2.12 | **이종금속 용접부 균열 (DMW)** | CS, CMo, LAS, SS300 | 환경 무관 | 조건부 |
| 4.2.13 | **열충격** | ALL | STEAM | 온도 무관 |
| 4.2.16 | **기계적 피로** | ALL | 환경 무관 | 온도 무관 |
| 4.2.17 | **진동 유발 피로** | ALL | 환경 무관 | 온도 무관 |
| 4.2.18 | **내화물 열화** | REF | 환경 무관 | 온도 무관 |
| 4.3.3 | **보온재 하부 부식 (CUI)** | CS, CMo, LAS, SS300 | AIR_ATM | -12~175℃ |
| 4.4.3 | **침탄** | CS, CMo, LAS, SS300 | CARBURIZING | 593℃ 이상 |
| 4.4.7 | **질화** | CS, CMo, LAS, SS300 | NITRIDING | 315℃ 이상 |
| 4.5.1 | **염화물 응력부식균열** | SS300, DSS, NI | CHLORIDE, COOLING_WATER, STEAM | 60℃ 이상 |
| 4.5.2 | **부식 피로** | ALL | BOILER_WATER, COOLING_WATER, STEAM | 온도 무관 |
| 4.5.3 | **가성 응력부식균열 (가성취화)** | CS, CMo, LAS, SS300 | CAUSTIC | 46℃ 이상 |
| 4.5.4 | **암모니아 응력부식균열** | CU, CS | AMMONIA | 온도 무관 |
| 4.5.5 | **액체금속 취화 (LME)** | SS300, CS, CMo, LAS | MOLTEN_METAL | 조건부 |
| 4.5.6 | **수소 취화 (HE)** | CS, CMo, LAS, SS400 | WET_H2S, HF, H2 | 150℃ 이하 |
| 4.5.7 | **에탄올 응력부식균열** | CS | ETHANOL | 온도 무관 |
| 4.5.8 | **황산염 응력부식균열** | CU | SULFATE | 온도 무관 |
| 5.1.2.1 | **폴리티온산 응력부식균열** | SS300, NI | POLYTHIONIC, SULFUR_HT | 조건부 |
| 5.1.2.2 | **아민 응력부식균열** | CS, CMo, LAS | AMINE | 조건부 |
| 5.1.2.3 | **습성 H2S 손상 (블리스터/HIC/SOHIC/SSC)** | CS, CMo, LAS | WET_H2S, SOUR_WATER, NH4HS | 150℃ 이하 |
| 5.1.2.4 | **HF 수소응력균열** | CS, CMo, LAS | HF | 온도 무관 |
| 5.1.2.5 | **탄산염 응력부식균열 (ACSCC)** | CS, CMo, LAS | CARBONATE, SOUR_WATER, WET_H2S | 조건부 |
| 5.1.3.1 | **고온 수소침식 (HTHA)** | CS, CMo, LAS | H2 | 204℃ 이상 |
| 5.1.3.2 | **티타늄 수소화물** | TI | SOUR_WATER, H2, AMINE | 74℃ 이상 |

## 가지형 균열 (Branching Crack)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.5.1 | **염화물 응력부식균열** | SS300, DSS, NI | CHLORIDE, COOLING_WATER, STEAM | 60℃ 이상 |
| 4.5.3 | **가성 응력부식균열 (가성취화)** | CS, CMo, LAS, SS300 | CAUSTIC | 46℃ 이상 |
| 5.1.2.5 | **탄산염 응력부식균열 (ACSCC)** | CS, CMo, LAS | CARBONATE, SOUR_WATER, WET_H2S | 조건부 |

## 입계 균열 (Intergranular)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.3 | **템퍼 취화** | LAS | 환경 무관 | 343~575℃ |
| 4.2.8 | **크리프 / 응력파단** | ALL | 환경 무관 | 370℃ 이상 |
| 4.2.19 | **재열 균열** | LAS, SS300, NI | 환경 무관 | 조건부 |
| 4.5.4 | **암모니아 응력부식균열** | CU, CS | AMMONIA | 온도 무관 |
| 4.5.5 | **액체금속 취화 (LME)** | SS300, CS, CMo, LAS | MOLTEN_METAL | 조건부 |
| 4.5.8 | **황산염 응력부식균열** | CU | SULFATE | 온도 무관 |
| 5.1.2.1 | **폴리티온산 응력부식균열** | SS300, NI | POLYTHIONIC, SULFUR_HT | 조건부 |
| 5.1.2.2 | **아민 응력부식균열** | CS, CMo, LAS | AMINE | 조건부 |
| 5.1.3.1 | **고온 수소침식 (HTHA)** | CS, CMo, LAS | H2 | 204℃ 이상 |

## 입내 균열 (Transgranular)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.5.1 | **염화물 응력부식균열** | SS300, DSS, NI | CHLORIDE, COOLING_WATER, STEAM | 60℃ 이상 |
| 4.5.2 | **부식 피로** | ALL | BOILER_WATER, COOLING_WATER, STEAM | 온도 무관 |
| 4.5.7 | **에탄올 응력부식균열** | CS | ETHANOL | 온도 무관 |

## 용접부·HAZ 균열

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.8 | **크리프 / 응력파단** | ALL | 환경 무관 | 370℃ 이상 |
| 4.2.9 | **열피로** | ALL | STEAM | 온도 무관 |
| 4.2.12 | **이종금속 용접부 균열 (DMW)** | CS, CMo, LAS, SS300 | 환경 무관 | 조건부 |
| 4.2.16 | **기계적 피로** | ALL | 환경 무관 | 온도 무관 |
| 4.2.17 | **진동 유발 피로** | ALL | 환경 무관 | 온도 무관 |
| 4.2.19 | **재열 균열** | LAS, SS300, NI | 환경 무관 | 조건부 |
| 4.5.3 | **가성 응력부식균열 (가성취화)** | CS, CMo, LAS, SS300 | CAUSTIC | 46℃ 이상 |
| 4.5.4 | **암모니아 응력부식균열** | CU, CS | AMMONIA | 온도 무관 |
| 4.5.6 | **수소 취화 (HE)** | CS, CMo, LAS, SS400 | WET_H2S, HF, H2 | 150℃ 이하 |
| 4.5.7 | **에탄올 응력부식균열** | CS | ETHANOL | 온도 무관 |
| 5.1.2.1 | **폴리티온산 응력부식균열** | SS300, NI | POLYTHIONIC, SULFUR_HT | 조건부 |
| 5.1.2.2 | **아민 응력부식균열** | CS, CMo, LAS | AMINE | 조건부 |
| 5.1.2.3 | **습성 H2S 손상 (블리스터/HIC/SOHIC/SSC)** | CS, CMo, LAS | WET_H2S, SOUR_WATER, NH4HS | 150℃ 이하 |
| 5.1.2.4 | **HF 수소응력균열** | CS, CMo, LAS | HF | 온도 무관 |
| 5.1.2.5 | **탄산염 응력부식균열 (ACSCC)** | CS, CMo, LAS | CARBONATE, SOUR_WATER, WET_H2S | 조건부 |

## 블리스터 / 부풀음

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 5.1.2.3 | **습성 H2S 손상 (블리스터/HIC/SOHIC/SSC)** | CS, CMo, LAS | WET_H2S, SOUR_WATER, NH4HS | 150℃ 이하 |
| 5.1.3.1 | **고온 수소침식 (HTHA)** | CS, CMo, LAS | H2 | 204℃ 이상 |

## 벌징 / 팽창 / 변형

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.8 | **크리프 / 응력파단** | ALL | 환경 무관 | 370℃ 이상 |
| 4.2.10 | **단기 과열 - 응력파단** | ALL | 환경 무관 | 조건부 |
| 4.2.11 | **증기막 과열** | CS, CMo, LAS | BOILER_WATER, STEAM | 조건부 |
| 5.1.2.3 | **습성 H2S 손상 (블리스터/HIC/SOHIC/SSC)** | CS, CMo, LAS | WET_H2S, SOUR_WATER, NH4HS | 150℃ 이하 |

## 파열 / 파단 (Fishmouth)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.7 | **취성파괴** | CS, CMo, LAS, SS400 | 환경 무관 | 온도 무관 |
| 4.2.8 | **크리프 / 응력파단** | ALL | 환경 무관 | 370℃ 이상 |
| 4.2.10 | **단기 과열 - 응력파단** | ALL | 환경 무관 | 조건부 |
| 4.2.11 | **증기막 과열** | CS, CMo, LAS | BOILER_WATER, STEAM | 조건부 |
| 4.2.13 | **열충격** | ALL | STEAM | 온도 무관 |
| 4.2.20 | **산소 분위기 발화·연소** | CS, CMo, LAS, SS300 | OXYGEN | 온도 무관 |

## 스케일 / 산화막 / 침적물

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.9 | **열피로** | ALL | STEAM | 온도 무관 |
| 4.2.11 | **증기막 과열** | CS, CMo, LAS | BOILER_WATER, STEAM | 조건부 |
| 4.2.20 | **산소 분위기 발화·연소** | CS, CMo, LAS, SS300 | OXYGEN | 온도 무관 |
| 4.3.2 | **대기 부식** | CS, CMo, LAS, AL | AIR_ATM | 120℃ 이하 |
| 4.3.3 | **보온재 하부 부식 (CUI)** | CS, CMo, LAS, SS300 | AIR_ATM | -12~175℃ |
| 4.3.4 | **냉각수 부식** | CS, SS300, SS400, CU | COOLING_WATER | 조건부 |
| 4.3.5 | **보일러수 / 복수 부식** | CS, CMo, LAS, SS300 | BOILER_WATER, STEAM, CO2 | 온도 무관 |
| 4.3.7 | **연소가스 이슬점 부식** | CS, CMo, LAS, SS300 | FLUE_GAS | 140℃ 이하 |
| 4.3.8 | **미생물 부식 (MIC)** | CS, CMo, LAS, SS300 | COOLING_WATER, SOIL, BOILER_WATER | 110℃ 이하 |
| 4.3.10 | **가성 부식 (농축)** | CS, CMo, LAS, SS300 | CAUSTIC, BOILER_WATER | 조건부 |
| 4.4.1 | **산화** | CS, CMo, LAS, SS300 | AIR_ATM, FLUE_GAS | 538℃ 이상 |
| 4.4.2 | **황화 부식** | CS, CMo, LAS, SS300 | SULFUR_HT, SOUR_HC | 260℃ 이상 |
| 4.4.5 | **메탈 더스팅** | LAS, SS300, NI, HKHP | CARBURIZING | 480~815℃ |
| 4.4.6 | **연료회 부식** | CS, CMo, LAS, SS300 | FUEL_ASH | 371℃ 이상 |
| 5.1.1.3 | **염화암모늄 부식 (NH4Cl)** | CS, CMo, LAS, SS300 | NH4CL | 조건부 |
| 5.1.1.5 | **고온 H2/H2S 부식** | CS, CMo, LAS, SS400 | H2S_HT, H2 | 260℃ 이상 |
| 5.1.1.6 | **불산 부식** | CS, CMo, CU, A400 | HF | 조건부 |

## 박리 / 탈락

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.18 | **내화물 열화** | REF | 환경 무관 | 온도 무관 |
| 4.4.1 | **산화** | CS, CMo, LAS, SS300 | AIR_ATM, FLUE_GAS | 538℃ 이상 |

## 침식 패턴 (말굽·물결·유선형)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.14 | **침식 / 침식-부식** | ALL, REF | 환경 무관 | 온도 무관 |
| 4.2.18 | **내화물 열화** | REF | 환경 무관 | 온도 무관 |
| 5.1.1.1 | **아민 부식** | CS | AMINE | 조건부 |
| 5.1.1.2 | **황화수소암모늄 부식 (NH4HS)** | CS, SS300, DSS, AL | NH4HS | 49~66℃ |
| 5.1.1.7 | **나프텐산 부식 (NAC)** | CS, CMo, LAS, SS300 | NAPHTHENIC | 220~427℃ |
| 5.1.1.11 | **황산 부식** | CS, SS300, NI, CI | H2SO4 | 온도 무관 |

## 유동 형상부 국부 감육 (엘보 외측·티·오리피스 하류 등)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.14 | **침식 / 침식-부식** | ALL, REF | 환경 무관 | 온도 무관 |
| 4.2.15 | **캐비테이션** | CU, CI, CS, CMo | 환경 무관 | 온도 무관 |

## 스펀지형 다공 (Cavitation)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.15 | **캐비테이션** | CU, CI, CS, CMo | 환경 무관 | 온도 무관 |

## 취화 / 인성저하 (육안 무변화)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.1 | **흑연화** | CS, CMo | 환경 무관 | 427~593℃ |
| 4.2.2 | **구상화 (연화)** | CS, CMo, LAS | 환경 무관 | 440~760℃ |
| 4.2.3 | **템퍼 취화** | LAS | 환경 무관 | 343~575℃ |
| 4.2.4 | **변형시효** | CS, CMo | 환경 무관 | 온도 무관 |
| 4.2.5 | **885°F(475℃) 취화** | SS400, DSS | 환경 무관 | 316~540℃ |
| 4.2.6 | **시그마상 취화** | SS300, SS400, DSS, HKHP | 환경 무관 | 540~950℃ |
| 4.2.7 | **취성파괴** | CS, CMo, LAS, SS400 | 환경 무관 | 온도 무관 |
| 4.2.13 | **열충격** | ALL | STEAM | 온도 무관 |
| 4.4.3 | **침탄** | CS, CMo, LAS, SS300 | CARBURIZING | 593℃ 이상 |
| 4.4.4 | **탈탄** | CS, CMo, LAS | H2 | 조건부 |
| 4.4.7 | **질화** | CS, CMo, LAS, SS300 | NITRIDING | 315℃ 이상 |
| 4.5.5 | **액체금속 취화 (LME)** | SS300, CS, CMo, LAS | MOLTEN_METAL | 조건부 |
| 4.5.6 | **수소 취화 (HE)** | CS, CMo, LAS, SS400 | WET_H2S, HF, H2 | 150℃ 이하 |
| 5.1.2.4 | **HF 수소응력균열** | CS, CMo, LAS | HF | 온도 무관 |
| 5.1.3.1 | **고온 수소침식 (HTHA)** | CS, CMo, LAS | H2 | 204℃ 이상 |
| 5.1.3.2 | **티타늄 수소화물** | TI | SOUR_WATER, H2, AMINE | 74℃ 이상 |

## 경도 변화

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.1 | **흑연화** | CS, CMo | 환경 무관 | 427~593℃ |
| 4.2.2 | **구상화 (연화)** | CS, CMo, LAS | 환경 무관 | 440~760℃ |
| 4.2.4 | **변형시효** | CS, CMo | 환경 무관 | 온도 무관 |
| 4.2.5 | **885°F(475℃) 취화** | SS400, DSS | 환경 무관 | 316~540℃ |
| 4.4.3 | **침탄** | CS, CMo, LAS, SS300 | CARBURIZING | 593℃ 이상 |
| 4.4.4 | **탈탄** | CS, CMo, LAS | H2 | 조건부 |
| 4.4.7 | **질화** | CS, CMo, LAS, SS300 | NITRIDING | 315℃ 이상 |

## 탈합금 (변색·연질화)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.3.11 | **탈합금** | CU, A400, CI | COOLING_WATER, BOILER_WATER, CHLORIDE | 온도 무관 |
| 4.3.12 | **흑연화 부식** | CI | COOLING_WATER, SOIL, BOILER_WATER, CHLORIDE | 온도 무관 |

## 누설 (Leak)

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.12 | **이종금속 용접부 균열 (DMW)** | CS, CMo, LAS, SS300 | 환경 무관 | 조건부 |
| 4.2.16 | **기계적 피로** | ALL | 환경 무관 | 온도 무관 |
| 4.2.17 | **진동 유발 피로** | ALL | 환경 무관 | 온도 무관 |
| 4.5.8 | **황산염 응력부식균열** | CU | SULFATE | 온도 무관 |

## 변형 / 처짐 / 뒤틀림

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.2 | **구상화 (연화)** | CS, CMo, LAS | 환경 무관 | 440~760℃ |
| 4.2.8 | **크리프 / 응력파단** | ALL | 환경 무관 | 370℃ 이상 |
| 4.2.10 | **단기 과열 - 응력파단** | ALL | 환경 무관 | 조건부 |

## 파울링 / 막힘

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.3.4 | **냉각수 부식** | CS, SS300, SS400, CU | COOLING_WATER | 조건부 |
| 4.3.8 | **미생물 부식 (MIC)** | CS, CMo, LAS, SS300 | COOLING_WATER, SOIL, BOILER_WATER | 110℃ 이하 |
| 5.1.1.2 | **황화수소암모늄 부식 (NH4HS)** | CS, SS300, DSS, AL | NH4HS | 49~66℃ |
| 5.1.1.3 | **염화암모늄 부식 (NH4Cl)** | CS, CMo, LAS, SS300 | NH4CL | 조건부 |

## 도장·라이닝 손상

| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |
|---|---|---|---|---|
| 4.2.18 | **내화물 열화** | REF | 환경 무관 | 온도 무관 |
| 4.3.2 | **대기 부식** | CS, CMo, LAS, AL | AIR_ATM | 120℃ 이하 |
| 4.3.3 | **보온재 하부 부식 (CUI)** | CS, CMo, LAS, SS300 | AIR_ATM | -12~175℃ |
| 4.3.9 | **토양 부식** | CS, CI | SOIL | 온도 무관 |
