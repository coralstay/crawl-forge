---
title: crawl-forge 기술 스택 · 공식 문서 · 표준·오픈소스 추적 허브
description: 'crawl-forge 설계 정본 저장소의 웹 크롤링 준수 표준(RFC 9309·Sitemap·llms.txt·TDMRep), Python 3.14·PostgreSQL 18·Playwright·GCP 서버리스·관측성·CI/CD 아키텍처 기술 스택 추적 지도'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-24'
updated_date: '2026-12-24'
---
<!--
[왜] crawl-forge 기술 스택을 코드·공식 문서·표준/오픈소스로 1:1 추적한다.
[동작] catalog.json에서 영역별 문서와 전체 기술 표를 결정론적으로 렌더링한다.
[확인] python3 scripts/generate_tech_stack_docs.py --check 및 python3 -m unittest scripts/test_tech_stack_docs.py -v 실행으로 검증한다.
[한계] 오프라인 정합성만 검증하며 외부 URL 응답 코드는 별도 점검 대상이다.
-->

# crawl-forge 기술 스택 · 공식 문서 · 표준·오픈소스 추적 허브

이 디렉터리는 `crawl-forge` 저장소에 적용된 전체 기술 스택을 **우리 코드 → 공식 문서 루트 → 공식 문서 세부 절 → 표준·오픈소스 고정 참조** 4단계로 추적하는 단일 정본 허브입니다.

- **단일 정본 데이터**: [`catalog.json`](catalog.json) (총 **10종 기술** · 공식 문서 세부 절 **10건** · 표준/오픈소스 고정 참조 **6건**)
- **자동 무결성 검증**: `python3 scripts/generate_tech_stack_docs.py --check` (로컬 경로 실존 · 움직이는 브랜치 금지 · 워크플로 커버리지 · 마크다운 일치)
- **연계 문서**: [최종 설계 명세서 (DESIGN_SPEC.md)](../DESIGN_SPEC.md)
- **연계 문서**: [API 계약 (API_CONTRACT.md)](../API_CONTRACT.md)
- **연계 문서**: [5계층 테스트 전략 (TEST_STRATEGY.md)](../TEST_STRATEGY.md)
- **연계 문서**: [CI/CD·관측성 전략 (CICD_STRATEGY.md)](../CICD_STRATEGY.md)
- **연계 문서**: [운영 절차서 (RUNBOOK.md)](../RUNBOOK.md)

---

## 1. 영역별 상세 추적 문서

| 영역 문서 | 포함 기술 수 | 다루는 범위 |
| :--- | ---: | :--- |
| [01. 크롤링 준수 표준 · 사내 API 계약](01-compliance-and-api-standards.md) | 3 | RFC 9309·Sitemap·X-Robots-Tag·llms.txt·W3C TDMRep 5종 봇 판독 준수 경계와 OpenAPI 3.1·RFC 9457 API 계약 표준 |
| [02. 런타임 · 브라우저 수집 · PostgreSQL 18 데이터 계층 (설계 정본)](02-runtime-and-data-architecture.md) | 3 | Python 3.14 asyncio·FastAPI·Pydantic v2, HTTPX·Playwright SSRF 방어 수집 엔진, PostgreSQL 18·psycopg 3·SQLite 3 WAL 영속성 설계 |
| [03. 클라우드 서버리스 · 관측성 · 공급망 거버넌스 (설계 정본)](03-cloud-ops-and-governance.md) | 4 | Google Cloud Run·Cloud SQL·Cloud Scheduler, Cloud Monitoring PromQL 경보, Docker(tini)·Kubernetes/Argo 참조 프로필, WIF OIDC·SLSA v1.0·Ruff 규율 |

---

## 2. 전체 기술 스택 한눈에 보기

| 영역 | 기술 | 버전 / 고정 기준 | 역할 요약 | 공식 문서 | 상세 추적 카드 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 01. 크롤링 준수 표준 · 사내 API 계약 | **RFC 9309 (Robots Exclusion) · Sitemap · X-Robots-Tag** | `IETF RFC 9309 · Sitemap 0.9` | 대상 호스트 robots.txt, Sitemap XML, HTTP X-Robots-Tag 지시자를 비우회 준수 게이트로 우선 평가 | [공식 문서](https://datatracker.ietf.org/doc/html/rfc9309) | [상세 추적](01-compliance-and-api-standards.md#rfc-9309-robots-exclusion--sitemap--x-robots-tag-ietf-rfc-9309--sitemap-09) |
| 01. 크롤링 준수 표준 · 사내 API 계약 | **llms.txt & W3C TDM Reservation Protocol (TDMRep)** | `llms.txt · W3C TDMRep §6.1/§6.7` | 사이트의 llms.txt 및 W3C TDMRep 헤더/메타데이터 권리 유보 선언을 수집 정책 판정에 통합 | [공식 문서](https://www.w3.org/community/reports/tdmrep/CG-FINAL-tdmrep-20240510/) | [상세 추적](01-compliance-and-api-standards.md#llmstxt--w3c-tdm-reservation-protocol-tdmrep-llmstxt--w3c-tdmrep-6167) |
| 01. 크롤링 준수 표준 · 사내 API 계약 | **OpenAPI 3.1 & RFC 9457 Problem Details** | `OpenAPI 3.1 · IETF RFC 9457` | 조회 11종·제어 5종 엔드포인트, 3종 자격 분리, lock_token 2단계 멱등 키 및 15종 표준 오류 스키마 명세 | [공식 문서](https://spec.openapis.org/oas/v3.1.0) | [상세 추적](01-compliance-and-api-standards.md#openapi-31--rfc-9457-problem-details-openapi-31--ietf-rfc-9457) |
| 02. 런타임 · 브라우저 수집 · PostgreSQL 18 데이터 계층 (설계 정본) | **Python 3.14 · asyncio · FastAPI · Pydantic v2** | `Python 3.14 (설계 기준)` | 비동기 수집 워커·조회/제어 API 서버 및 엄격 타입 DTO 검증 계층 설계 기준 | [공식 문서](https://fastapi.tiangolo.com/) | [상세 추적](02-runtime-and-data-architecture.md#python-314--asyncio--fastapi--pydantic-v2-python-314-설계-기준) |
| 02. 런타임 · 브라우저 수집 · PostgreSQL 18 데이터 계층 (설계 정본) | **HTTPX & Playwright (SSRF-Hardened Fetchers)** | `HTTPX · Playwright (27-CIDR SSRF 방어 설계)` | 정적 HTTP 수집(HTTPX)과 동적 렌더링(Playwright)에서 27-CIDR·IDNA·OOPIF·CDP 3xx SSRF 방어 설계 | [공식 문서](https://playwright.dev/python/docs/intro) | [상세 추적](02-runtime-and-data-architecture.md#httpx--playwright-ssrf-hardened-fetchers-httpx--playwright-27-cidr-ssrf-방어-설계) |
| 02. 런타임 · 브라우저 수집 · PostgreSQL 18 데이터 계층 (설계 정본) | **PostgreSQL 18 · psycopg 3 · SQLite 3 WAL** | `PostgreSQL 18 (C.UTF-8) · psycopg 3` | 19개 물리 테이블, SKIP LOCKED·lease_token 하트비트, UNLOGGED 조율 테이블, 비슈퍼유저 _a/_b 롤 분리 설계 | [공식 문서](https://www.postgresql.org/docs/18/) | [상세 추적](02-runtime-and-data-architecture.md#postgresql-18--psycopg-3--sqlite-3-wal-postgresql-18-cutf-8--psycopg-3) |
| 03. 클라우드 서버리스 · 관측성 · 공급망 거버넌스 (설계 정본) | **Google Cloud Run · Cloud SQL · Cloud Scheduler** | `Cloud Run Service + 6 Jobs · Cloud SQL Private IP` | Direct VPC Egress + Cloud SQL Private IP(sslmode=verify-ca)와 6종 스케줄러 잡 기반 월 $35 상한 서버리스 설계 | [공식 문서](https://cloud.google.com/run/docs) | [상세 추적](03-cloud-ops-and-governance.md#google-cloud-run--cloud-sql--cloud-scheduler-cloud-run-service--6-jobs--cloud-sql-private-ip) |
| 03. 클라우드 서버리스 · 관측성 · 공급망 거버넌스 (설계 정본) | **Google Cloud Managed Service for Prometheus (PromQL)** | `GMP · last_over_time · 8종 경보` | 5레이블 카디널리티 상한과 last_over_time·필수 0 방출 PromQL 8종 경보 규칙 설계 | [공식 문서](https://prometheus.io/docs/prometheus/latest/querying/basics/) | [상세 추적](03-cloud-ops-and-governance.md#google-cloud-managed-service-for-prometheus-promql-gmp--last_over_time--8종-경보) |
| 03. 클라우드 서버리스 · 관측성 · 공급망 거버넌스 (설계 정본) | **Docker (tini) · Kubernetes · Argo Workflows (Reference Profile)** | `tini ENTRYPOINT · Self-Hosted K8s/Argo Profile` | 좀비 Chromium 프로세스 회수를 위한 tini ENTRYPOINT와 대규모 확장 시 선택 자가 호스팅 Kubernetes/Argo 참조 프로필 정의 | [공식 문서](https://argo-workflows.readthedocs.io/en/stable/) | [상세 추적](03-cloud-ops-and-governance.md#docker-tini--kubernetes--argo-workflows-reference-profile-tini-entrypoint--self-hosted-k8sargo-profile) |
| 03. 클라우드 서버리스 · 관측성 · 공급망 거버넌스 (설계 정본) | **GitHub Actions · WIF OIDC · SLSA v1.0 · Ruff** | `40-char SHA · SLSA v1.0 · Ruff` | PR 필수 게이트 6종, 공유 WIF OIDC 복합 CEL 스코핑, SLSA v1.0 증명, Doc-as-Code 동시 갱신 규약 정의 | [공식 문서](https://slsa.dev/spec/v1.0/) | [상세 추적](03-cloud-ops-and-governance.md#github-actions--wif-oidc--slsa-v10--ruff-40-char-sha--slsa-v10--ruff) |
