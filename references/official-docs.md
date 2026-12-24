---
title: crawl-forge 공식 표준 및 기술 문서 정본 목차
description: '봇 판독 표준(RFC 9309·Sitemap·X-Robots-Tag·llms.txt·TDMRep), HTTP·URI RFC, 구조화 웹 데이터, 런타임·저장소·배치·보안 공식 문서 26건 정본 주소'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 공식 표준 및 기술 문서 정본 목차 (26건)

모든 URL은 [`manifest.json`](manifest.json)의 `official_docs` 배열과 1:1 일치하며, `python3 references/sync_references.py --docs`로 로컬 마크다운 스냅샷(`references/docs/`)을 재현한다.

---

## 1. 봇 식별 · 배제 · 기계 판독 문서 표준 (6건)

| 식별자 | 표준 · 문서명 | 정본 URL | 핵심 반영 절 |
|---|---|---|---|
| `rfc9309-robots-exclusion-protocol` | IETF RFC 9309 — Robots Exclusion Protocol (`robots.txt`) | https://www.rfc-editor.org/rfc/rfc9309.txt | `DESIGN_SPEC` 3.1절 (그룹 병합, 최장 옥텟 일치, `*`·`$`, `4xx`/`5xx`, 5회 리다이렉트, 24시간 TTL, 500 KiB 한도) |
| `sitemaps-xml-protocol-0-9` | sitemaps.org — Sitemaps XML Format Protocol 0.9 | https://www.sitemaps.org/protocol.html | `DESIGN_SPEC` 3.2절 (`urlset`, `sitemapindex`, `lastmod`, 50,000 URL / 50 MB 상한, gzip) |
| `google-robots-meta-and-x-robots-tag` | Google Search Central — Robots Meta Tag & `X-Robots-Tag` | https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag | `DESIGN_SPEC` 3.3절 (`noindex`, `nofollow`, `none`, `noai`, `noimageai`, 봇별 범위 지정) |
| `google-robots-txt-specification` | Google Search Central — How Google Interprets `robots.txt` | https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt | `DESIGN_SPEC` 3.1절 (퍼센트 인코딩 정규화·비표준 레코드 관용 해석) |
| `llmstxt-proposal` | llmstxt.org — The `/llms.txt` Proposal (v2.1) | https://llmstxt.org/ | `DESIGN_SPEC` 3.4절 (`/llms.txt` 파싱, `Base URL`, `Link:` `rel="alternate"` / `rel="describedby"`) |
| `w3c-tdmrep-reservation-protocol` | W3C — Text and Data Mining Reservation Protocol (`TDMRep`) | https://www.w3.org/community/reports/tdmrep/CG-FINAL-tdmrep-20240510/ | `DESIGN_SPEC` 3.5절 (`/.well-known/tdmrep.json`, HTTP 헤더, HTML `<meta>` 우선순위 및 유보 준수) |

---

## 2. HTTP 의미론 · 캐싱 · 속도 제어 · URI · API 오류 표준 (6건)

| 식별자 | 표준 · 문서명 | 정본 URL | 핵심 반영 절 |
|---|---|---|---|
| `rfc9110-http-semantics` | IETF RFC 9110 — HTTP Semantics | https://www.rfc-editor.org/rfc/rfc9110.txt | `User-Agent`(`§10.1.5`), 조건부 요청(`ETag`·`If-None-Match`·`304`), `Retry-After`(`§10.2.3`) |
| `rfc9111-http-caching` | IETF RFC 9111 — HTTP Caching | https://www.rfc-editor.org/rfc/rfc9111.txt | `robots.txt` 및 페이지 캐시 유효기간(`Cache-Control`·`max-age`) 준수 |
| `rfc6585-additional-http-status-codes` | IETF RFC 6585 — Additional HTTP Status Codes (`429`) | https://www.rfc-editor.org/rfc/rfc6585.txt | `HTTP 429 Too Many Requests` 백오프·호스트별 속도 감속 규약 |
| `rfc3986-uri-generic-syntax` | IETF RFC 3986 — Uniform Resource Identifier Generic Syntax | https://www.rfc-editor.org/rfc/rfc3986.txt | 스킴·호스트·기본 포트·경로 세그먼트·퍼센트 인코딩 정규화 |
| `rfc9457-problem-details` | IETF RFC 9457 — Problem Details for HTTP APIs | https://www.rfc-editor.org/rfc/rfc9457.txt | `API_CONTRACT` 4절 (`application/problem+json` 오류 봉투) |
| `ietf-idempotency-key-header` | IETF Draft — The `Idempotency-Key` HTTP Request Header Field | https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/ | `API_CONTRACT` 3절 (제어·재처리 엔드포인트 멱등 키 및 페이로드 해시 대조) |

---

## 3. 구조화 웹 데이터 및 HTML 표준 (4건)

| 식별자 | 표준 · 문서명 | 정본 URL | 핵심 반영 절 |
|---|---|---|---|
| `schema-org-product` | schema.org — `Product` Vocabulary | https://schema.org/Product | 1단계 `JSON-LD` 상품·브랜드·카테고리·식별자 추출 |
| `schema-org-offer` | schema.org — `Offer` Vocabulary | https://schema.org/Offer | 1단계 `JSON-LD` 가격·통화·재고 상태(`InStock`/`OutOfStock`) 추출 |
| `schema-org-aggregaterating` | schema.org — `AggregateRating` Vocabulary | https://schema.org/AggregateRating | 평점·리뷰 건수 정규화 및 범위 불변식(`0.0..5.0`) |
| `w3c-json-ld-1-1` | W3C — JSON-LD 1.1 Recommendation | https://www.w3.org/TR/json-ld11/ | `@graph` 배열·중첩 노드 탐색 및 비표준 JSON 안전 폴백 |

---

## 4. Python 런타임 · 저장소 · 배치 · 관측성 · 보안 공식 문서 (10건)

| 식별자 | 공식 문서명 | 정본 URL | 핵심 반영 절 |
|---|---|---|---|
| `python-asyncio` | Python 3 — `asyncio` Asynchronous I/O | https://docs.python.org/3/library/asyncio.html | `TaskGroup`, `Semaphore`, 타임아웃·취소 전파, 우아한 종료 |
| `httpx-async-support` | HTTPX — Async Support & Connection Limits | https://www.python-httpx.org/async/ | `AsyncClient`, 연결 풀 상한, 타임아웃 4축 분리, `ASGITransport` |
| `playwright-python-intro` | Playwright Python — Browser Context & Isolation | https://playwright.dev/python/docs/intro | 3단계 동적 렌더링 격리 컨텍스트, 요청 리소스 차단, 페이지 타임아웃·종료 회수 |
| `fastapi-official` | FastAPI Official Documentation | https://fastapi.tiangolo.com/ | `OpenAPI 3.1` 생성, `Pydantic v2` 검증, 미들웨어·예외 처리 |
| `pydantic-v2-models` | Pydantic v2 — Models & Strict Validation | https://docs.pydantic.dev/latest/concepts/models/ | API 요청/응답 계약 및 추출 규칙 스키마 검증 |
| `postgresql-18-insert-on-conflict` | PostgreSQL 18 — `INSERT ... ON CONFLICT` & Partitioning | https://www.postgresql.org/docs/18/sql-insert.html | 복합 유니크 멱등 업서트, 정규 잠금 순서(`ORDER BY`), 월별 파티셔닝 |
| `psycopg-3-async` | Psycopg 3 — Asynchronous Operations & Connection Pool | https://www.psycopg.org/psycopg3/docs/advanced/async.html | 비동기 풀(`AsyncConnectionPool`), 파라미터 바인딩, 트랜잭션 격리 |
| `argo-workflows-cron-workflows` | Argo Workflows — `CronWorkflows` & DAG Templates | https://argo-workflows.readthedocs.io/en/latest/cron-workflows/ | 선택 자가 호스팅 프로필 정기 수집 -> 품질 게이트 DAG, `concurrencyPolicy: Forbid`, Pod GC |
| `owasp-ssrf-prevention` | OWASP — Server-Side Request Forgery Prevention Cheat Sheet | https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html | 스킴 제한, 연결 직전 DNS 해석 IP 검증(리바인딩 방어), 리다이렉트 홉별 재검증 |
| `owasp-api-security-top-10` | OWASP — API Security Top 10 (2023) | https://owasp.org/API-Security/editions/2023/en/0x00-header/ | 사내 API 인증, 속도 제한, 응답 크기 상한, 민감 헤더 마스킹 |
