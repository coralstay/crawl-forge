---
title: crawl-forge 기술 스택 — 02. 런타임 · 브라우저 수집 · PostgreSQL 18 데이터 계층 (설계 정본)
description: 'Python 3.14 asyncio·FastAPI·Pydantic v2, HTTPX·Playwright SSRF 방어 수집 엔진, PostgreSQL 18·psycopg 3·SQLite 3 WAL 영속성 설계'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-24'
updated_date: '2026-12-24'
---
<!--
[왜] 02. 런타임 · 브라우저 수집 · PostgreSQL 18 데이터 계층 (설계 정본) 영역의 기술 근거·코드·공식 문서 참조를 고정한다.
[동작] docs/tech-stack/catalog.json에서 영역별 기술 카드를 렌더링한다.
[확인] python3 scripts/generate_tech_stack_docs.py --check 실행으로 1:1 일치를 검증한다.
[한계] 외부 문서 URL 도달 가능성은 오프라인 --check 범위 밖이다.
-->

# 02. 런타임 · 브라우저 수집 · PostgreSQL 18 데이터 계층 (설계 정본)

> 상위 허브: [crawl-forge 기술 스택 추적 허브](README.md) · 단일 정본: [`catalog.json`](catalog.json)

Python 3.14 asyncio·FastAPI·Pydantic v2, HTTPX·Playwright SSRF 방어 수집 엔진, PostgreSQL 18·psycopg 3·SQLite 3 WAL 영속성 설계

---

## Python 3.14 · asyncio · FastAPI · Pydantic v2 (`Python 3.14 (설계 기준)`)

- **분류**: 백엔드 런타임 · API 프레임워크
- **역할**: 비동기 수집 워커·조회/제어 API 서버 및 엄격 타입 DTO 검증 계층 설계 기준
- **공식 문서 루트**: [https://fastapi.tiangolo.com/](https://fastapi.tiangolo.com/)
- **오픈소스 · 표준 저장소**: [https://github.com/fastapi/fastapi](https://github.com/fastapi/fastapi) (`0.115.6`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/DESIGN_SPEC.md`](../../docs/DESIGN_SPEC.md) | Python 3.14 asyncio 기반 적응형 수집 워커 아키텍처 |
| [`docs/API_CONTRACT.md`](../../docs/API_CONTRACT.md) | FastAPI 미들웨어 순서·요청 크기 상한·DTO 계약 |
| [`ruff.toml`](../../ruff.toml) | 저장소 정적 분석 및 코드 품질 규칙 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| FastAPI Official Documentation | [링크](https://fastapi.tiangolo.com/) | Pydantic v2 기반 요청/응답 계약 및 OpenAPI 3.1 자동 생성 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| fastapi/fastapi 0.115.6 태그 | [참조](https://github.com/fastapi/fastapi/releases/tag/0.115.6) | FastAPI 참조 기준 릴리스 |

---

## HTTPX & Playwright (SSRF-Hardened Fetchers) (`HTTPX · Playwright (27-CIDR SSRF 방어 설계)`)

- **분류**: HTTP 클라이언트 · 헤드리스 브라우저
- **역할**: 정적 HTTP 수집(HTTPX)과 동적 렌더링(Playwright)에서 27-CIDR·IDNA·OOPIF·CDP 3xx SSRF 방어 설계
- **공식 문서 루트**: [https://playwright.dev/python/docs/intro](https://playwright.dev/python/docs/intro)
- **오픈소스 · 표준 저장소**: [https://github.com/microsoft/playwright-python](https://github.com/microsoft/playwright-python) (`v1.49.1`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/DESIGN_SPEC.md`](../../docs/DESIGN_SPEC.md) | HTTPX·Playwright 2단계 수집 및 SSRF 다층 방어 명세 |
| [`docs/TEST_STRATEGY.md`](../../docs/TEST_STRATEGY.md) | 모의 커머스 16대 시나리오 및 Playwright 보안 경계 테스트 설계 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| Playwright Python Network Interception | [링크](https://playwright.dev/python/docs/network) | 라우트 인터셉트로 교차 오리진·팝업·리다이렉트 요청을 사전 검사 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| microsoft/playwright-python v1.49.1 태그 | [참조](https://github.com/microsoft/playwright-python/releases/tag/v1.49.1) | Playwright Python 참조 릴리스 |

---

## PostgreSQL 18 · psycopg 3 · SQLite 3 WAL (`PostgreSQL 18 (C.UTF-8) · psycopg 3`)

- **분류**: 영속 저장소 · 동시성 조율
- **역할**: 19개 물리 테이블, SKIP LOCKED·lease_token 하트비트, UNLOGGED 조율 테이블, 비슈퍼유저 _a/_b 롤 분리 설계
- **공식 문서 루트**: [https://www.postgresql.org/docs/18/](https://www.postgresql.org/docs/18/)
- **오픈소스 · 표준 저장소**: [https://github.com/psycopg/psycopg](https://github.com/psycopg/psycopg) (`3.2.4`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/DESIGN_SPEC.md`](../../docs/DESIGN_SPEC.md) | 19개 물리 테이블·34개 인덱스·6종 역할 권한 매트릭스 정본 |
| [`docs/RUNBOOK.md`](../../docs/RUNBOOK.md) | 비슈퍼유저 _a/_b 롤 회전 및 pg_export_snapshot 백업 복구 절차 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| PostgreSQL 18 Row Locking (SKIP LOCKED) | [링크](https://www.postgresql.org/docs/18/sql-select.html) | 8워커 병렬 작업 점유 시 락 대기를 제거하는 SKIP LOCKED 패턴 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| psycopg/psycopg 3.2.4 태그 | [참조](https://github.com/psycopg/psycopg/releases/tag/3.2.4) | PostgreSQL 비동기 libpq 드라이버 기준 |
