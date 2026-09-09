# NCR 작성 품질 점검 도구

NCR(보수작업 요청서) 문서를 일괄로 읽어 **양식 완결성과 서술 구조**를 점검한다.
`27TA 작업 검토_NCR (NCC, CBO)` 244건 점검에 사용했다.

## 파이프라인

```bash
# 1) DRM 보호 docx 일괄 추출 (Word COM — 문서당 2~4초, 244건 약 25분)
python src/ncr_extract.py data/ncr_extract.jsonl

# 2) 파서 인식률 확인 ← 감사 전에 반드시 실행
python src/check_parse.py data/ncr_extract.jsonl

# 3) 감사
python src/ncr_audit.py data/ncr_extract.jsonl --out report/audit.json

# 4) 보고서 (Markdown + 브라우저용 HTML)
python src/make_report.py report/audit.json report/
```

`src/diag.py`, `src/check_parse.py` 는 **파서가 못 읽은 것을 문서 결함으로 오인하지 않기 위한**
검증 도구다. 규칙을 손댔으면 감사보다 먼저 이 둘을 돌려 인식률을 확인한다.

## 문서 계열

실제 문서는 양식이 하나가 아니어서 계열별로 기준을 다르게 적용한다.

| 계열 | 특징 | 필수 항목 |
|---|---|---|
| **A 단일형** | 문제점 1건, Design Data 문단형. 배관·설비 Leak/CUI | 개요 / Design Data / 문제점 / 추정원인 / 대책 + DD(법규·운전조건·재질·격리) |
| **B 다건형** | `[문제점N]` 반복, 항목별 원인·대책, Design Data 표형. 가열로 개방검사 | 개요 / Design Data + **항목마다** 원인·대책 |
| **C PM보고서** | 번호 제목 양식(Piping PM Inspection Report) | NCR 양식이 아니므로 점검 제외 |

양식 변형도 흡수한다 — 헤더 4행형/5행형, `[원인]`·`[손상원인]`·`[보수대책]`·`[후속대책]`
같은 절 이름 변형, `[Line Data]`/`[History]`, `□ 추정원인:` 처럼 본문에 인라인으로 쓴 절,
Design Data 표형/문단형, `㎏/㎠`처럼 단위 안에 슬래시가 든 운전조건 표기.

## 지적 등급

| 등급 | 뜻 |
|---|---|
| HIGH | 그대로 쓰기 어려운 결함 — 필수 절 누락, 조치결과 공란, 원인·대책 미기재 |
| MED | 보완 필요 — Design Data 항목 누락, 운전조건 미완성, 대책 불명확 |
| LOW | 관리 개선 — 기재 위치 오류, 파일명·본문 불일치, 캡션 양식 상이, 오타 |
| INFO | 자동 확인 한계 — 표로 작성되어 판정 보류. 사람이 봐야 함 |

## 규칙을 고칠 때

내용 품질 판정(원인이 실질 원인인지, 대책이 구체적인지)은 어휘 사전 기반이라
**오탐이 나기 쉽다.** 실제로 초기 규칙은 63건을 잘못 지적했고, 원문을 확인해
어휘를 넓히고 판정 조건을 좁혀 3건으로 줄였다. 규칙을 추가하면 반드시
`src/diag.py`로 해당 건들의 원문을 직접 읽고 오탐이 아닌지 확인할 것.

특히 주의:
- `외부부식없이 양호한 상태` 처럼 **부정 서술**을 긍정으로 오인하지 않게 할 것
- `보온` 단어만으로 CUI 사례로 단정하지 말 것 (내부 침식 사례에도 등장)
- 파일명 하나에 설비 태그가 둘 이상 들어갈 수 있음 (`A to B행 배관`)

## API 571 대조

NCR에 적힌 추정원인과, 같은 사례의 **문제점(관찰 사실)만** API 571 판정 엔진에 넣어 얻은
손상기구 후보를 맞춰 본다. 엔진에 원인을 알려주지 않으므로 두 판단의 독립적 일치를 볼 수 있다.

```bash
python src/ncr_vs_api571.py data/ncr_extract.jsonl --out report/compare.json
python src/make_compare_report.py report/compare.json report/     # Markdown
python src/make_compare_html.py  report/compare.json report/compare.html
```

판정 등급 — `일치`(엔진 1순위) / `상위권`(2~3순위) / `하위권`(4순위 이하, 관찰 서술이 기구를
좁히지 못함) / `엔진제외`(재질·온도 게이트로 배제) / `범위밖`(API 571 손상기구 아님) /
`대조불가`(원인 매핑 실패) / `원인미기재`.

**"엔진 상위에 없다"와 "엔진이 배제했다"는 성격이 다르다.** 전자는 서술 보강 문제, 후자는
기술적 재검토(또는 엔진 결함) 신호이므로 반드시 나눠 본다.

원인 문장 → 손상기구 매핑은 `CAUSE_MAP` 의 어휘 규칙이다. 다건형 문서는 *무엇이 손상됐는지*가
항목 제목에, *왜*가 원인 문장에 나뉘어 있어 **둘을 합쳐** 판단한다. 원인 문장만 보면
"내화물 손상"을 "진동·열피로"로 잘못 읽는다.

## 한계

- 손상기구 판정이 기술적으로 옳은지는 판단하지 않는다. 그 목적이라면
  [API571_KB](../API571_KB/README.md) 의 판정 엔진을 쓴다.
- 대조는 어느 쪽이 옳은지 판정하지 않는다. 두 판단이 갈리는 지점을 찾는 것이 목적이고,
  확정은 조직검사·수질분석·형상 재확인으로 해야 한다.
- 사진 내용은 확인하지 않는다 (장수와 캡션 유무만).
- 문서 읽기에 Word와 사내 DRM 클라이언트가 필요하다. 읽기 권한이 없는 문서는 실패한다.

## 아카이브 전체 분석 (mydrive_NCR/originals)

사내 파일서버의 NCR 아카이브 전체(2012~2026, 파일 19,419개 / NCR 문서 9,123건)를 대상으로 한다.

```bash
# 1) 목록 (연도별, 네트워크가 느려 오래 걸린다 — 연도별로 증분 저장)
python  ...\inventory_unc.py            # originals 트리 목록 -> unc_inventory.json

# 2) 파일명 기준 공장·설비·손상유형 집계 (문서를 열지 않는다)
python src/portfolio.py <unc_inventory.json> --out data/portfolio.json \
                                            --md report/공장설비별_분석.md

# 3) 공장 x 설비 계층 표본을 Word COM으로 본문 추출
python src/sample_and_extract.py data/portfolio.json data/sample_extract.jsonl 6 520

# 4) 27TA 추출본과 합쳐 감사 (표본이므로 폴더 완결성 점검은 제외)
python src/ncr_audit.py data/audit_input.jsonl --out report/audit_all.json --no-collection

# 5) 지적 -> 수정안(근거 포함)
python src/corrections.py report/audit_all.json --md report/지적사항_수정안.md

# 6) 브라우저용 한 장
python src/make_archive_html.py data/portfolio.json report/audit_all.json report/archive.html
```

`src/ncr_taxonomy.py` 의 공장·설비 코드는 **제목에 함께 적힌 공장명·설비 용어로 확인**한 것이다
(예: `A2-BA1531` → "CFU공장", `G1-BH01R` → "EOEG공장", `MM` → Bellows 균열 다수 → 신축이음).
추측으로 넣은 코드는 없다. 새 코드를 추가할 때도 같은 방식으로 근거를 확인할 것.

## NCR 초안 작성

```bash
python src/ncr_draft.py --json case.json --out draft.md
python src/ncr_draft.py --interactive
```

표준 양식으로 초안을 만들고, 추정원인은 API 571 판정 엔진 후보를, 대책은
`src/citations.py` 의 코드·사내스펙 근거와 함께 제시한다.

**지어내지 않는다** — 입력에 없는 항목은 `(확인 필요: …)` 로 남기고,
원인·대책은 후보와 근거만 제시하며 확정하지 않는다. 초안 말미에
기존 NCR에서 자주 빠지던 항목(격리 가능 여부·유체·시계방향·정량값·영구보수 시점)을
체크리스트로 붙인다.

## 인용 근거

`src/citations.py` 에 등록된 조항은 모두 사내 `01 기술자료` 의 실제 문서를 열어
조항 번호·제목·요구문("shall")을 확인한 것이다. 기억으로 적은 것은 없다.

확인 방법: DRM PDF를 Acrobat COM으로 평문화한 뒤 텍스트를 추출해
`codegrep.py` / `codepage.py` 로 조항을 찾았다. API 510·570·574·653 원본 중 일부는
스캔본이어서 텍스트가 없고, 같은 폴더의 다른 사본(`API 570 Piping Inspection.pdf` 등)에
텍스트가 있다.

**새 조항을 추가할 때는 반드시 원문을 열어 확인하고 `quote` 에 원문을 옮긴 뒤 등록한다.**
