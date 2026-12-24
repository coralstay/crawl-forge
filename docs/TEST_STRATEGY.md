---
title: crawl-forge 테스트 전략 정본
description: '고전파(Classical School) 실물 PostgreSQL 18 및 로컬 모의 커머스 서버(16대 시나리오) 중심 5계층 테스트 전략, Playwright SSRF 프록시·WebRTC·PII 정제 검증 및 AST 변이·아키텍처 기준 정본'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 테스트 전략 정본

- 상위 설계 정본: [DESIGN_SPEC.md](DESIGN_SPEC.md)
- 연계 계약·배포·운영 정본: [API_CONTRACT.md](API_CONTRACT.md), [CICD_STRATEGY.md](CICD_STRATEGY.md), [RUNBOOK.md](RUNBOOK.md)
- 근거 레퍼런스: [curated-book-list.md](../references/books/curated-book-list.md) (`유닛-테스팅-단위-테스트`), [case-studies.md](../references/case-studies.md)

---

## 1. 왜 이 테스트 전략을 선택했는가 (Why · 문제와 배경)

- 웹 크롤링 백엔드의 핵심 실패는 저장소나 HTTP 클라이언트를 모의 객체(`Mock`)로 대체한 단위 테스트에서 잡히지 않는다. `PostgreSQL 18` 병렬 배치 `UPSERT` 교착(`40P01`)·배치 내 중복 오류(`21000`), `SKIP LOCKED` + `lease_token` 좀비 덮어쓰기 경합, 부모·자식 파티션 `UPDATE/DELETE/TRUNCATE` 불변 트리거, 리다이렉트 홉별(동일·교차 오리진) `SSRF`/컴플라이언스 우회, 실제 `Chromium` 포워드 프록시·WebRTC 차단 및 렌더링 후 URL·헤더·DOM 전수 재검사, `v1 -> v2` 마크업 드리프트 격리와 `bypass_http_cache` 백필은 **실물 `PostgreSQL 18`과 로컬 모의 커머스 서버 대상 고전파(Classical School) 통합·종단 검증**으로만 확증할 수 있다.
- 동시에 `RFC 9309` `O(N + M)` 선형 매칭·`in_rule_section` 그룹 경계·`%2A`/`%24` 리터럴 정규화, `sitemaps.org 0.9` `<sitemapindex>`/`<urlset>` 경로 범위·Expat DTD 금지·공용 `aiter_raw` 스트리밍 해제, `W3C TDMRep §6.1/§6.7` 우선순위·엄격 정수 판별·쉼표 결합 헤더 분할, 27개 CIDR 선차단 `is_public_routable_ip`, `RFC 3986` `§6.2.2.2 -> §6.2.2.3` 정규화+IDNA, `pii_redactor`, `SimHash`, 8종 불변식은 외부 입출력이 `0`건인 순수 코어에서 초고속 단위·속성(`Hypothesis`)·AST 변이 테스트로 단언 강도를 검증한다.

---

## 2. 어떻게 동작하는가 (How · 5계층 테스트 피라미드 — 아스키아트)

```text
                       +-----------------------------------------+
                       | 5계층: 카나리 스모크 · 백업 복구 훈련     |  배포 시 · 분기
                       | /health/live·ready · pg_export_snapshot |
                       | + pg_restore 매니페스트·4대 대사 검증    |
                       +--------------------+--------------------+
                                            |
                   +------------------------v------------------------+
                   | 4계층: 대량 부하 · AST 변이 감사 (주간 · 수동)    |  benchmark-
                   | 10만 행 파티션 프루닝 EXPLAIN / 변이 사멸 >= 80% |  and-mutation
                   +------------------------+------------------------+
                                            |
        +-----------------------------------v-----------------------------------+
        | 3계층: 로컬 모의 커머스 16대 시나리오 + 실물 Playwright E2E (매 PR)    |  ci.yml
        | - 실물 PostgreSQL 18 + 로컬 모의 서버(임시 포트, ALLOWED_TEST_HOSTS)   |
        | - 실물 Chromium(Playwright): 로컬 SSRF 포워드 프록시 + WebRTC/QUIC 차단|
        |   + 렌더 후 URL/헤더/DOM 전수 재검사 + BrowserContext 누수 0건         |
        | - FastAPI OpenAPI 3.1 드리프트 0건 + 청크 413 + RFC 9457 오류 15종     |
        +-----------------------------------+-----------------------------------+
                                            |
   +----------------------------------------v----------------------------------------+
   | 2계층: 실물 PostgreSQL 18 통합 · 동시성 · 역할 권한 · 파티션 테스트 (매 PR)      |  ci.yml
   | - 6종 역할 권한 매트릭스 + 5개 _a(LOGIN)/5개 _b(NOLOGIN) 비슈퍼유저 검증        |
   | - 부모 + 자식 파티션 compliance_audit_logs_YYYY_MM UPDATE/DELETE/TRUNCATE 거부  |
   | - 8워커 병렬 배치 UPSERT 교착(40P01)·중복(21000) 0건 + product_latest 단조 보호 |
   | - run_id 한정 SKIP LOCKED + lease_token + drainer 고아 RUNNING 회수·QUEUED FIFO |
   | - 19테이블·34보조인덱스(미인덱싱 FK 0건)·source_job_id 백필·410 멱등 정리       |
   +----------------------------------------+----------------------------------------+
                                            |
+-------------------------------------------v-------------------------------------------+
| 1계층: 순수 도메인 · 규약 · PII 정제 · 아키텍처 피트니스 (매 저장 · PR, 외부 I/O 0건)   |  ci.yml
| - RFC 9309 §5.1~5.2 · in_rule_section · %2A/%24 · %2e%2e 정규화 순서 · O(N+M)        |
| - Sitemap index/urlset 경로범위·Expat UTF-16 XXE·50MiB gzip · TDMRep 쉼표결합 "0, 1" |
| - is_public_routable_ip (27 CIDR: 224.0.0.1·64:ff9b::169.254.169.254·fec0::1·        |
|   3fff::1·2002:0808:0808::1·2001:0:0808:0808:0:0:f7f7:f7f7·::ffff:0:169.254.169.254) |
| - Hypothesis RFC 3986+IDNA · pii_redactor (허용헤더·숨김입력·전화·이메일·키워드 보존)  |
| - AST 피트니스(core/ 금지 import 0건) · 커버리지(core 줄>=90%/분기>=85%, 전체>=85%)    |
+---------------------------------------------------------------------------------------+
```

---

## 3. 로컬 모의 커머스 서버 16대 필수 시나리오 (`L3` 종단 간 검증 매트릭스)

실제 상용 커머스 사이트에 단 1건의 요청도 보내지 않고, `CRAWL_FORGE_ENV=testing`과 임시 포트 루프백 전용 `CRAWL_FORGE_ALLOWED_TEST_HOSTS=127.0.0.1:<port>` 하에서 아래 16개 시나리오를 실물 `PostgreSQL 18`과 함께 전수 검증한다(테스트 종료 시 임시 서버·Chromium 프로세스 그룹 완전 정리).

| 번호 | 시나리오 | 모의 서버 동작 | 필수 검증 단언 |
|---:|---|---|---|
| S-01 | `robots.txt` 정상 허용·차단 · `%2e%2e` 탈출 · `in_rule_section` · `Crawl-Delay` | `/admin/secret` `Disallow`, `/catalog/%2e%2e/admin/secret` 요청, 빈 `Disallow:` 뒤 타 봇 `Disallow: /`, `Crawl-Delay: 0.2`, `%2A` 리터럴 | `/admin/secret` 및 `%2e%2e` 정규화 경로 미요청 + 타 봇 규칙 오염 `0`건 + `Crawl-Delay > 0` 시 동시성 `1` 강제 |
| S-02 | `robots.txt` `5xx` · `429` · `403/407/451` · HTML Soft-404 · 24h 초과 지속 장애 | `/robots.txt`에 `503`, `429 Retry-After`, `403`, `451`, `200 text/html` 및 24h 경과 상태 순차 주입 | `403`/`451` 즉시 차단(`BLOCKED_FORBIDDEN`), `503`/`429` `Unreachable`(24h 초과 시에도 `CHECK` 오류 `0`건·24h 캐시 상한 준수), Soft-404 `DISALLOWED_ROBOTS_INVALID_CONTENT` |
| S-03 | `sitemap.xml` `<sitemapindex>`·`<urlset>` 경로 범위 · `%2e%2e` · XXE · Gzip 폭탄 + `llms.txt` | 정상 `<urlset>` + 형제 경로(`/catalog-admin/`)·`/catalog/%2e%2e/admin/`·교차 오리진 `<sitemap>`/`<url>` + UTF-16 `<!DOCTYPE>` + `/llms.txt` v2.1 | 범위 위반·경로 탈출 `DISALLOWED_SITEMAP_SCOPE`, XXE `INVALID_SITEMAP_XML`, 정상 URL·`llms_metadata_jsonb`(<=64 URL) 적재 |
| S-04 | `W3C TDMRep` §6.1/§6.7 3계층 우선순위 · 정수 vs `float`/`bool` · 쉼표 결합 헤더 · `tdmrep.json` 장애 | `tdmrep.json` 정수 `1`/부동소수 `1.0`·`>5` 리다이렉트·`503`, 이중·쉼표 결합 HTTP 헤더 `tdm-reservation: 0, 1`, HTML `<meta name="tdm-reservation" content="1">` | `1.0` 거절(`unset`), `>5` 홉/`503` `DISALLOWED_TDM_UNREACHABLE`(무한 재귀 `0`건), 쉼표 결합 `"0, 1"` 보수적 `"1"`, `<meta>` 우선 차단(`DISALLOWED_TDM_RESERVATION`), `tdm-policy` 하위 보존 |
| S-05 | `X-Robots-Tag` 다중 헤더 · 쉼표 포함 `unavailable_after` · `max-snippet:<N>` · `nofollow` | `googlebot: noindex` + `CrawlForgeBot: max-snippet:40`, `unavailable_after: Tue, 25 Jun 2024 15:00:00 GMT` | 봇별 헤더 오탐 `0`건, 쉼표 날짜 만료 차단, `max-snippet:40` 절단 및 `nosnippet` `body_excerpt=NULL` |
| S-06 | `HTTP 403/451`/로그인벽/CAPTCHA 비우회 중단 및 수동 스크립트 무오탐 | `403`, `451`, `302 -> /login`, `503 cf-mitigated: challenge`, 정상 페이지 내 수동 `recaptcha.js` | 수동 `recaptcha.js` 정상 통과, 차단 응답 재시도 `0`회 + 15분 5건 서킷 오픈 + `crawl_targets.auto_paused_reason`·`compliance_blocked_until_utc`(24h) 영속화 |
| S-07 | `SSRF` 스킴 · `HTTPS->HTTP` 다운그레이드 · 동일 오리진 금지 리다이렉트 · 27 CIDR 차단 | `file://`, `302 -> http://169.254.169.254/`, `https -> http`, 동일 오리진 `302 -> /admin/secret`, `fec0::1`, `3fff::1`, `64:ff9b::169.254.169.254` | 루프백 모의 서버는 허용하되 메타데이터·`fec0::1`·`3fff::1`·다운그레이드·동일 오리진 금지 리다이렉트 전수 차단 |
| S-08 | `ETag` / `304 Not Modified` 및 멱등 재실행 | 2회차 요청에 `If-None-Match` 일치 시 `304` 반환 | `not_modified_count >= 1`, 정본 테이블 중복 증가 `0`건, 4단계 실패 시 `ETag` 미저장 확인 |
| S-09 | `HTTP 429` + `Retry-After` 리스 반납 백오프 복구 | 초기 2회 `429 Retry-After` 후 3회차 `200` 반환 | `CLAIMED` 슬립 없이 `PENDING` 재스케줄링 후 3회차 정상 적재 + `dead_letter_jobs` `0`건 |
| S-10 | 1단계 `JSON-LD` 다중 오퍼 · 다중 통화 `Decimal` + 리뷰 PII 정제 | `schema.org` 다중 `Offer`(`USD`/`KRW`) + `Review(author, 본문 전화/이메일 포함)` | `extraction_stage='json_ld'`, `currency_code`/`*_minor` 정확 변환, 리뷰·번들·감사 `target_url` 내 PII `0`건 |
| S-11 | 2단계 선언형 정적 HTML 추출 + `<head>` `canonical` 정본 URL | `SelectorProfile v1` + HTTP `Link: rel="canonical"` 대상 상품·순위·리뷰 제공 | `extraction_stage='static_html'`, `canonical_url` 저장, 순위·리뷰 정상 적재 |
| S-12 | 3단계 `Playwright` 동적 CSR 렌더링 + 리소스 차단 | `dynamicRootMarker` 기반 JS 하이드레이션 전용 페이지(이미지·폰트·트래커 포함) | `extraction_stage='dynamic_browser'`, 이미지/트래커 차단 + `BrowserContext`·좀비 프로세스 누수 `0`건 |
| S-13 | 무음 가격 오염 · 통화 변동 · 가격 급변 격리 + 허용 헤더 번들 | `sale_price > list_price`, `USD -> KRW` 변동, `> 80%` 급변 + 비인가 커스텀 헤더(`X-Session-Id`)·`<input value>` 주입 | 정본 적재 `0`건 + `quarantined_records(bundle_id, platform_code)` + 허용 헤더 11종 외·PII·숨김 입력 `0`건 번들 생성 |
| S-14 | `v1 -> v2` 마크업 드리프트 복구 + `source_job_id` `bypass_http_cache` 백필 루프 | `v2` 마크업 변경(상품·순위 `keywordSource="job_meta"`·`ETag` 포함) -> 격리 -> `verify-repair` (`job_meta_jsonb` 조인) 승격 -> `POST /v1/runs/backfill` | `v1` 격리(`ETag` 미캐시) -> `job_meta_jsonb` 문맥으로 `verify-repair` 골든 회귀 통과 승격 -> `source_job_id` 조인·`ON CONFLICT DO NOTHING`으로 `keyword` 보존 `v2` 백필 정상 재적재 + `status='DONE'` URL 한정 `resolved_at_utc` 기록 |
| S-15 | `Playwright` 인증 프록시 · 팝업(`target="_blank"`)/`Worker`/교차 오리진 OOPIF · CDP `3xx` · 다중 `X-Robots-Tag` · `tdm-reservation` 재검사 | JS `fetch('http://169.254.169.254/')`, 동일 오리진 `fetch('/api/private/data')`, `<iframe src='/admin/secret'>`, 동일 오리진 `<iframe>` `302 -> allowed_redirect_hosts`, `<a/form target="_blank">` `302 -> /admin/secret`, `window.open('/admin/secret')`, Blob `new Worker`/`SharedWorker`(`WebSocket`/`EventSource`/`fetch`), 평문 HTTP `Upgrade: websocket`, 서버 `302 -> /admin/secret`, `new WebSocket('wss://...')`, 비443 `CONNECT`, `new RTCPeerConnection()`, 분할 헤더 `X-Robots-Tag: googlebot: nofollow` + `noindex`, 쉼표 결합 `tdm-reservation: 0, 1`, 동적 `<meta name="tdm-reservation" content="1">` | 컨텍스트별 `Proxy-Authorization` 격리·`context.route` (`frame.page != main_page` 및 비-메인 교차 오리진 즉시 차단)·`context.on("page")`·init script(`Worker`/`SharedWorker`/`window.open` 포함)·CDP `Fetch`(`302` 대상 및 비-메인 교차 오리진 `3xx` 미요청)·`header_values` 전수 + `while pending_response_checks` 드레인 배리어로 모든 SSRF·팝업·워커·OOPIF·금지 서브요청·분할 헤더·동적 유보 차단(적재 `0`건) |
| S-16 | 운영 제어 API 2단계 멱등성(`410` 정리 포함) · `GET /v1/dlq` 정제 · `DLQ` 재생 · `rollback` · `PATCH /v1/targets` | 동시 중복·교차 경로 `Idempotency-Key`, 만료 번들 `410` 재시도, `GET /v1/dlq` (`keyword` 유지·`token` 마스킹) -> `POST /v1/dlq/{id}/replay`, `POST /v1/profiles/{p}/rollback`, `PATCH /v1/targets/{p}` (`clearAutoPause`), 청크 `413` | `409 IDEMPOTENCY_IN_PROGRESS`/`CONFLICT`, `410` 후 `IN_PROGRESS` 잔류 `0`건, 신규 `DLQ_REPLAY` 생성(`23505` `0`건), `PROFILE_ROLLBACK`·`TARGET_CONFIG_UPDATED` 감사 및 `host_runtime_states` 초기화, 청크 `413 RFC 9457` 확인 |

---

## 4. 품질 통과 기준 (Verify)

- `L1` 순수 코어 (`crawl_forge.core`): 줄 커버리지 `>= 90%`, 분기 커버리지 `>= 85%`, `Hypothesis` 100예제 이상 무실패, `SanitizedReproBundleDto`·`product_reviews.body_excerpt`·`target_url` PII 누출 `0`건.
- 전체 프로젝트 (`crawl_forge`): 종합 줄·분기 커버리지 `>= 85%`.
- `L2` 실물 `PostgreSQL 18` 통합: 8워커 병렬 배치 `UPSERT` 500건 교착(`40P01`)·중복(`21000`) `0`건, 34개 보조 인덱스 기준 미인덱싱 외래 키 `0`건, `LIMIT effective_max_concurrency` 선점 + 리스 하트비트 + `crawl-forge-drainer` 단일 비행 잠금(`40000002`, 전용 연결 1 + 풀 `<= 3`)·고아 `RUNNING` 비만료 `CLAIMED` 즉시 회수(`resume_count < 2`)·`QUEUED` 컴플라이언스 재검증·FIFO 드레인 검증, 부모+자식 파티션 `compliance_audit_logs_YYYY_MM` `UPDATE`/`DELETE`/`TRUNCATE` 거부(`42501`) 확인, 6종 역할 최소 권한 및 5개 활성 `_a`(`LOGIN`)·5개 대기 `_b`(`NOLOGIN`) 비슈퍼유저(`rolsuper = FALSE` 및 `cloudsqlsuperuser` 존재 시 비멤버 단언) 확인.
- `L4` AST 변이 감사: 핵심 컴플라이언스·불변식 모듈(`robots.py`, `bot_documents.py`, `validator.py`, `url_normalizer.py`, `pii_redactor.py`) 변이 사멸률 `>= 80%`.
