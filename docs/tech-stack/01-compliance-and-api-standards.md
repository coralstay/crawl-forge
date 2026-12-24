---
title: crawl-forge 기술 스택 — 01. 크롤링 준수 표준 · 사내 API 계약
description: 'RFC 9309·Sitemap·X-Robots-Tag·llms.txt·W3C TDMRep 5종 봇 판독 준수 경계와 OpenAPI 3.1·RFC 9457 API 계약 표준'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-24'
updated_date: '2026-12-24'
---
<!--
[왜] 01. 크롤링 준수 표준 · 사내 API 계약 영역의 기술 근거·코드·공식 문서 참조를 고정한다.
[동작] docs/tech-stack/catalog.json에서 영역별 기술 카드를 렌더링한다.
[확인] python3 scripts/generate_tech_stack_docs.py --check 실행으로 1:1 일치를 검증한다.
[한계] 외부 문서 URL 도달 가능성은 오프라인 --check 범위 밖이다.
-->

# 01. 크롤링 준수 표준 · 사내 API 계약

> 상위 허브: [crawl-forge 기술 스택 추적 허브](README.md) · 단일 정본: [`catalog.json`](catalog.json)

RFC 9309·Sitemap·X-Robots-Tag·llms.txt·W3C TDMRep 5종 봇 판독 준수 경계와 OpenAPI 3.1·RFC 9457 API 계약 표준

---

## RFC 9309 (Robots Exclusion) · Sitemap · X-Robots-Tag (`IETF RFC 9309 · Sitemap 0.9`)

- **분류**: 크롤링 합법성 · 봇 준수 경계
- **역할**: 대상 호스트 robots.txt, Sitemap XML, HTTP X-Robots-Tag 지시자를 비우회 준수 게이트로 우선 평가
- **공식 문서 루트**: [https://datatracker.ietf.org/doc/html/rfc9309](https://datatracker.ietf.org/doc/html/rfc9309)
- **소스 공개 경계**: `standard` (공식 표준·규격 또는 플랫폼 내장 — 공식 문서 참조)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/DESIGN_SPEC.md`](../../docs/DESIGN_SPEC.md) | 5종 봇 판독 문서 준수 게이트 및 실패 닫힘(fail-closed) 설계 |
| [`references/official-docs.md`](../../references/official-docs.md) | RFC 9309·Sitemap·X-Robots-Tag 공식 명세 색인 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| IETF RFC 9309 (Robots Exclusion Protocol) | [링크](https://datatracker.ietf.org/doc/html/rfc9309) | Allow/Disallow 매칭·캐시 TTL·5xx 일시 중단 표준 규칙 |

---

## llms.txt & W3C TDM Reservation Protocol (TDMRep) (`llms.txt · W3C TDMRep §6.1/§6.7`)

- **분류**: AI·텍스트 마이닝 권리 유보 표준
- **역할**: 사이트의 llms.txt 및 W3C TDMRep 헤더/메타데이터 권리 유보 선언을 수집 정책 판정에 통합
- **공식 문서 루트**: [https://www.w3.org/community/reports/tdmrep/CG-FINAL-tdmrep-20240510/](https://www.w3.org/community/reports/tdmrep/CG-FINAL-tdmrep-20240510/)
- **소스 공개 경계**: `standard` (공식 표준·규격 또는 플랫폼 내장 — 공식 문서 참조)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/DESIGN_SPEC.md`](../../docs/DESIGN_SPEC.md) | llms.txt·TDMRep §6.1/§6.7 권리 유보 검사 흐름 설계 |
| [`references/official-docs.md`](../../references/official-docs.md) | W3C TDMRep 및 llms.txt 원전 주소 정본 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| W3C TDM Reservation Protocol | [링크](https://www.w3.org/community/reports/tdmrep/CG-FINAL-tdmrep-20240510/) | tdm-reservation 헤더 및 /.well-known/tdmrep.json 기반 권리 유보 준수 |

---

## OpenAPI 3.1 & RFC 9457 Problem Details (`OpenAPI 3.1 · IETF RFC 9457`)

- **분류**: 사내 조회·운영 제어 API 계약
- **역할**: 조회 11종·제어 5종 엔드포인트, 3종 자격 분리, lock_token 2단계 멱등 키 및 15종 표준 오류 스키마 명세
- **공식 문서 루트**: [https://spec.openapis.org/oas/v3.1.0](https://spec.openapis.org/oas/v3.1.0)
- **소스 공개 경계**: `standard` (공식 표준·규격 또는 플랫폼 내장 — 공식 문서 참조)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/API_CONTRACT.md`](../../docs/API_CONTRACT.md) | OpenAPI 3.1 엔드포인트·camelCase DTO 14종·RFC 9457 오류 15종 정본 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| IETF RFC 9457 (Problem Details for HTTP APIs) | [링크](https://datatracker.ietf.org/doc/html/rfc9457) | application/problem+json 구조화 오류 응답 규격 |
