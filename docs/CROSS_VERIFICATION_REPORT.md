---
title: crawl-forge 다회전 적대적 교차 검증 리포트
description: '3인 전문 감사 에이전트(컴플라이언스·프로토콜 / PostgreSQL 18·추출·API / 인프라·SRE·DevSecOps) 7회전 신규 무문맥 적대적 교차 검증 3/3 만장일치 GO 확정 및 215건 해소 원장'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 다회전 적대적 교차 검증 리포트

- **검증 대상 저장소**: `coralstay/crawl-forge` (애플리케이션 코드 `0`줄 설계 정본 저장소)
- **상위 설계 정본**: [DESIGN_SPEC.md](DESIGN_SPEC.md) · [API_CONTRACT.md](API_CONTRACT.md) · [TEST_STRATEGY.md](TEST_STRATEGY.md) · [CICD_STRATEGY.md](CICD_STRATEGY.md) · [RUNBOOK.md](RUNBOOK.md) · [IMPLEMENTATION_RISK_REGISTER.md](IMPLEMENTATION_RISK_REGISTER.md)
- **최종 판정**: **7차 신규 무문맥(Cold-Read) 3인 전원 만장일치 `GO` 확정 (`Critical 0`, `High 0`) — 1~7차 누적 215건(7차 잔여 Medium 3·Low 4 보강 포함) 전원 반영 완료 (`status: published`)**

---

## 1. 회전별 감사 요약표

| 회전 | 감사 방식 | 감사관 역할 (3인) | `Critical` | `High` | `Medium` | `Low` | 합계 | 판정 |
|---|---|---|---:|---:|---:|---:|---:|---|
| **1차** | 초안 v1 전수 적대적 감사 | Crawl Compliance & Protocol Auditor | 5 | 11 | 7 | 2 | 25 | `NO-GO` |
| **1차** | 초안 v1 전수 적대적 감사 | PostgreSQL 18 & Extraction Backend Auditor | 7 | 10 | 6 | 1 | 24 | `NO-GO` |
| **1차** | 초안 v1 전수 적대적 감사 | Infra SRE & DevSecOps Auditor | 7 | 8 | 4 | 2 | 21 | `NO-GO` |
| **1차 소계** | 원시 보고 합산 (교차 중복 포함) | 3인 전원 `NO-GO` | **19** | **29** | **17** | **5** | **70** | **`NO-GO`** |
| **2차** | v2 신규 무문맥(Cold-Read) 감사 | Crawl Compliance & Protocol Auditor | 1 | 5 | 5 | 1 | 12 | `NO-GO` |
| **2차** | v2 신규 무문맥(Cold-Read) 감사 | PostgreSQL 18, Extraction & API Auditor | 5 | 5 | 3 | 1 | 14 | `NO-GO` |
| **2차** | v2 신규 무문맥(Cold-Read) 감사 | Infra SRE & DevSecOps Auditor | 3 | 5 | 3 | 1 | 12 | `NO-GO` |
| **2차 소계** | 원시 보고 합산 (교차 중복 포함) | 3인 전원 `NO-GO` | **9** | **15** | **11** | **3** | **38** | **`NO-GO`** |
| **3차** | v3 신규 무문맥(Cold-Read) 감사 | Crawl Compliance & Protocol Auditor | 0 | 6 | 2 | 4 | 12 | `NO-GO` |
| **3차** | v3 신규 무문맥(Cold-Read) 감사 | PostgreSQL 18, Extraction & API Auditor | 0 | 4 | 4 | 5 | 13 | `NO-GO` |
| **3차** | v3 신규 무문맥(Cold-Read) 감사 | Infra SRE & DevSecOps Auditor | 3 | 5 | 3 | 1 | 12 | `NO-GO` |
| **3차 소계** | 원시 보고 합산 (교차 중복 포함) | 3인 전원 `NO-GO` | **3** | **15** | **9** | **10** | **37** | **`NO-GO`** |
| **4차** | v4 신규 무문맥(Cold-Read) 감사 | Crawl Compliance & Protocol Auditor | 0 | 2 | 3 | 2 | 7 | `NO-GO` |
| **4차** | v4 신규 무문맥(Cold-Read) 감사 | PostgreSQL 18, Extraction & API Auditor | 0 | 3 | 5 | 2 | 10 | `NO-GO` |
| **4차** | v4 신규 무문맥(Cold-Read) 감사 | Infra SRE & DevSecOps Auditor | 1 | 3 | 3 | 1 | 8 | `NO-GO` |
| **4차 소계** | 원시 보고 합산 (교차 중복 포함) | 3인 전원 `NO-GO` | **1** | **8** | **11** | **5** | **25** | **`NO-GO`** |
| **5차** | v5 신규 무문맥(Cold-Read) 감사 | Crawl Compliance & Protocol Auditor | 0 | 4 | 2 | 2 | 8 | `NO-GO` |
| **5차** | v5 신규 무문맥(Cold-Read) 감사 | PostgreSQL 18, Extraction & API Auditor | 0 | 3 | 2 | 2 | 7 | `NO-GO` |
| **5차** | v5 신규 무문맥(Cold-Read) 감사 | Infra SRE & DevSecOps Auditor | 0 | 3 | 3 | 1 | 7 | `NO-GO` |
| **5차 소계** | 원시 보고 합산 (교차 중복 포함) | **3인 전원 `Critical 0`** (`NO-GO`) | **0** | **10** | **7** | **5** | **22** | **`NO-GO`** |
| **6차** | v6 신규 무문맥(Cold-Read) 감사 | Crawl Compliance & Protocol Auditor | 0 | 1 | 2 | 2 | 5 | `NO-GO` |
| **6차** | v6 신규 무문맥(Cold-Read) 감사 | PostgreSQL 18, Extraction & API Auditor | 0 | 2 | 3 | 3 | 8 | `NO-GO` |
| **6차** | v6 신규 무문맥(Cold-Read) 감사 | Infra SRE & DevSecOps Auditor | 0 | 0 | 1 | 2 | 3 | **`GO`** |
| **6차 소계** | 원시 보고 합산 (교차 중복 포함) | **3인 전원 `Critical 0` · 인프라 `GO`** | **0** | **3** | **6** | **7** | **16** | **`NO-GO`** |
| **7차** | v7 신규 무문맥(Cold-Read) 최종 검증 | Crawl Compliance & Protocol Auditor | 0 | 0 | 1 | 2 | 3 | **`GO`** |
| **7차** | v7 신규 무문맥(Cold-Read) 최종 검증 | PostgreSQL 18, Extraction & API Auditor | 0 | 0 | 1 | 1 | 2 | **`GO`** |
| **7차** | v7 신규 무문맥(Cold-Read) 최종 검증 | Infra SRE & DevSecOps Auditor | 0 | 0 | 1 | 1 | 2 | **`GO`** |
| **7차 소계** | 원시 보고 합산 (교차 중복 포함) | **3인 전원 만장일치 `GO`** (`Critical 0`, `High 0`) | **0** | **0** | **3** | **4** | **7** | **`GO`** |
| **전체 누적** | 1~7차 21인(7회전 × 3인) 독립 감사 합산 | 최종 만장일치 `GO` (7차 보강 7건 포함 215건 반영) | **32** | **80** | **64** | **39** | **215** | **`GO`** |

---

## 2. 1차 적대적 교차 검증 해소 원장 (70건 전원 반영 -> v2)

### 2.1 크롤링 컴플라이언스 · 봇 문서 프로토콜 · SSRF (`COMP-01`~`COMP-25`, 25건)

| 식별자 | 심각도 | 핵심 결함 요약 | 설계 반영 위치 및 해소 내용 |
|---|---|---|---|
| `COMP-01` (`OPS-04` 중복) | `Critical` | Stage-3 `Playwright` Chromium이 Python `httpcore` SSRF 방어를 우회 | `DESIGN_SPEC` §3.7.5·§5.2, `TEST_STRATEGY` `S-15`: 로컬 SSRF 강제 포워드 프록시 + Chromium 보안 플래그 + `service_workers="block"` + `page.route` 허용목록 |
| `COMP-02` | `Critical` | `W3C TDMRep` 3계층 우선순위 역전 및 `tdmrep.json` 정수/불리언 타입 불일치 | `DESIGN_SPEC` §3.5, `TEST_STRATEGY` `S-04`: `CG-FINAL-tdmrep-20240510 §6.7` 정본 우선순위(`HTML <meta> > HTTP > tdmrep.json`) 교정, `tdm-policy` 하위 보존, `§6.1`/`§6.1.1` `location` 선형 매칭·엄격 정수 판별 |
| `COMP-03` | `Critical` | `RFC 9309` `/robots.txt` `HTTP 429` 전체 허용 오판 및 `401`/`403` 모순 | `DESIGN_SPEC` §3.1.5, `TEST_STRATEGY` `S-02`: `401/403/407/451` 즉시 차단, `429` `RFC 9309 §2.3.1.4` `Unreachable` (`DISALLOWED_ROBOTS_429`), 기타 비차단 `4xx`만 `Unavailable` 분리 |
| `COMP-04` | `Critical` | Python 3.14 `ip.is_global` 멀티캐스트·NAT64·IPv4-translated 통과, 포트 제한·Fail-Closed 부재 | `DESIGN_SPEC` §3.7.1·§3.7.3~4: 선차단 재귀 `is_public_routable_ip(ip)` + 26개 명시 CIDR 차단, `{80,443}` 포트 제한, Fail-Closed `CRAWL_FORGE_ALLOWED_TEST_HOSTS` (`testing` 루프백 한정) |
| `COMP-05` | `Critical` | `ReproBundle` `512 KiB` 비정제 원시 HTML 내 PII·숨김 토큰·저작물 유출 | `DESIGN_SPEC` §5.4, `TEST_STRATEGY` `S-13`: 컴플라이언스 차단 응답 번들 금지, 허용 헤더 11종 한정, 절단 전 HTML/JSON-LD/입력/PII 전처리 정제 후 `bundle_sha256` 봉인 |
| `COMP-06` | `High` | `sitemaps.org 0.9` 동일 오리진·디렉터리 경로 접두사 범위 검증 누락 | `DESIGN_SPEC` §3.2.1, `TEST_STRATEGY` `S-03`: `<sitemapindex>`·`<urlset>` 모두 `dirname_with_slash` 접두사 및 동일 오리진 강제(교차 호스트 `origin(U)==origin(T)` 포함), `DISALLOWED_SITEMAP_SCOPE` 감사 |
| `COMP-07` | `High` | `sitemap.xml` UTF-16 XXE 우회 및 `httpx` 투명 압축 해제 Gzip 폭탄 OOM | `DESIGN_SPEC` §3·§3.2.2: `defusedxml`/Expat 파서 수준 DTD 금지, 전 요청 공용 `aiter_raw()` + `zlib.decompressobj(max_length=65536)` `50 MiB` 하드 컷, `iterparse` 스트리밍 |
| `COMP-08` | `High` | `/robots.txt` 리다이렉트 재귀 교착, `>5`홉 Fail-Open, `200 text/html` Soft-404 허용 오판 | `DESIGN_SPEC` §3.1.5: `/robots.txt` 홉 비재귀 예외, `>5`홉 `DISALLOWED_ROBOTS_REDIRECT_LIMIT`, HTML Soft-404 `DISALLOWED_ROBOTS_INVALID_CONTENT` 보수 차단 |
| `COMP-09` | `High` | `RFC 9309` 빈 `Disallow:`, 예약 문자 퍼센트 인코딩 훼손, 중간 `$`, 쿼리·그룹 경계 누락 | `DESIGN_SPEC` §3.1.2~3: ABNF `in_rule_section`, 빈 `Disallow:` 등록 후 `*` 폴백 차단, 원시 `*`·말미 `$` 선토큰화, 비예약 ASCII만 디코딩(`%2A`/`%24` 리터럴 보존), `path[?query]` 정규화 옥텟 길이 비교 |
| `COMP-10` | `High` | Stage-3 렌더링 후 동적 `<meta>` 미검사, `503` 챌린지 재시도, WAF 인터스티셜 오승격 | `DESIGN_SPEC` §3.6·§5.1.4, `TEST_STRATEGY` `S-15`: 3.6절 차단 게이트를 4.2절 재시도보다 선행, Stage-3 렌더 후 응답·리다이렉트·DOM 전수 재평가, `dynamicRootMarker` 한정 승격 |
| `COMP-11` | `High` | 수동 `recaptcha.js` 오탐, `451`/로그인벽 누락, "연속 5건" 동시성 경합·비영속 서킷 | `DESIGN_SPEC` §3.6: `407`/`451`/로그인벽 명시, `200 OK` 인터스티셜 구조 결합 판정, 15분 누적 `>= 5` OR 연속 `>= 5` 통일, `origin_policies.compliance_blocked_until_utc`(24h) + `crawl_targets.auto_paused_reason` 영속화 |
| `COMP-12` | `High` | `HTTPS->HTTP` 다운그레이드, 교차 오리진 리다이렉트, `httpx` 쿠키/`trust_env`, 동기 `getaddrinfo` | `DESIGN_SPEC` §3.7.2~3: 전 홉 `REJECTED_HTTPS_DOWNGRADE`, `allowed_redirect_hosts` 제한·민감 헤더 제거, `trust_env=False`·무상태 쿠키, `asyncio` `loop.getaddrinfo` 5초 타임아웃 |
| `COMP-13` | `High` | `RFC 9309` `O(N × M)` 이차 복잡도 표기 및 규칙 총수·오버플로 방향 모호성 | `DESIGN_SPEC` §3.1.3: `O(N + M)` 시간·`O(1)` 공간 투포인터 선형 알고리즘, `N/M <= 2,048B`, `* <= 32`, `<= 10,000` 규칙, 초과 `Allow` 무시·초과 `Disallow`/총수 초과 시 `Disallow: /` |
| `COMP-14` | `High` | `RFC 3986` URL 길이 상한 부재(PG B-tree 2704B 크래시), IDNA/말미 점, `\` 파서 차이 | `DESIGN_SPEC` §4.1·§6.2: `<= 2,048B` 상한 + `normalized_url_sha256` 고유 키, IDNA2008 Punycode(IPv6 대괄호 예외) + 말미 `.` 제거, 원시 `\`·제어문자 즉시 거부 |
| `COMP-15` | `High` | `X-Robots-Tag` 다중 헤더 쉼표 결합 오탐, 콜론 지시어, `unavailable_after`/`nofollow`/`nosnippet` 누락 | `DESIGN_SPEC` §3.3.1, `TEST_STRATEGY` `S-05`: `get_list` 줄별+프록시 결합 렉서, 쉼표 포함 날짜·`max-snippet:<N>`·`nofollow`·`nosnippet` 강제 |
| `COMP-16` | `High` | `product_reviews.body_excerpt` 비정제 사용자 자유 텍스트 내 PII 저장 | `DESIGN_SPEC` §5.3, `TEST_STRATEGY` `S-10`: `crawl_forge.core.pii_redactor` 전처리 마스킹 후 절단·`review_fingerprint`·`SimHash`·저장 |
| `COMP-17` | `Medium` | `RFC 9309` `5xx` 폴백 문구 모순, `max-age=0` 폭주, 정책 TTL 결합, 듀얼 캐시 불일치 | `DESIGN_SPEC` §3.1.5·§6.2: `origin_policies` 단일 정본, `robots`/`tdm`/`llms` TTL 분리, `5xx`/`429` `<24h` 유지 vs `>=24h` 차단 분기, 기본 `3600s`·조건부 재검증 `60s` 하한 |
| `COMP-18` | `Medium` | `Crawl-Delay` 그룹 스코프·파싱·`>60s` 클램핑 모호성 및 동시성 중첩 | `DESIGN_SPEC` §3.1.4: 매칭 그룹 한정 스코프, 비음수 유한 소수 최댓값, `>60s` `DEFERRED_CRAWL_DELAY_EXCEEDED` 보류, `>0` 시 동시성 `1` 강제 |
| `COMP-19` | `Medium` | `sitemap.xml` `<lastmod>` W3C Datetime 부분 형식·시간대 혼합·미래 날짜 독점 | `DESIGN_SPEC` §3.2.3: 전체 W3C Datetime UTC 정규화, 미래 `<lastmod>` `now_utc` 클램핑, `NULLS LAST` 결정론 정렬 |
| `COMP-20` | `Medium` | `/llms.txt` `robots.txt` 선행 누락, `512 KiB`/Soft-404/`Base URL:` 검증·스키마 부재 | `DESIGN_SPEC` §3.4: `robots.txt` 허용 후 조회, `512 KiB`·`text/markdown`/`text/plain`·H1 검증, `Base URL:` 동일 오리진/SSRF 검증, 오리진 단위 한정·`<=64` URL 상한 고정 스키마 |
| `COMP-21` | `Medium` | `<link rel="canonical">` HTTP `Link:`·상대 경로·충돌·금지 경로 및 `product_snapshots` 누락 | `DESIGN_SPEC` §3.3.2·§6.2: HTTP `Link:` + `<head><link>` 토큰 파싱, 최종 URL 기준 해석·§4.1 정규화, 충돌/`robots` 금지 시 폴백, `product_snapshots.canonical_url` 추가 |
| `COMP-22` | `Medium` | `RFC 3986` 빈 경로·`%XX`·`+`/`%20`·`ref` 과도 제거·세션 파라미터·사전/사후 파라미터 수 | `DESIGN_SPEC` §4.1: 원시 `&`/`=` 분할·원시 비ASCII `%XX` 인코딩, `ref` 플랫폼별 설정 이동, `jsessionid`/`phpsessid`/`_ga` 전역 제거, 원시 `<=64` + 제거 후 `<=12` |
| `COMP-23` (`DB-14`/`OPS-16` 중복) | `Medium` | `DESIGN_SPEC` §6.4 vs `API_CONTRACT` §4 오류 코드·감사 enum 불일치 | `DESIGN_SPEC` §6.5, `API_CONTRACT` §4: 역할별 3분할 enum(`21` / `10` / `15`종) 통일 |
| `COMP-24` | `Low` | `curated-book-list.md`가 예고한 `정보통신망법`·`약관규제법`·`부정경쟁방지법` 경계 누락 | `DESIGN_SPEC` §1.4·§6.2 #1: 4대 법령 공학 경계(비법률자문 고지 포함) 및 `tos_reviewed_at_utc` `CHECK` 게이트 명시 |
| `COMP-25` (`DB-24`/`OPS-07`/`OPS-19` 중복) | `Low` | 미존재 `CROSS_VERIFICATION_REPORT.md` 링크·조기 `GO` 표기·`RUNBOOK 4.4절` 오인용 | 본 문서 생성, 전 문서 상태 동기화, `case-studies.md` `CS-02`/`CS-05`/`CS-11` 절 번호 교정 |

### 2.2 `PostgreSQL 18` · 동시성 · 3단계 추출 · API 계약 (`DB-01`~`DB-24`, 24건)

| 식별자 | 심각도 | 핵심 결함 요약 | 설계 반영 위치 및 해소 내용 |
|---|---|---|---|
| `DB-01` (`OPS-12` 중복) | `Critical` | `POST /v1/dlq/{dlqId}/replay` `UQ (run_id, url)` `23505` 충돌 및 `crawlforge_api_ro` 권한 모순 | `DESIGN_SPEC` §6.2~§6.3, `API_CONTRACT` §2.1·§3.2: 신규 `DLQ_REPLAY` `crawl_runs` + 신규 `crawl_jobs` 생성, `dead_letter_jobs`에 `replayed_run_id`/`replayed_job_id`/`replay_reason` 추가, `api_ro_role`(순수 `SELECT`)과 `api_control_role` 분리 및 전 테이블 `GRANT` 매트릭스 명시 |
| `DB-02` | `Critical` | `api_idempotency_keys` 동시 진행 중 경합, 외부 I/O 중 트랜잭션 점유, 경로 매개변수 충돌 | `DESIGN_SPEC` §6.2·§6.4, `API_CONTRACT` §3.2.6: `PK (idempotency_key)` + `lock_token` 2단계 프로토콜(`IN_PROGRESS` + `locked_until_utc` 60s -> `COMPLETED`), 경로 포함 해시, `409 IDEMPOTENCY_IN_PROGRESS` (`Retry-After: 2`) |
| `DB-03` | `Critical` | 배포 의존 3개월 파티션 3개월 후 `23514` 장애 폭탄 및 중복 `snapshot_month` 프루닝 파괴 | `DESIGN_SPEC` §6.2·§6.4, `CICD_STRATEGY` §3.2 #8: `snapshot_month` 제거 후 `snapshot_bucket TIMESTAMPTZ` 직접 파티셔닝, 월간 독립 `crawl-forge-migrator` 스케줄(`[현재-1, 현재+6]`), `CrawlForgePartitionHeadroomLow` 경보 |
| `DB-04` | `Critical` | `quarantined_records` `bundle_id`·`platform_code` 누락 및 30일 만료·변조 응답 미정의 | `DESIGN_SPEC` §6.2 #13, `API_CONTRACT` §3.1·§3.2·§4: `bundle_id UUIDv7` (`UQ`)·`platform_code` (`FK`+인덱스)·`target_url`·`resolved_at_utc`·`resolved_by_run_id` 추가, 플랫폼 불일치 `404`, 만료 `410 BUNDLE_EXPIRED`, 해시 불일치 `500 BUNDLE_INTEGRITY_MISMATCH` |
| `DB-05` (`OPS-13` 중복) | `Critical` | `crawl_jobs` 120초 리스 < 180초 재시도, 펜싱 토큰 부재 좀비 덮어쓰기, 독성 URL 무한 OOM 루프 | `DESIGN_SPEC` §4.2·§6.2 #6·§6.4: 백오프 슬립 금지(리스 즉시 반납 `PENDING` 재스케줄), 선점 시 `lease_token` 발급 + `attempt_count` 원자 증가, 모든 갱신 `lease_token` 펜싱, 분리 경계 좀비 리퍼(`max_attempts` 초과 시 `DEAD` + `UQ job_id` DLQ) |
| `DB-06` | `Critical` | `product_snapshots` `*_krw` 하드코딩으로 다중 통화(`KRW`/`JPY`/`USD`) 모순 | `DESIGN_SPEC` §5.1·§6.2 #8, `API_CONTRACT` §3.3, `RUNBOOK` §3.5: `list_price_minor`/`sale_price_minor` + `currency_code CHAR(3) CHECK (IN ('KRW','JPY','USD'))` 전면 통일 |
| `DB-07` (`OPS-16` 중복) | `Critical` | 미들웨어 순서(`RequestSizeLimit` 외곽 배치·인증 전 속도 제한 DoS) 및 청크 본문 상한 누락 | `API_CONTRACT` §2.2: `SecurityHeaders -> CorrelationId -> ProblemDetails -> RequestSizeLimit(Content-Length+ASGI receive 청크) -> EdgeIpRateLimit(인메모리 IP 해시) -> ApiKeyAuth -> PerKeyRateLimit(계층+슬롯 해시+IP)` 재정렬 |
| `DB-08` | `High` | `dead_letter_jobs.run_id` 부분 인덱스 FK 감사 실패, 중복 `ix_crawl_jobs_run_id`, `ix_crawl_jobs_claimable` 정렬 불일치 | `DESIGN_SPEC` §6.2: 비부분 `ix_dlq_run_id` 추가, 중복 `ix_crawl_jobs_run_id` 제거, `ix_crawl_jobs_claimable`을 `(run_id, priority DESC, job_id ASC, next_attempt_at_utc) WHERE status='PENDING'`으로 교정 |
| `DB-09` (`OPS-21` 중복) | `High` | `GET /v1/products`·`/v1/runs`·`/v1/rankings` 키셋 페이지네이션 및 파티션 프루닝 결함 | `DESIGN_SPEC` §6.2, `API_CONTRACT` §3.1: `/v1/products` 불투명 `(snapshotBucket, id)` 커서 + 기본 30일 경계 + 복합 인덱스, `/v1/runs` `(startedAtUtc, runId)` 커서 + 전역 인덱스, `/v1/rankings` `afterRank`/`nextAfterRank`·nullable `snapshotBucket` |
| `DB-10` | `High` | `ON CONFLICT` 배치 내 중복 `21000` 크래시, 로케일 정렬 불일치, `crawl_runs` 핫-로우 잠금 경합 | `DESIGN_SPEC` §6·§6.4: `C.UTF-8` 내장 로케일, 배치 내 사전 중복 제거 + 4테이블 정규 정렬 키 + `IS DISTINCT FROM`, 잡 단위 카운트 후 `crawl_runs` 종료 시 1회 집계 |
| `DB-11` | `High` | Stage-1 `JSON-LD` 다중 오퍼·정가 부재·`Decimal`, `SelectorProfile` 스키마, 운영 골든 픽스처 저장소 누락 | `DESIGN_SPEC` §5.1·§5.4·§6.2 #3: 다중 `Offer`/`AggregateOffer`/`Decimal` 최소 단위/`list_price_inferred`/교차 단계 ID 우선순위 명시, CSS 한정 `SelectorProfile` JSON 스키마, `golden_fixtures` 테이블 + `CRAWL_FORGE_GOLDEN_BUCKET_URI` 추가 |
| `DB-12` | `High` | `ABNORMAL_PRICE_SWING` 전 파티션 스캔·통화 변경·최초 관측·플랫폼 단위 과도한 예외 플래그 | `DESIGN_SPEC` §5.3·§6.2 #9~10: `product_latest_prices` 단조 `O(1)` 배치 조회(+ 과거 백필 30일 조회), 최초 관측 통과·통화 변동 `INVARIANT_CURRENCY_CHANGE`, SKU별 만료 `price_swing_overrides` 테이블 도입 |
| `DB-13` | `High` | `DEGRADED_DRIFT` 분모(`304`·페이지 vs 레코드), `0` 나눗셈, 소규모 배치 맹점, 종료 상태 우선순위 | `DESIGN_SPEC` §5.3: 1~3단계 진입 페이지 단위 일치, 연속 정수 교차곱 공식(`>=5 & >10% OR >50%`), `FAILED > ABORTED_COMPLIANCE > DEGRADED_DRIFT > COMPLETED` 우선순위 확정 |
| `DB-14` | `High` | 16종 vs 12종 오류 코드 모순 및 감사 테이블 `CHECK` 제약 혼재 | `DESIGN_SPEC` §6.5, `API_CONTRACT` §4: 역할별 3분할 enum(`21` / `10` / `15`종) 및 `RATE_LIMIT_EXCEEDED` 단일화 |
| `DB-15` (`OPS-10` 중복) | `High` | `compliance_audit_logs` `TRUNCATE` 우회, 무한 성장, 비-`run_id` 인덱스 부재 | `DESIGN_SPEC` §6.2 #14: 부모 `FOR EACH ROW` + 부모·모든 자식 파티션별 `BEFORE UPDATE OR DELETE OR TRUNCATE FOR EACH STATEMENT` 트리거, `created_at_utc` 월별 파티셔닝, `ix_compliance_audit_decision_created` 및 `platform_created` 추가 |
| `DB-16` | `High` | `origin_policies` `robots` 규칙 미보관, 네트워크 타임아웃 `CHECK` 거부, `crawl_targets` 1:1 결합 | `DESIGN_SPEC` §3.1.5·§6.2 #4: `robots_raw_text`(<=500KiB)·`robots_rules_jsonb`·`robots_fetch_outcome`·`robots_fetched_at_utc`·nullable `robots_http_status` 추가, `crawl_targets` FK 분리 |
| `DB-17` (`OPS-10` 중복) | `High` | `RUNBOOK` §3.5 대사 SQL #4 수학적 성립 불가(`UPSERT` 재실행 오차·`run_id` 부재) | `DESIGN_SPEC` §6.2, `RUNBOOK` §3.5: `last_run_id`/`created_at_utc`·삽입/갱신 카운터 분리 및 `pg_export_snapshot()` 2세션 동기화 매니페스트 100% 대사 |
| `DB-18` | `Medium` | `pg_advisory_xact_lock` 1인자/2인자 혼용, `hashtext()` 불안정, 중복 프로필 버전 `23505` 미매핑 | `DESIGN_SPEC` §6.4, `API_CONTRACT` §4: 2인자 `(ns, key)` 통일 + `target_lock_id INT4 IDENTITY`, 프로필 승격/롤백 `crawl_targets FOR UPDATE`, `409 PROFILE_VERSION_CONFLICT` 매핑 |
| `DB-19` | `Medium` | `simhash_hex` B-tree 해밍 거리 검색 불가 및 PII 배제 `review_fingerprint` 미정의 | `DESIGN_SPEC` §5.3·§6.2 #12: `simhash_64 BIGINT` + 부호 오프셋 16비트 4개 생성 LSH 밴드 인덱스, `external_review_id` 우선 `review_fingerprint` 규약 명시 |
| `DB-20` | `Medium` | `API_CONTRACT` 구체 `DTO` 필드 스키마 누락 및 `RUNBOOK` `snake_case` 불일치 | `API_CONTRACT` §3.3, `RUNBOOK` §3: 조회·제어 14종 응답 `DTO` 전체 필드·타입·널 허용 `camelCase` 정의 및 `RUNBOOK` 용어 정렬 |
| `DB-21` (`OPS-05` 중복) | `Medium` | `/metrics` vs 단명 워커·일일 백업 지표 관측 단절 및 `backup_runs` 부재 | `DESIGN_SPEC` §6.2 #17, `CICD_STRATEGY` §3.1: `backup_runs` 테이블 + 5분 `crawl-forge-metrics-pusher`(GMP) + `crawl-forge-api /metrics` 30초 캐시 노출 |
| `DB-22` | `Medium` | `ALLOW_PRIVATE_HOSTS=true`가 `S-07` `169.254.169.254` SSRF 검증을 무력화 | `DESIGN_SPEC` §3.7.4, `TEST_STRATEGY` §3: 루프백 `(ip, port)` 한정 `CRAWL_FORGE_ALLOWED_TEST_HOSTS`로 교체해 테스트 중에도 메타데이터·사설 대역 실물 차단 |
| `DB-23` | `Medium` | `http_cache_entries`/`api_idempotency_keys` TTL 정리 잡 부재 및 `crawl_targets` 수정 경로 부재 | `DESIGN_SPEC` §6.3, `API_CONTRACT` §3.2.5, `RUNBOOK` §1: 일간 `crawl-forge-housekeeper` 잡 + `PATCH /v1/targets/{platformCode}` 감사 제어 API 추가 |
| `DB-24` | `Low` | `12` vs `13` 테이블 수, 열 이름 오기(`llms_metadata_json`, `next_at_utc`), 누락 열·FK·절 인용 | 전 문서 `19`개 물리 테이블·`33`개 보조 인덱스·정규 열 이름(`llms_metadata_jsonb`, `next_attempt_at_utc`) 100% 정렬 |

### 2.3 인프라 · SRE · DevSecOps · 저장소 위생 (`OPS-01`~`OPS-21`, 21건)

| 식별자 | 심각도 | 핵심 결함 요약 | 설계 반영 위치 및 해소 내용 |
|---|---|---|---|
| `OPS-01` | `Critical` | `Cloud Run` vs `Kubernetes`/`Argo` 배포 토폴로지 이원화 및 `Redis`/`migrator` 이미지 미정의 | `DESIGN_SPEC` 헤더·§1.2, `CICD_STRATEGY` §1~2: 정본 GCP `Cloud Run Service` + 5종 `Cloud Run Jobs` + `Cloud Scheduler` + `Cloud SQL` 단일화, `crawl-forge-worker@sha256` 진입 명령 분리, `deploy/k8s-reference/`는 선택 자가 호스팅 프로필로 격리 |
| `OPS-02` | `Critical` | 관리형 `Redis` + `GKE` 포함 시 `Infracost <= $35/월` 수학적 달성 불가 | `DESIGN_SPEC` §7.2: 관리형 `Redis`·`GKE` 제외 및 `PostgreSQL 18 UNLOGGED` 조율 테이블 2종 대체, 항목별 월 추정 `$15.00~$29.00` 표로 `$35/월` 가드레일 실증 |
| `OPS-03` | `Critical` | `RUNBOOK` §1 비밀 선주입 vs DB 생성 닭-달걀 부트스트랩 교착 | `RUNBOOK` §1: 4단계 순차 부트스트랩(기반·Private IP DB·6종 런타임 SA -> 비밀·초기 서명 이미지 -> 컴퓨트·마이그레이터·비슈퍼유저 SQL 롤 -> 카나리·경보·스케줄러 가동) |
| `OPS-04` | `Critical` | `Playwright` Chromium SSRF 우회 (`COMP-01`과 교차 확인) | `DESIGN_SPEC` §3.7.5·§5.2, `TEST_STRATEGY` `S-15`: 로컬 SSRF 포워드 프록시 + WebRTC/QUIC 차단 10종 플래그 + init script + 최소 권한 SA + K8s 참조 `NetworkPolicy` |
| `OPS-05` | `Critical` | `PromQL` 7종이 산문(유효 수식 0건), 단명 잡 수집 경로 부재, `429` `1분` vs `10분` 모순 | `CICD_STRATEGY` §3.1~3.2, `DESIGN_SPEC` §4.2: 5레이블 9종 지표 레지스트리 + 5분 `metrics-pusher`(GMP) + 실행 가능 `PromQL` 8종 + `429` `10분` 통일 |
| `OPS-06` | `Critical` | `source-header lint --strict .` 15건 실패(`status: active` `S001` 14건 + `.pytest_cache/README.md` `H001`) | 전 파일 `source-header` 정본 상태(`review` + `reviewers:`, `GO` 시 `published`) 적용, `AGENTS.md` §2.2 교정, 잔여 캐시 삭제 |
| `OPS-07` | `Critical` | 미존재 `docs/CROSS_VERIFICATION_REPORT.md` 깨진 링크 및 조기 `GO` 주장 모순 | 본 문서 생성, 전 문서 상태를 정직하게 동기화 |
| `OPS-08` | `High` | `/health/ready`·`/metrics`가 마스터 `X-Api-Key`를 요구해 프로브 장애·키 과다 권한·회전 시 경보 마비 | `DESIGN_SPEC` §7.1, `API_CONTRACT` §2.1, `RUNBOOK` §2.2: `CRAWL_FORGE_PROBE_KEY` 및 `CRAWL_FORGE_METRICS_TOKEN` 분리, `ci-deployer`의 마스터 키 접근 금지 |
| `OPS-09` | `High` | `migrator` 회전 누락, Redis 단일 비밀번호 중단, PG 이중 롤 미정의, 비밀 버전 고정·백업 계정/버킷 누락 | `DESIGN_SPEC` §6.3·§7.1, `RUNBOOK` §1~§2: 10종 비밀 고정 숫자 버전 바인딩, 비슈퍼유저 `_a`/`_b` 이중 로그인 + 7일 롤백 유예, `migrator` 회전 절차, 전용 `crawlforge_backup_role` + 보존 잠금 `CRAWL_FORGE_BACKUP_BUCKET_URI`, 관리형 Redis 제거 |
| `OPS-10` | `High` | `pg_dump`/`pg_restore` 대사 4번 오류, `TRUNCATE` 트리거 누락, `--exit-on-error`/`--lock-wait-timeout` 누락 | `DESIGN_SPEC` §6.2 #14, `RUNBOOK` §3.5: 부모+자식 `TRUNCATE` 트리거 추가, `pg_export_snapshot()` 동기화 매니페스트 대사, `pg_restore -U crawlforge_migrator --exit-on-error --no-owner --no-privileges`, `--lock-wait-timeout=60000` |
| `OPS-11` | `High` | `DEGRADED_DRIFT` 백필 시 `ETag`/`304` 캐시 오염, 백필 API 부재, 해결 상태 추적 누락 | `DESIGN_SPEC` §4.2·§6.2 #13, `API_CONTRACT` §3.2.4, `RUNBOOK` §3.3: 4단계 통과 후에만 `ETag` 기록, `POST /v1/runs/backfill` (`bypassHttpCache: true`), `quarantined_records.resolved_at_utc`/`resolved_by_run_id` 추가 |
| `OPS-12` | `High` | `DLQ` 재생 `23505` 충돌 및 `crawlforge_api_ro` 쓰기 모순 (`DB-01`과 교차 확인) | `DESIGN_SPEC` §6.2~§6.3, `API_CONTRACT` §3.2.3: 신규 `DLQ_REPLAY` 실행 생성 및 `api_ro`/`api_control` 역할 분리 |
| `OPS-13` | `High` | `Playwright` `PID 1` 좀비 미회수, 독성 URL 무한 OOM 루프, 재활용 주기 환경 변수 부재 | `DESIGN_SPEC` §5.2·§6.4·§7.1, `RUNBOOK` §3.4: `tini` `PID 1`, 선점 시 `attempt_count` 원자 증가 + `DEAD` 격리, `CRAWL_FORGE_BROWSER_RECYCLE_PAGES`·`CRAWL_FORGE_PLAYWRIGHT_TIMEOUT_MS` 추가 |
| `OPS-14` | `High` | `WIF` CEL 조건·40자 Action SHA·최소 `permissions`·Argo CRD 스키마·`uv.lock` `pip-audit`·`.trivyignore` 정책 누락 | `CICD_STRATEGY` §2·§2.1: 공유 프로바이더+4종 exact `principalSet`, 40자 SHA 고정, 최소 `permissions`, `deploy/schemas/` 벤더링, `uv export --frozen` `pip-audit`, 최대 14일 티켓 만료 `.trivyignore` |
| `OPS-15` | `High` | `sync_references.py` Python 3.9 `datetime.UTC` 크래시, 리다이렉트 SSRF, `ruff` 34건 오류, git·타임아웃·디렉터리 삭제 결함 | `references/sync_references.py`: `timezone.utc`, `SafeHttpsRedirectHandler` + 26-CIDR 선차단 `is_public_routable_ip` + 스트리밍 `zlib` 해제, `TimeoutExpired` 처리, `git` 보안 플래그(`http.followRedirects=false` 포함)·`--`, `ruff` `0`건·Python 3.9/3.14 실증 통과 |
| `OPS-16` | `Medium` | 미들웨어 순서·보안 헤더 누락·오류 코드명 불일치 (`DB-07`/`DB-14`와 교차 확인) | `API_CONTRACT` §2.2·§4: 미들웨어 재정렬 및 `RATE_LIMIT_EXCEEDED` 단일화 |
| `OPS-17` | `Medium` | Gate 3 `PostgreSQL`/Playwright 캐시 누락 및 Dependabot PR `cost-pr` 실패 | `CICD_STRATEGY` §2·§2.1: Gate 3 `PostgreSQL 18` 서비스+Playwright 캐시+`--disable-dev-shm-usage`, Dependabot `cost-pr` 오프라인 가드레일 상시+`infra/**` 분기 |
| `OPS-18` | `Medium` | `rollback.yml` `<= 20초` 비현실 SLA, 실행 중 잡 미취소, `RUNBOOK` 직접 운영 SQL 의존 | `CICD_STRATEGY` §2, `API_CONTRACT` §3.2, `RUNBOOK` §3.1~3.2·§3.6: 명령 `<= 20초`/종단 `<= 3분` SLA 명확화, `gcloud run jobs executions cancel`, `PATCH /v1/targets/{platformCode}`·`POST /v1/profiles/{platformCode}/rollback` 신설 |
| `OPS-19` | `Medium` | `references/README.md` 비아스키 박스 문자, `case-studies.md` 깨진 절 인용 3건, `12` vs `13` 테이블 수 | `references/README.md` 순수 아스키 트리 교체, `case-studies.md` 교정, 전 문서 `19`개 물리 테이블 통일 |
| `OPS-20` | `Low` | 잔여 캐시(`.coverage`/`.pytest_cache` 등), `.gitignore` 누락 패턴, `sync_references.py` 경로 재지정 부재 | 잔여 캐시 삭제, `.gitignore` 확장, `sync_references.py` 환경 변수 재지정·`--allow-missing-local` 지원 |
| `OPS-21` | `Low` | `GET /v1/products` 비경계 쿼리의 파티션 프루닝 저하 (`DB-09`와 교차 확인) | `API_CONTRACT` §3.1, `DESIGN_SPEC` §6.2: 기본 30일 기간 제한 + `(snapshotBucket, id)` 복합 키셋 커서 |

---

## 3. 2차 신규 무문맥(Cold-Read) 교차 검증 해소 원장 (38건 전원 반영 -> v3)

### 3.1 크롤링 컴플라이언스 · 프로토콜 · SSRF (`R2-COMP-01`~`R2-COMP-12`, 12건)

| 식별자 | 심각도 | 핵심 결함 요약 | v3 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R2-COMP-01` | `Critical` | Stage-3 Playwright WebRTC UDP/QUIC 비프록시 우회, `page.route` `3xx` 미호출, `CONNECT` 다운그레이드, 렌더 후 재검사 불완전 | `DESIGN_SPEC` §3.7.5·§5.1.4·§5.2, `TEST_STRATEGY` `S-15`: `--force-webrtc-ip-handling-policy=disable_non_proxied_udp`·`--disable-quic` 등 10종 플래그 + `RTCPeerConnection` 차단 init script + `ssrf_proxy` 컨텍스트별 허용 호스트·평문 `http://` 다운그레이드 차단·IP 고정 소켓 + 렌더 후 응답/리다이렉트 체인/최종 `page.url`/DOM 전수 재검사 |
| `R2-COMP-02` | `High` | `httpx` 동일 오리진 리다이렉트 시 `robots.txt`·`tdmrep.json` 재평가 및 `If-None-Match` 제거 누락 | `DESIGN_SPEC` §3.7.2, `TEST_STRATEGY` `S-07`: 동일·교차 오리진 불문 모든 리다이렉트 홉에서 URL 검증·다운그레이드·로그인 경로·`robots.txt`·`tdmrep.json`·조건부 헤더 제거 6단계 전수 재실행 |
| `R2-COMP-03` | `High` | Python 3.14 실증: `fec0::/10` 통과 및 `ipv4_mapped`/`sixtofour`/`teredo` 조기 반환으로 `2002::/16`·`2001::/32` 차단 우회 | `DESIGN_SPEC` §3.7.3, `references/sync_references.py`, `TEST_STRATEGY` L1: `is_site_local`·26개 CIDR(`fec0::/10`·`::ffff:0:0:0/96` 추가)을 언래핑 전에 선평가(Python 3.9/3.14 실증 통과) |
| `R2-COMP-04` (`R2-DB-03` 중복) | `High` | `/robots.txt` `407`/`451`/WAF 4xx Fail-Open 모순 + 24h 초과 장애 시 `origin_policies` `CHECK` `23514` 크래시 | `DESIGN_SPEC` §3.1.5·§6.2 #4: 상태 분류 전 3.6절 차단 선행, `robots_fetched_at_utc` 추가 및 `CHECK (robots_expires_at_utc <= robots_fetched_at_utc + INTERVAL '24 hours')` 교정 |
| `R2-COMP-05` (`R2-OPS-05` 중복) | `High` | `<sitemapindex>` 경로 범위·교차 호스트 `origin(U)==origin(T)`·`dirname` 말미 `/` 누락 + 비사이트맵 `aiter_raw` 미적용 + `sync_references.py` live gzip 폭탄 | `DESIGN_SPEC` §3·§3.2.1, `references/sync_references.py`: `<sitemapindex>`/`<urlset>` 모두 `dirname_with_slash` 및 `origin(T)` 강제, 전 `httpx` 요청 공용 `aiter_raw()` + `Accept-Encoding: gzip, identity`, `sync_references.py` `zlib.decompressobj` 스트리밍 해제(20 MiB 폭탄 실증 차단) |
| `R2-COMP-06` | `High` | `W3C TDMRep` `float(1.0)` 통과, 이중 HTTP 헤더 `"0, 1"` Fail-Open, `§6.6`(PDF) 오인용, `tdmrep.json` 예외/오류 미정의 | `DESIGN_SPEC` §3.5·§6.5: `type(val) is int and val in (0, 1)`, `get_list("tdm-reservation")` 보수적 `"1"` 우선, `§6.1`/`§6.1.1` 인용 교정, `robots.txt` 예외 및 `DISALLOWED_TDM_UNREACHABLE` 추가 |
| `R2-COMP-07` | `Medium` | `RFC 9309` 빈 `Disallow:`·`Crawl-Delay:` 뒤 타 봇 `User-Agent:` 그룹 병합 모호성 | `DESIGN_SPEC` §3.1.2: `in_rule_section` 불리언 상태 명시(`Allow:`/`Disallow:` 빈 값/`Crawl-Delay:` 시 `True` -> 다음 `User-Agent:` 새 그룹 개시) |
| `R2-COMP-08` | `Medium` | `X-Robots-Tag` 쉼표 포함 `unavailable_after` 날짜 절단, `max-snippet:<N>` 미적용, `<head>` 한정 누락 | `DESIGN_SPEC` §3.3.1~2: 상태 기반 렉서(`RFC 822`/`2822` 쉼표 날짜 + 프록시 결합 지원), `min(300, max_snippet)` 절단, `<head>` 한정 및 정본 URL §4.1 정규화 필수 |
| `R2-COMP-09` | `Medium` | `RFC 3986` `parse_qsl` (`keep_blank_values`) `+` 훼손 모순, 원시 비ASCII `%XX` 누락, IPv6 대괄호 IDNA 오류 | `DESIGN_SPEC` §4.1: 원시 `&`/`=` 직접 분할, `>0x7F` UTF-8 대문자 `%XX` 인코딩, 잘못된 `%` 거부, `[::1]` IPv6 IDNA 예외 처리 |
| `R2-COMP-10` | `Medium` | `quarantined_records`/`compliance_audit_logs.target_url` 민감 쿼리 노출, 번들 10헤더 차단 목록 허점, 절단 전 미정제 | `DESIGN_SPEC` §5.4·§6.2 #13~14: 공용 URL 쿼리 정제 전 테이블 적용, 11개 안전 헤더 허용 목록(Allowlist), `512 KiB` 절단 전 `<style>`/`<svg>`/주석/`mailto:`/`<input>`/리뷰 텍스트 전처리 정제 |
| `R2-COMP-11` | `Medium` | `tos_reviewed_at_utc` DB `CHECK` 부재, `compliance_blocked_until_utc` 기간 및 백필 차단 누락 | `DESIGN_SPEC` §3.6·§6.2 #1, `API_CONTRACT` §3.2.4~5: `is_mock_target` + `CHECK (NOT enabled OR is_mock_target OR tos_reviewed_at_utc IS NOT NULL)`, 24시간 차단 기간 명시, `backfill`/`PATCH`/`worker` 전수 강제 |
| `R2-COMP-12` | `Low` | 상품 페이지마다 `origin_policies.llms_metadata_jsonb` 갱신 시 비대화·행 잠금 경합 | `DESIGN_SPEC` §3.4: 오리진 수준 탐색(`/llms.txt`·루트 페이지)으로 한정 및 `<= 64` URL · `<= 64 KiB` 상한 강제 |

### 3.2 `PostgreSQL 18` · 동시성 · 추출 · API (`R2-DB-01`~`R2-DB-14`, 14건)

| 식별자 | 심각도 | 핵심 결함 요약 | v3 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R2-DB-01` (`R2-OPS-07` 중복) | `Critical` | `api_rate_limit_windows` `api_ro` 권한 `42501` 충돌 및 `bucket_key` 계층 미분리로 조회가 제어 한도 잠금 | `DESIGN_SPEC` §6.2 #19·§6.3, `API_CONTRACT` §2.1~2.2: 인증 전 엣지·`/health/ready`·`/metrics`는 인메모리(DB 쓰기 `0`), 인증 후 `/v1/*` 속도 제한은 `api_control`로 `read:`/`bundle:`/`control:` 계층 접두사 분리(`GET` 핸들러 본체는 `api_ro` 유지) |
| `R2-DB-02` (`R2-OPS-03` 중복) | `Critical` | `backup_role` 시퀀스 `SELECT` 누락(`pg_dump 42501`) 및 `pg_export_snapshot()` 미사용 스냅샷 불일치 | `DESIGN_SPEC` §6.3, `RUNBOOK` §3.5: 전 시퀀스 `USAGE, SELECT` + 기본 권한 부여, 2세션 `pg_export_snapshot()` + `pg_dump --snapshot=<id> --no-unlogged-table-data` + 테이블별 숫자 PK `MAX(<pk_col>)` 대사 |
| `R2-DB-03` (`R2-COMP-04` 중복) | `Critical` | `origin_policies` `robots_expires_at_utc <= robots_last_success_at_utc + 24h` 24h 초과 장애 시 `23514` 크래시 | `DESIGN_SPEC` §3.1.5·§6.2 #4: `robots_fetched_at_utc NOT NULL` 추가 및 `<= robots_fetched_at_utc + INTERVAL '24 hours'` 교정, `robots_unreachable_since_utc` 등 누락 열 전수 명시 |
| `R2-DB-04` | `Critical` | `PK (endpoint_key, idempotency_key)`가 교차 경로 재사용(`S-16`) 미탐지 + `lock_token` 부재 지연 덮어쓰기 | `DESIGN_SPEC` §6.2 #16·§6.4, `API_CONTRACT` §3.2.6: `PK (idempotency_key)`, `endpoint_key` 포함 해시, `lock_token UUID` 펜싱 열 추가, 사전 거절 `4xx`/`5xx` 즉시 정리 |
| `R2-DB-05` | `Critical` | `host_runtime_states.active_leases` 단순 카운터가 워커 `OOMKilled` 시 영구 누수·교착 | `DESIGN_SPEC` §4.2·§6.2 #18: 45초 자기 치유 만료 맵 `active_leases_jsonb` (`<lease_uuid> -> <expires_at_epoch>`)로 교체 |
| `R2-DB-06` (`R2-OPS-06` 중복) | `High` | `compliance_audit_logs` `FOR EACH STATEMENT` 트리거 자식 파티션 미전파 + 스키마 전역 `ALTER DEFAULT PRIVILEGES` 권한 누수 | `DESIGN_SPEC` §6.2 #14·§6.3·§6.4, `RUNBOOK` §1·§3.5: 부모 `FOR EACH ROW` + 부모·자식별 `FOR EACH STATEMENT` 개별 부착, `ALTER DEFAULT PRIVILEGES`는 `backup_role` 한정 및 파티션 생성 시 테이블 계열별 명시 `GRANT`/`REVOKE` |
| `R2-DB-07` | `High` | `crawl_jobs` 전역 `SKIP LOCKED`가 플랫폼 잠금 우회, `crawl_runs.resolve_quarantined_run_id`·`crawl_jobs` 열 누락 | `DESIGN_SPEC` §6.2 #5~6·인덱스 #3/#6·§6.4: `run_id = $run_id` 필터 + 인덱스 `(run_id, priority DESC, job_id ASC, next_attempt_at_utc)`, `resolve_quarantined_run_id` + 비부분 FK 인덱스(총 33종), 잡별 카운터·`job_meta_jsonb` 명시 |
| `R2-DB-08` | `High` | `product_latest_prices` `ON CONFLICT` 과거 백필 역행 덮어쓰기 및 미래 가격 오비교 | `DESIGN_SPEC` §5.3 #8·§6.4: `(platform_code, external_product_id)` 정렬 + 단조 조건 `EXCLUDED.last_snapshot_bucket >= target.last_snapshot_bucket`, 과거 백필은 `product_snapshots` 30일 범위 조회 |
| `R2-DB-09` (`R2-OPS-04` 중복) | `High` | 경보 #6 `WORKER_OOM_OR_LEASE_EXPIRED`의 DB 백엔드 저장소·열 부재 | `DESIGN_SPEC` §6.2 #18·§6.4, `CICD_STRATEGY` §3.1: `host_runtime_states.lease_expired_window_jsonb` (15분 윈도) 추가 및 좀비 리퍼 원자 갱신 |
| `R2-DB-10` (`R2-OPS-11` 중복) | `High` | `GET /v1/dlq`·`GET /v1/targets`·`GET /v1/profiles`·`POST /v1/profiles/{p}/rollback` 누락, `clearAutoPause` `host_runtime_states` 미초기화, 제어 응답 DTO 누락 | `API_CONTRACT` §2.1·§3.1~3.3, `DESIGN_SPEC` §6.3·§6.5, `RUNBOOK` §3: 조회 3종·프로필 롤백 제어 API 신설, `clearAutoPause` 시 `host_runtime_states` 초기화 + 열 권한 부여, 14종 `DTO`·HTTP 상태 코드 완비 |
| `R2-DB-11` (`R2-OPS-10` 중복) | `Medium` | `DEGRADED_DRIFT` 및 경보 #2의 `5 <= attempted <= 7` 사각지대(최대 80% 격리 누락) | `DESIGN_SPEC` §5.3, `CICD_STRATEGY` §3.2 #2: `attempted < 5` 가드 제거한 연속 공식(`>=5 & >10% OR >50%`)으로 통일 |
| `R2-DB-12` (`R2-OPS-10` 중복) | `Medium` | `crawl_forge_latest_run_*`가 `RUNNING` 중 0으로 요동치고 `DLQ_REPLAY`로 드리프트 경보 소거 | `CICD_STRATEGY` §3.1: `run_type IN ('SCHEDULED','BACKFILL') AND status != 'RUNNING'` 최신 종료 실행 한정 |
| `R2-DB-13` | `Medium` | `backfill`/`dlq/replay` 파티션 누락 오류 미매핑 및 `QUEUED` 상태 부재로 비동기 트리거 교착 | `DESIGN_SPEC` §6.2 #5, `API_CONTRACT` §3.2.3~4·§4: `crawl_runs` `QUEUED` 상태 추가, 양 엔드포인트 파티션 사전 검증(`400 VALIDATION_ERROR`), `resolveQuarantinedRunId` 미지정 시 시드 규칙 명시 |
| `R2-DB-14` | `Low` | `simhash_band` `SMALLINT` 22003 오버플로, `target_lock_id` `INT4`, `reviewsUpdatedCount`, `ix_quarantined_run_id`, 추출 규칙명·시도 횟수 문구 7건 | `DESIGN_SPEC` §4.2·§5.1·§6.2·§6.5, `API_CONTRACT` §3.3: `((...) - 32768)::SMALLINT`, `INTEGER GENERATED ALWAYS AS IDENTITY`, `reviewsUpdatedCount`, `(run_id, id DESC)` 등 7건 일괄 교정 |

### 3.3 인프라 · SRE · DevSecOps · 스크립트 (`R2-OPS-01`~`R2-OPS-12`, 12건)

| 식별자 | 심각도 | 핵심 결함 요약 | v3 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R2-OPS-01` | `Critical` | `RUNBOOK` §1 Phase 3 `crawl-forge-migrator` 실행 시 잡·이미지가 Phase 4에 생성되는 역전 교착 + 런타임 SA 누락 | `RUNBOOK` §1: 6종 런타임 SA Phase 1 추가, 초기 서명 `@sha256` 이미지 Phase 2 푸시, Phase 3 `infra/phase2-compute`(스케줄러 `paused=true`) 생성 직후 `migrator` 실행, Phase 4 카나리·경보·스케줄러 가동 |
| `R2-OPS-02` | `Critical` | `google_sql_user`로 런타임 `_a`/`_b` 생성 시 `cloudsqlsuperuser` 자동 부여 및 `terraform.tfstate` 비밀번호 노출 | `DESIGN_SPEC` §6.3, `RUNBOOK` §1: `google_sql_user`는 `crawlforge_migrator` 1개만(`password_wo`+`ignore_changes`), 10개 런타임 `_a`/`_b` 계정은 `migrator` SQL로 `NOSUPERUSER NOCREATEDB NOCREATEROLE` 생성 및 `cloudsqlsuperuser = FALSE` 단언 |
| `R2-OPS-03` (`R2-DB-02` 중복) | `Critical` | `backup_role` 시퀀스 권한 누락(`42501`) 및 `pg_export_snapshot()` 부재 | `DESIGN_SPEC` §6.3, `RUNBOOK` §3.5: 시퀀스 `USAGE, SELECT` 부여 + 2세션 `pg_export_snapshot()` + `pg_dump --snapshot=<id>` 동기화 |
| `R2-OPS-04` (`R2-DB-09` 중복) | `High` | 미선언 지표 열(`robots_unreachable_since_utc`, `WORKER_OOM_OR_LEASE_EXPIRED`), Alert #8 `absent()`·`table_name` 레이블 누락, GCP 경보 엔진 미예산 | `DESIGN_SPEC` §6.2 #4/#18·§7.2, `CICD_STRATEGY` §3.1~3.2: 누락 열 추가, 5레이블 허용, Alert #8 `LEFT JOIN`+3테이블 `absent()`, 5분 `crawl-forge-metrics-pusher` + Cloud Monitoring GMP 예산 반영(`$15~$29/월`) |
| `R2-OPS-05` (`R2-COMP-05` 중복) | `High` | `sync_references.py` `gzip.decompress` 5 GiB OOM 폭탄, `EOFError`/`zlib.error` 미포획, `git http.followRedirects`, `ProxyHandler` | `references/sync_references.py`: 스트리밍 `zlib.decompressobj` + `(OSError, EOFError, zlib.error)` 포획 + `ProxyHandler({})` + `-c http.followRedirects=false` + per-entry `try/except` DNS 검증(Python 3.9/3.14 실증 통과) |
| `R2-OPS-06` (`R2-DB-06` 중복) | `High` | `compliance_audit_logs` 문장 트리거 자식 파티션 미보호 | `DESIGN_SPEC` §6.2 #14·§6.4, `TEST_STRATEGY` L2, `RUNBOOK` §3.5: 부모 `ROW` + 부모·자식별 `STATEMENT` 트리거 부착 및 양쪽 `42501` 검증 |
| `R2-OPS-07` (`R2-DB-01` 중복) | `High` | Cloud SQL Public IP (`Checkov CKV_GCP_60` 위반), `db-f1-micro` 연결 고갈, 인증 전 DB 속도 제한 쓰기 | `DESIGN_SPEC` §7.2, `API_CONTRACT` §2.1~2.2: Private IP (`ipv4_enabled=false`, `require_ssl=true`) + Direct VPC Egress (`PRIVATE_RANGES_ONLY`), `max_connections=40`·`max_instances=2` 연결 예산표(`<=28/40`), 인메모리 엣지 속도 제한 |
| `R2-OPS-08` | `High` | WIF CEL `missing key`/`.startsWith()` 약화, `deploy.yml` `contents: read`/`attestations: read` 누락, `terraform apply` 라이브 이미지 역행 | `CICD_STRATEGY` §2·§2.1: 공유 프로바이더(`repository_id`+`ref`) + 4종 exact `principalSet`, 누락 권한 추가, `lifecycle { ignore_changes = [image, traffic, ...] }` 소유권 경계 명시 |
| `R2-OPS-09` | `Medium` | `DESIGN_SPEC` 헤더·§1.2 버킷 `2종` vs §7.1~7.2 `3종` 불일치 | `DESIGN_SPEC` 헤더·§1.2: 런타임 GCS 버킷 3종(`repro-bundles`, `golden-fixtures`, `backups`) 일원화 |
| `R2-OPS-10` (`R2-DB-11`/`R2-DB-12` 중복) | `Medium` | `DEGRADED_DRIFT` `5..39` 사각지대 및 `DLQ_REPLAY` 경보 소거 | `DESIGN_SPEC` §5.3, `CICD_STRATEGY` §3.1~3.2: 연속 공식 및 `SCHEDULED`/`BACKFILL` 종료 실행 필터 적용 |
| `R2-OPS-11` (`R2-DB-10` 중복) | `Medium` | `0%` 카나리 실패 문구, 회전 후 `prev-stable` 롤백 깨짐, `clearAutoPause` 미초기화, `pg_restore -U` 누락 | `CICD_STRATEGY` §2, `RUNBOOK` §2.3·§3.5, `API_CONTRACT` §3.2.5: 카나리/승격 태그 정교화, `_a`/`_b` 7일 유예, `host_runtime_states` 초기화, `pg_restore -U crawlforge_migrator` 명시 |
| `R2-OPS-12` | `Low` | 본문 유니코드 화살표 3건, `sync_references.py` 비멱등 심볼릭 링크 재생성·`reviewers` 불일치 | `DESIGN_SPEC`·`official-docs.md` `->` 통일, `sync_references.py` 동일 대상 링크 생략·`reviewers` 3인 통일 |

---

## 4. 3차 신규 무문맥(Cold-Read) 교차 검증 해소 원장 (37건 전원 반영 -> v4)

### 4.1 크롤링 컴플라이언스 · 프로토콜 · SSRF (`R3-COMP-01`~`R3-COMP-12`, 12건)

| 식별자 | 심각도 | 핵심 결함 요약 | v4 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R3-COMP-01` | `High` | Stage-3 `Playwright` 동일 오리진 `fetch`/`XHR`/`<iframe>` 및 서버 `3xx` 리다이렉트의 `robots.txt`·`TDMRep`·`X-Robots-Tag`·§3.6 차단 우회 | `DESIGN_SPEC` §3.7.5·§5.1.4, `TEST_STRATEGY` `S-15`: `page.route("**/*")` 전 서브요청 URL·`robots.txt`·`tdmrep.json` 사전 게이트, CDP `Fetch` (`requestStage="Response"`) 서버 `3xx` 선차단, `page.on("response")` 전 `document`/`iframe`/`fetch`/`xhr` 응답 상태·헤더 전수 재검사 |
| `R3-COMP-02` | `High` | Stage-3 `ssrf_proxy` WebSocket (`ws://`/`wss://`)·비443 `CONNECT` 터널링 및 컨텍스트 간 다중화 격리 미정의 | `DESIGN_SPEC` §3.7.5·§5.2, `TEST_STRATEGY` `S-15`: `CONNECT` 포트 `{443}` 한정(테스트 예외 포트만 허용), `Upgrade: websocket` 차단 + `route_web_socket`·`WebSocket`/`EventSource` init script 차단, 컨텍스트별 임시 1회용 `Proxy-Authorization` (`ctx_id:nonce`) 바인딩 |
| `R3-COMP-03` | `High` | `/.well-known/tdmrep.json` 리다이렉트 무한 재귀 및 `robots.txt` 예외 문구 모순 | `DESIGN_SPEC` §3.5, `TEST_STRATEGY` `S-04`: `tdmrep.json` 홉 비재귀(`>5` 홉·교차 오리진·비200/비404/비JSON 즉시 `DISALLOWED_TDM_UNREACHABLE`), `robots.txt` 선행 면제 조건 명확화 |
| `R3-COMP-04` (`R3-OPS-01` 중복) | `High` | `references/sync_references.py` Python 3.9 다중 멤버 gzip 무한 루프·OOM, `flush(tail_budget)` 오용, 절단 gzip 무음 통과 | `references/sync_references.py`: `_decompress_one_gzip_member` `decompressor.eof` 검증 루프 도입, `flush(tail_budget)` 제거, 절단 스트림 `EOFError` 강제(Python `3.9.6`·`3.14.11` `tracemalloc` 피크 `<= 49 KiB` 실증) |
| `R3-COMP-05` | `High` | `RFC 3986` `remove_dot_segments` 선행으로 `/catalog/%2e%2e/admin/secret` 경로 탈출 우회 | `DESIGN_SPEC` §4.1, `TEST_STRATEGY` L1·`S-01`·`S-03`: `RFC 3986 §6.2.2.2` 비예약 ASCII `%XX` (`%2e` -> `.`) 디코딩을 `§6.2.2.3` `remove_dot_segments`보다 반드시 선행하도록 순서 고정 |
| `R3-COMP-06` | `High` | `W3C TDMRep` 프록시 결합 헤더 `tdm-reservation: 0, 1` 및 Playwright `response.headers` 병합 Fail-Open 우회 | `DESIGN_SPEC` §3.5·§5.1.4, `TEST_STRATEGY` L1·`S-04`·`S-15`: `get_list`/`await response.header_values("tdm-reservation")`의 각 원소를 쉼표 분할·트림 후 단일 토큰이라도 `"1"`이면 보수적 차단 |
| `R3-COMP-07` | `Medium` | `DISALLOWED_TDM_UNREACHABLE` 상태 매트릭스 불완전 및 `tdmrep.json` 규칙 수·길이 상한 누락 | `DESIGN_SPEC` §3.5: `404`/`410`만 `unset`으로 두고 그 외 비200(`400/405/429/5xx`)·타임아웃·비JSON·`>5` 홉을 `DISALLOWED_TDM_UNREACHABLE`로 명시, 규칙 `<= 10,000`건·`location <= 2,048B`·`* <= 32` 상한 강제 |
| `R3-COMP-08` | `Medium` | `/robots.txt` `< 24h` 장애 폴백 캐시 TTL이 `RFC 9309 §2.4` 24시간 상한 초과 가능 | `DESIGN_SPEC` §3.1.5: 장애 시 `retry_ttl = 15분`으로 폴백 만료를 `min(robots_fetched_at_utc + 15분, robots_last_success_at_utc + 24시간)`으로 클램핑해 24시간 상한 초과 원천 차단 |
| `R3-COMP-09` | `Low` | `origin_policies.robots_fetch_outcome` `CHECK` 열거형과 비403 §3.6 차단 코드 불일치 | `DESIGN_SPEC` §3.1.5·§6.2 #4: 모든 §3.6 하드 차단(`401/403/407/451`/로그인/WAF)을 `robots_fetch_outcome='BLOCKED_FORBIDDEN'`으로 통일 기록하고 세부 판정은 `compliance_audit_logs`에 보존 |
| `R3-COMP-10` | `Low` | `sync_references.py` `3fff::/20` (`RFC 9637`) 누락 및 `validate_https_url` 제어문자·공백·`\` 미거부 | `DESIGN_SPEC` §3.7.3, `references/sync_references.py`, `TEST_STRATEGY` L1·`S-07`: 27개 CIDR(`3fff::/20` 추가), 제어문자(`<=0x1F`/`0x7F`)·공백·`\` 즉시 거부(`ruff`·Python 3.9/3.14 실증) |
| `R3-COMP-11` | `Low` | PII 쿼리 정제 `keyword` 오손, 보존 `Link`/`TDM-Policy` 헤더 쿼리 및 `DeadLetterJobDto.normalizedUrl` 노출 | `DESIGN_SPEC` §5.4, `API_CONTRACT` §3.3, `TEST_STRATEGY` `S-16`: 정확·구분자 경계 토큰 일치(`keyword` 보존), `Link`/`TDM-Policy` 헤더 및 `DeadLetterJobDto.normalizedUrl` API 직렬화 시 정제 공통 적용 |
| `R3-COMP-12` | `Low` | `Crawl-Delay` 및 `sitemaps.org` 프로토콜 세부 문구 정밀화 | `DESIGN_SPEC` §3.1.4·§3.2.1: 소수 표기·오리진 정규화 경계 문구 정합화 |

### 4.2 `PostgreSQL 18` · 동시성 · 추출 · API (`R3-DB-01`~`R3-DB-13`, 13건)

| 식별자 | 심각도 | 핵심 결함 요약 | v4 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R3-DB-01` | `High` | 미스케줄 좀비 리퍼, 워커 `OOMKilled` 시 고아 `RUNNING` 실행 및 `run_id` 한정 선점 하 영구 고립 `PENDING` 잡 | `DESIGN_SPEC` §1.2·§6.2 #5·§6.4·§7.2, `TEST_STRATEGY` L2: 5분 주기+온디맨드 `Cloud Run Job crawl-forge-drainer` (`--mode=reap-and-drain`) 도입, `crawl_runs.resume_count` (`0..2`) 추가, 활성 잠금 시 만료 리스 회수·무잠금 시 고아 `RUNNING` 재개/종료·`QUEUED` FIFO 드레인 완비 |
| `R3-DB-02` | `High` | 드리프트 지표 SQL 필터 `status != 'RUNNING'`이 미실행 `QUEUED` 백필을 매칭해 Alert #2 마비 | `CICD_STRATEGY` §3.1: `status IN ('COMPLETED','DEGRADED_DRIFT','ABORTED_COMPLIANCE','FAILED') AND finished_at_utc IS NOT NULL` 엄격 종료 상태 필터로 교체 |
| `R3-DB-03` (`R3-OPS-07` 중복) | `High` | Phase 3 부트스트랩 비밀번호 동기화 모순(`sa-migrator` 런타임 DSN 미접근 및 대기 `_b` `LOGIN` 생성) | `DESIGN_SPEC` §6.3·§7.1, `RUNBOOK` §1, `TEST_STRATEGY` L2: `sa-migrator`에 6종 DB DSN scoped `secretAccessor` 부여, 활성 `_a`는 `LOGIN`·대기 `_b`는 `NOLOGIN` 생성 및 `--sync-role-passwords` 명시 |
| `R3-DB-04` (`R3-OPS-04` 중복) | `High` | `dlq/replay`·`runs/backfill`의 `--run-id` 컨테이너 오버라이드가 `roles/run.invoker`에서 `403` 실패 | `DESIGN_SPEC` §1.2·§6.4, `API_CONTRACT` §3.2.3~4, `RUNBOOK` §1: `sa-api` (`roles/run.invoker`)는 컨테이너 오버라이드 없이 `crawl-forge-drainer`를 트리거해 DB `QUEUED` FIFO 드레인 수행 |
| `R3-DB-05` | `Medium` | 대상 컴플라이언스 사전 검증 `409` 미매핑 및 `LEFT JOIN origin_policies` `NULL <= now()` 3치 논리 버그 | `API_CONTRACT` §3.2.3~4: `LEFT JOIN origin_policies` + `(compliance_blocked_until_utc IS NULL OR compliance_blocked_until_utc <= now())` 명시 및 사전 검증 실패를 `400 VALIDATION_ERROR`로 통일 |
| `R3-DB-06` | `Medium` | `runs/backfill` (`resolveQuarantinedRunId`) 시 순위 `job_meta_jsonb` 유실, 정제 URL 오염·`23505` 중복, 소속 미검증 | `DESIGN_SPEC` §6.2 #13·인덱스 #27, `API_CONTRACT` §3.2.4, `TEST_STRATEGY` `S-14`: `quarantined_records.source_job_id` FK+비부분 인덱스(`ix_quarantined_source_job`, 총 34종) 추가, 원본 `crawl_jobs` 조인 복원 + `ON CONFLICT DO NOTHING` + 소속 불일치 `404` / 미해결 0건 `400` |
| `R3-DB-07` | `Medium` | `worker_role`의 `crawl_targets.updated_at_utc` 열 권한 및 테이블 정의 누락 | `DESIGN_SPEC` §6.2 #1·§6.3: `crawl_targets.updated_at_utc TIMESTAMPTZ NOT NULL DEFAULT now()` 추가 및 `worker_role` `UPDATE (enabled, auto_paused_reason, updated_at_utc)` 부여 |
| `R3-DB-08` | `Medium` | `api_idempotency_keys` 2단계에서 `410 BUNDLE_EXPIRED` 미정리 및 커밋 전 `COMPLETED` vs `jobExecutionTriggered` 인과 불일치 | `DESIGN_SPEC` §6.4, `API_CONTRACT` §3.2.3~4·§3.2.6·§3.3, `TEST_STRATEGY` `S-16`: 사전 거절 정리 목록에 `410` 추가, `QUEUED` 영수증 커밋 후 최선 노력 `drainer` 트리거로 인과 정렬(`jobExecutionTriggered` 제거 -> `status: 'QUEUED'`) |
| `R3-DB-09` | `Low` | `DESIGN_SPEC` §5.3 #8의 구 인덱스 번호 `#14` 잔존 | `DESIGN_SPEC` §5.3 #8: SKU 30일 백필 조회 인덱스를 `#15 (ix_product_snapshots_sku_keyset)`로 교정 |
| `R3-DB-10` | `Low` | `API_CONTRACT` §2.1 일괄 `limit 1..200` vs §3.1 개별 라우트 상한 불일치 | `API_CONTRACT` §2.1: 라우트별 상한은 3.1절 기준 참조로 정렬 |
| `R3-DB-11` | `Low` | `crawl_jobs.next_attempt_at_utc` nullability 및 `verify-repair` `promoteOnPass=false` 시 골든 추가 부작용 | `DESIGN_SPEC` §6.2 #6, `API_CONTRACT` §3.2.1: `NOT NULL DEFAULT now()` 명시, `promoteOnPass=false` 드라이런 시 `addBundleToGoldenFixtures` 무시(DB·버킷 쓰기 `0`건) |
| `R3-DB-12` | `Low` | `price_swing_overrides` 등록 경로 및 만료 행 정리 권한 부재 | `DESIGN_SPEC` §6.2 #10·§6.3: `crawl-forge migrate --upsert-swing-override` CLI 관리, `api_control_role` `SELECT` 축소, `housekeeper_role` `SELECT, DELETE` 부여 |
| `R3-DB-13` | `Low` | 다중 실행 연결 예산 여유 및 `RUNBOOK` §3.3 `quarantined_records.resolvedAtUtc` 명칭 혼용 | `DESIGN_SPEC` §7.2, `RUNBOOK` §3.3: `drainer` (`<=4`) 포함 평시 `<=24/40`·카나리 `<=29/40` 예산 재계산, `GET /v1/failures/quarantined` `resolvedAtUtc` (`quarantined_records.resolved_at_utc`) 교정 |

### 4.3 인프라 · SRE · DevSecOps · 스크립트 (`R3-OPS-01`~`R3-OPS-12`, 12건)

| 식별자 | 심각도 | 핵심 결함 요약 | v4 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R3-OPS-01` (`R3-COMP-04` 중복) | `Critical` | `references/sync_references.py` Python 3.9.6 다중 멤버 gzip 무한 루프·OOM 및 절단 gzip 무음 통과 | `references/sync_references.py`: `_decompress_one_gzip_member` `decompressor.eof` 검증으로 해결(Python `3.9.6`·`3.14.11` 200멤버 피크 `<= 49 KiB`, 절단 스트림 `EOFError` 실증) |
| `R3-OPS-02` | `Critical` | Cloud SQL `require_ssl = true` (mTLS 강제)가 Direct Private IP `psycopg 3` 접속을 차단하고 `Checkov CKV_GCP_6`와 충돌 | `DESIGN_SPEC` §7.2, `CICD_STRATEGY` §2, `RUNBOOK` §1: `ssl_mode = "ENCRYPTED_ONLY"` + `sslmode=verify-ca` + `sslrootcert` 채택 및 `checkov:skip=CKV_GCP_6` 사유·근거 주석 억제 명시 |
| `R3-OPS-03` | `Critical` | `google_cloud_run_v2_job`에 잘못된 `lifecycle { ignore_changes }` 경로(`template[0].containers[0].image`, `traffic`) 지정 | `CICD_STRATEGY` §2.1, `RUNBOOK` §1: 서비스(`[template[0].containers[0].image, traffic, client, client_version]`)와 잡(`[template[0].template[0].containers[0].image, client, client_version]`, `traffic` 제거) 분리 명시 |
| `R3-OPS-04` (`R3-DB-04` 중복) | `High` | `sa-api` `--run-id` 오버라이드 `403` 및 `Cloud Scheduler` 5종 잡 호출용 SA 부재 | `DESIGN_SPEC` §1.2, `CICD_STRATEGY` §1, `RUNBOOK` §1: 0-오버라이드 `crawl-forge-drainer` 도입 + 6종 스케줄러 전용 `sa-scheduler` (`roles/run.invoker`) 추가 + 미사용 `roles/cloudsql.client` 제거 |
| `R3-OPS-05` | `High` | `ci-rollback`의 잡 갱신·레지스트리·`actAs`·`attestations` 권한 누락 및 직전 워커 `@sha256` 포인터 부재 | `CICD_STRATEGY` §2·§2.1, `RUNBOOK` §1·§3.6: `release-metadata` 버킷(`releases/worker-prev-stable.json`) 선기록, `ci-rollback`에 `roles/run.admin`·`artifactregistry.reader`·6종 실행 SA `serviceAccountUser`·`objectViewer`·`attestations: read` 부여 및 6종 잡 일괄 복귀 |
| `R3-OPS-06` | `High` | 공유 WIF OIDC `principalSet`의 이중 속성 `AND` 불가 및 비-환경 워크플로 `assertion.environment` CEL `missing key` | `CICD_STRATEGY` §2.1: `"attribute.workflow_env" = "assertion.job_workflow_ref + '::' + (has(assertion.environment) ? assertion.environment : 'none')"` 복합 CEL 매핑 및 4종 단일 속성 `principalSet` URI 확정 |
| `R3-OPS-07` (`R3-DB-03` 중복) | `High` | 부트스트랩 `_a`/`_b` 동기화 모순 및 Private IP 전용 Cloud SQL에서 운영자 직접 SQL 회전 불가 | `RUNBOOK` §1·§2.3: `sa-migrator` 6종 DSN scoped `secretAccessor`, Direct VPC 내부 `crawl-forge-migrator --sync-role-passwords` / `--rotate-role` / `--deactivate-slot`, `crawlforge_migrator`는 컨트롤 플레인 `gcloud sql users set-password` 회전 |
| `R3-OPS-08` | `High` | 5분 `metrics-pusher` 주기와 PromQL 5분 룩백 충돌(`for` 리셋·`absent()` 플래핑) 및 GMP 메트릭 타입 매핑 미정의 | `CICD_STRATEGY` §3.1~3.2: `prometheus.googleapis.com/<metric_name>/gauge` (`prometheus_target` 고정 레이블) 명시 및 8종 경보 전체 `last_over_time(...[15m])` / `absent_over_time(...[15m])` 래핑 |
| `R3-OPS-09` | `Medium` | `pg_restore -U crawlforge_migrator --exit-on-error`가 `COMMENT ON SCHEMA public`에서 중단 | `DESIGN_SPEC` §7.2, `RUNBOOK` §3.5: `pg_dump --no-comments` 추가 및 복원 전 `CREATE DATABASE ... OWNER crawlforge_migrator` · `ALTER SCHEMA public OWNER TO crawlforge_migrator` 명시 |
| `R3-OPS-10` | `Medium` | `google_cloud_run_v2_service` `template.scaling.max_instance_count = 2`는 리비전당 상한이라 카나리 중첩 시 연결 예산 침식 | `DESIGN_SPEC` §1.2·§7.2, `RUNBOOK` §1: 서비스 상한 `scaling.max_instance_count = 3` + 리비전 상한 `template.scaling.max_instance_count = 2` 명시(평시 `<=24/40`, 카나리 피크 `<=29/40`) |
| `R3-OPS-11` | `Medium` | Cloud Run `allUsers` 인그레스 Checkov 충돌 및 `GET /metrics` `Authorization: Bearer` 헤더 충돌 | `DESIGN_SPEC` §7.1~7.2, `API_CONTRACT` §2.1, `CICD_STRATEGY` §2·§3.1, `RUNBOOK` §2.2: `/metrics` 인증을 `X-Metrics-Token`으로 변경하고 `allUsers` 인그레스 Checkov 억제 근거 명시 |
| `R3-OPS-12` | `Low` | 최초 배포 `prev-stable` 태그 가드 및 `ci-drift-reader` 명시적 읽기 전용 IAM 역할 목록 누락 | `CICD_STRATEGY` §2·§2.1, `RUNBOOK` §1: 최초 배포 시 `prev-stable` 생략·`worker-prev-stable.json` 초기화 가드 및 `ci-drift-reader` 최소 읽기 역할 9종(`secretAccessor` 제외) 명시 |

---

## 5. 4차 신규 무문맥(Cold-Read) 교차 검증 해소 원장 (25건 전원 반영 -> v5)

### 5.1 크롤링 컴플라이언스 · 프로토콜 · SSRF (`R4-COMP-01`~`R4-COMP-07`, 7건)

| 식별자 | 심각도 | 핵심 결함 요약 | v5 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R4-COMP-01` | `High` | Stage-3 Playwright `window.open()` 팝업, `Worker`/`SharedWorker`, 교차 사이트 OOPIF 및 평문 HTTP `Upgrade:` 우회 | `DESIGN_SPEC` §3.7.5·§5.2, `TEST_STRATEGY` `S-15`: `context.route("**/*")` 전환 및 교차 사이트 비-메인 `iframe`/`document` `abort()`, `Worker`/`SharedWorker`/`window.open` init script 차단 + `context.on("page")` 팝업 즉시 종료, `ssrf_proxy` 평문 HTTP `Upgrade:`/`Connection: upgrade` `403` 차단 |
| `R4-COMP-02` | `High` | Stage-3 Playwright `response.headers` 쉼표 결합으로 `X-Robots-Tag`/`TDM-Policy` 훼손 및 미대기 `page.on("response")` 경합 | `DESIGN_SPEC` §3.3.1·§3.5·§5.1.4, `TEST_STRATEGY` `S-15`: `x-robots-tag`/`tdm-reservation`/`tdm-policy`/`link` 전수 `await response.header_values(...)` 강제 및 `pending_response_checks` `await asyncio.gather(...)` 배리어 필수화 |
| `R4-COMP-03` | `Medium` | `sync_references.py` `headers.get("Content-Encoding")`이 다중·중첩 `Content-Encoding` 누락 | `references/sync_references.py`: `headers.get_all("Content-Encoding")` 전수 쉼표 분할 검사(단일 `identity`/`gzip` 외 즉시 거부, Python 3.9.6/3.14.11 실증) |
| `R4-COMP-04` | `Medium` | `sync_references.py` `HTTPRedirectHandler` 무제한 `fp.read()` OOM 및 Python 3.9.6 `HTTP 308` 미지원 | `references/sync_references.py`: `SafeHttpsRedirectHandler.http_error_302` (`301/303/307/308` 별칭)에서 `fp.close()` 즉시 수행 및 자체 안전한 `GET` 요청 생성(민감 헤더 제거, Python 3.9.6/3.14.11 실증) |
| `R4-COMP-05` | `Medium` | 불변 `compliance_audit_logs.detail`에 미정제 `tdm-policy` URL 영구 노출 | `DESIGN_SPEC` §3.5·§5.4·§6.2 #14: `compliance_audit_logs.detail`에 기록되는 `tdm-policy` 등 모든 URL에 `INSERT` 전 공용 쿼리 정제 강제 |
| `R4-COMP-06` | `Low` | `ReproBundle` DOM 리뷰 작성자 마스킹이 `page_type == "review"`에 한정되어 상품 내장 리뷰 누출 가능 | `DESIGN_SPEC` §5.4: `page_type IN ("review", "product")` 모두에서 내장 리뷰 작성자·본문 리프 `[TEXT_REDACTED]` 적용 |
| `R4-COMP-07` | `Low` | `sync_references.py` macOS에서 비정규 8진수/16진수/단일정수 IPv4 리터럴(`0177.0.0.1` 등) 통과 | `references/sync_references.py`: `_reject_noncanonical_ipv4_hostname` 선검증으로 8진수·16진수·단축 IPv4 즉시 거부(Python 3.9.6/3.14.11 실증) |

### 5.2 `PostgreSQL 18` · 동시성 · 추출 · API (`R4-DB-01`~`R4-DB-10`, 10건)

| 식별자 | 심각도 | 핵심 결함 요약 | v5 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R4-DB-01` | `High` | `drainer` 고아 실행 회수 시 비만료 `CLAIMED` 누락 및 활성 리퍼의 종료 실행 미필터(`ABORTED_COMPLIANCE` 오탐) | `DESIGN_SPEC` §6.4: ① 활성 리퍼 `JOIN crawl_runs WHERE r.status='RUNNING'` 한정 + `ABORTED_COMPLIANCE` 시 잔여 `CLAIMED -> BLOCKED` 정리, ② 대상 잠금 획득 시 만료 여부 무관 모든 `CLAIMED` 즉시 회수·`resume_count >= 2` 시 `PENDING`/`CLAIMED` 전수 `DEAD`/DLQ, 정상 종료 `0`건 단언 |
| `R4-DB-02` | `High` | 고정 `LIMIT 20` 선점 + `120`초 리스(갱신 없음)가 `Crawl-Delay`·`Playwright` 정상 잡을 좀비·DLQ 오살 | `DESIGN_SPEC` §4.2·§6.4, `TEST_STRATEGY` L2: 선점 배치를 `LIMIT effective_max_concurrency` (`1..8`)로 제한, 초기 리스 동적 산출(`max(120, delay+timeout+60)`), `lease / 3` 주기 하트비트 갱신 추가 |
| `R4-DB-03` | `High` | `dlq/replay`·`backfill` 무제한 `crawl-forge-drainer` 트리거 시 Cloud SQL `max_connections = 40` 고갈 | `DESIGN_SPEC` §6.4·§7.2, `API_CONTRACT` §3.2.3~4: API 30초 트리거 디바운스 + `drainer` 풀 생성 전 단일 연결 전역 잠금 `pg_try_advisory_lock(40000002, 0)` 선점(충돌 시 즉시 종료) |
| `R4-DB-04` | `Medium` | `POST /v1/dlq/{dlqId}/replay` `bypass_http_cache` 미설정으로 `304 Not Modified` 시 누락 스냅샷 영구 유실 | `API_CONTRACT` §3.2.3: 선택 `bypassHttpCache: bool` (기본 `true`) 도입 및 신규 `DLQ_REPLAY` 실행에 영속 반영 |
| `R4-DB-05` | `Medium` | `PATCH /v1/targets/{platformCode}` 문서에 `clearAutoPause` 미지정 시 차단 기간 검증 누락 | `API_CONTRACT` §3.2.5: `enabled = true` && `clearAutoPause != true` 시 `auto_paused_reason IS NULL` 및 `compliance_blocked_until_utc` 검증 명시(`DESIGN_SPEC` §3.6 정렬) |
| `R4-DB-06` | `Medium` | `quarantined_records.source_job_id` NULL 허용과 `backfill` `seededJobCount == 0`·실행 단위 해결 오표기 | `DESIGN_SPEC` §6.2 #13, `API_CONTRACT` §3.2.4·§3.3: `source_job_id NOT NULL` 전환, `seededJobCount == 0` 시 롤백+`400`, `status = 'DONE'` 도달 URL 한정 `resolved_at_utc` 갱신 |
| `R4-DB-07` (`R4-OPS-05` 중복) | `Medium` | 복구 훈련 `CREATE DATABASE ... LOCALE_PROVIDER = builtin`에 `TEMPLATE template0` 누락(`SQLSTATE 0A000`) | `RUNBOOK` §1·§3.5: `TEMPLATE template0 ENCODING 'UTF8'` 명시 및 1단계 `google_sql_database` 배제·3단계 `--init-database` 생성 정렬 |
| `R4-DB-08` | `Medium` | `verify-repair` 및 `golden_fixtures`에 순위 `keywordSource="job_meta"` `job_meta_jsonb` 문맥 누락 | `DESIGN_SPEC` §6.2 #3, `API_CONTRACT` §3.2.1·§3.3, `TEST_STRATEGY` `S-14`: `golden_fixtures.job_meta_jsonb` 및 `SanitizedReproBundleDto.jobMeta` 추가, `verify-repair` 시 `source_job_id` 조인 주입 |
| `R4-DB-09` | `Low` | 비-UTF-8 `500 KiB` `/robots.txt` `errors="replace"` 팽창으로 `CHECK (octet_length <= 512000)` `23514` 가능 | `DESIGN_SPEC` §3.1.5: 디코딩 후 UTF-8 `<= 512,000` 바이트 경계 재절단 및 말미 미완성 줄 폐기 명시 |
| `R4-DB-10` | `Low` | `API_CONTRACT` `bypass_http_cache=true` 리터럴 표기 및 `RUNBOOK` `6종 비로그인 그룹 역할` 오기 | `API_CONTRACT` §3.2.4 (`$bypassHttpCache`), `RUNBOOK` §1 (`5종 비로그인 그룹 역할`) 교정 |

### 5.3 인프라 · SRE · DevSecOps · 위생 (`R4-OPS-01`~`R4-OPS-08`, 8건)

| 식별자 | 심각도 | 핵심 결함 요약 | v5 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R4-OPS-01` | `Critical` | Cloud SQL Server CA (`sslrootcert`) 비밀 아티팩트·볼륨 마운트·SA `secretAccessor`·회전 절차 누락(런타임 DB 접속 100% 실패) | `DESIGN_SPEC` §7.1~7.2, `RUNBOOK` §1·§2.4, `README`·`AGENTS`: 11번째 비밀 `CRAWL_FORGE_CLOUDSQL_SERVER_CA` 추가, 6개 실행 SA `secretAccessor` 부여, `/secrets/cloudsql/server-ca.pem` 읽기 전용 볼륨 마운트 및 이중 PEM 무중단 회전 절차 신설 |
| `R4-OPS-02` | `High` | `ENTRYPOINT ["tini", "--"]` vs 잡 `["crawl-forge", ...]` vs `--args="migrate,--rotate-role,..."` 충돌 | `DESIGN_SPEC` §5.2, `CICD_STRATEGY` §1, `RUNBOOK` §1·§2.3: 워커 이미지 `ENTRYPOINT ["tini", "--", "crawl-forge"]` 고정 + 6종 잡 `args` 전용 바인딩(`command` 미재정의) + `RUNBOOK` 모든 `gcloud run jobs execute --args="migrate,..."` 통일 |
| `R4-OPS-03` | `High` | `deploy.yml` Step 1 `worker-prev-stable.json` 조기 덮어쓰기 및 Step 3 카나리 실패 시 `migrator` 미복귀(분할 롤백) | `CICD_STRATEGY` §2: Step 1 메모리 캡처(`PREV_WORKER_DIGEST`), Step 3 실패 시 `migrator` 즉시 복귀, Step 3 통과 후 `PREV != NEW`일 때만 `releases/worker-prev-stable.json` 영속 갱신 |
| `R4-OPS-04` | `High` | `ci-drift-reader`에 `storage.buckets.get`·`servicenetworking.services.get`·WIF 풀 조회 권한 누락(`terraform plan` `403`) | `CICD_STRATEGY` §2.1: `roles/storage.bucketViewer` (5개 버킷), `roles/servicenetworking.viewer`, `roles/iam.workloadIdentityPoolViewer`, `roles/serviceusage.serviceUsageViewer` 추가(총 13종 최소 읽기 역할, `secretAccessor` 및 데이터 객체 읽기 `0`건 유지) |
| `R4-OPS-05` (`R4-DB-07` 중복) | `Medium` | 복구 훈련 `TEMPLATE template0` 누락 및 Phase 1 `google_sql_database`의 `builtin` 로케일 미지원 | `RUNBOOK` §1·§3.5: Phase 1 `google_sql_database` 제외, Phase 3 `--init-database` 및 §3.5 모두 `TEMPLATE template0 ENCODING 'UTF8' LOCALE_PROVIDER = builtin BUILTIN_LOCALE = 'C.UTF-8'` 명시 |
| `R4-OPS-06` | `Medium` | `RUNBOOK` Phase 4 `ci-deployer` `/metrics` 모순, `ignore_changes = [traffic]` 하 비밀 회전 트래픽 미승격, 0일차 Alert #7 오탐 | `RUNBOOK` §1·§2: Phase 4 `ci-deployer` 프로브를 `/health/live`·`/health/ready`로 한정, 알림 활성화 전 `crawl-forge-backup` 1회 수동 실행, 비밀 회전 `terraform apply` 후 `gcloud run services update-traffic` 카나리·`stable=100` 승격 및 `PROBE_KEY` 2단계 분리 명시 |
| `R4-OPS-07` | `Medium` | Alert #1 `sum by (platform_code) (last_over_time(...[15m]))`이 `0` 미방출 시 만료된 이종 `decision_code` 오합산 | `CICD_STRATEGY` §3.1: `crawl-forge-metrics-pusher`가 활성 `crawl_targets` 및 4개 차단 코드 `LEFT JOIN` + `COALESCE(..., 0)`으로 매 5분 `0`을 상시 방출하도록 강제 |
| `R4-OPS-08` | `Low` | `references/__pycache__/` 잔류 바이트코드 및 `CROSS_VERIFICATION_REPORT` `R3-COMP-07`/`08` 수치 불일치 | `references/__pycache__/` 삭제(`-B` 검증), `R3-COMP-07` (`404`/`410`, `10,000`건) 및 `R3-COMP-08` (`retry_ttl = 15분`) 정본 정렬 |

---

## 6. 5차 신규 무문맥(Cold-Read) 교차 검증 해소 원장 (22건 · `Critical 0` 전원 반영 -> v6)

### 6.1 크롤링 컴플라이언스 · 프로토콜 · SSRF (`R5-COMP-01`~`R5-COMP-08`, 8건)

| 식별자 | 심각도 | 핵심 결함 요약 | v6 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R5-COMP-01` | `High` | IDNA 유니코드 구분자(`0177。0。0。1`)·전각 숫자(`０１７７.０.０.１`) 8진수 IPv4 SSRF 우회 | `references/sync_references.py`, `DESIGN_SPEC` §3.7·§4.1: `_normalize_and_validate_host`로 비-IPv6 IDNA ASCII 변환을 `_reject_noncanonical_ipv4_hostname` 및 `getaddrinfo`보다 선행(Python 3.9.6/3.14.11 실증 차단) |
| `R5-COMP-02` | `High` | Stage-3 Playwright `<a/form target="_blank">` 팝업 경합 및 비-메인 `iframe` 교차 오리진/`3xx` OOPIF CDP `Fetch` 이탈 | `DESIGN_SPEC` §3.7.5, `TEST_STRATEGY` `S-15`: `context.route("**/*")`에서 `frame.page != main_page` 및 비-메인 교차 오리진 `document`/`iframe` 무조건 `abort()`, CDP `Fetch`에서 비-메인 교차 오리진 `3xx` 즉시 `Fetch.failRequest` |
| `R5-COMP-03` | `High` | URL 사용자 정보(`user:pass@`) 및 프래그먼트(`#access_token=...`)가 불변 `compliance_audit_logs` 및 `ReproBundle` 헤더에 영구 봉인 | `DESIGN_SPEC` §5.4: 공용 URL 정제를 `userinfo -> [REDACTED_USERINFO]@` + `#fragment` 제거 + 민감 쿼리 정제 3단으로 확장해 모든 저장·직렬화 URL에 공통 적용 |
| `R5-COMP-04` | `High` | `SanitizedReproBundleDto` 내 `JSON-LD @graph` `@type: "Person"` 노드 및 드리프트된 `page_type="review"` DOM 작성자 PII 누출 | `DESIGN_SPEC` §5.4: `JSON-LD` `@type: Person` 재귀 삭제·화이트리스트 스키마 한정, `page_type="review"` `<body>` 비숫자·비날짜 리프 텍스트 선택자 비의존 `[TEXT_REDACTED]` 치환 + `product` 리뷰 컨테이너 폴백 마스킹 |
| `R5-COMP-05` | `Medium` | 다중 멤버 gzip 해제 시 전체 버퍼 반복 전달로 `unused_data` `O(N^2)` CPU/메모리 복사 DoS | `references/sync_references.py`, `DESIGN_SPEC` §3: `<= 64 KiB` `memoryview` 슬라이스 공급(`O(N)` 보장) + `MAX_GZIP_MEMBERS = 1,024` 상한(10만 멤버 `<= 17 ms` 차단 실증) |
| `R5-COMP-06` | `Medium` | Stage-3 Playwright 서브요청 `Link` 헤더 정본 URL 오염 및 단발 `asyncio.gather` 드레인 경합 | `DESIGN_SPEC` §5.1.4: `header_values("link")` 추출을 최종 메인 프레임 응답으로 한정하고 `while pending_response_checks:` 루프 드레인 배리어를 추출 전·커밋 전 2회 강제 |
| `R5-COMP-07` | `Low` | `sync_references.py` IPv6 `%en0` 영역 식별자 통과 및 `urljoin` 전 CRLF 제거 | `references/sync_references.py`: `validate_https_url` `"%" in hostname` 거부 및 `redirect_request` `urljoin` 전 원시 `Location` 제어문자 거부(실증 통과) |
| `R5-COMP-08` | `Low` | `/robots.txt` 미절단 파일 말미 줄 오폐기 모호성 및 `TDMRep §6.7` 사전 단락 경계 미명시 | `DESIGN_SPEC` §3.1.5·§3.5: 절단 발생 시에만 말미 미완성 줄 폐기 명시, `tdmrep.json == 1` 보수적 사전 단락(`1 -> 0` 비활성화) 의도 명시 |

### 6.2 `PostgreSQL 18` · 동시성 · 추출 · API (`R5-DB-01`~`R5-DB-07`, 7건)

| 식별자 | 심각도 | 핵심 결함 요약 | v6 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R5-DB-01` (`R5-OPS-01` 중복) | `High` | `metrics-pusher` `활성 crawl_targets` (`enabled=TRUE`) 필터가 자동 일시중지 대상을 제외해 Critical Alert #1 도달 불가·Alert #3~#6 실명 | `CICD_STRATEGY` §3.1: `enabled = TRUE` 필터 제거 후 전체 등록 `crawl_targets` 기준 `CROSS JOIN`/`LEFT JOIN` + `COALESCE(..., 0)` 상시 방출로 교정 |
| `R5-DB-02` | `High` | `crawl-forge-drainer` ②·③단계 대상 컴플라이언스/활성/운영 목 게이트 재검증 및 `ABORTED_COMPLIANCE` 전환 누락 | `DESIGN_SPEC` §6.4, `API_CONTRACT` §3.2.3~4: ②·③단계 실행 전 대상·`target_origins` 컴플라이언스/운영 목 게이트 재검증 및 실패 시 `PENDING`/`CLAIMED -> BLOCKED`, `crawl_runs -> ABORTED_COMPLIANCE` 원자 전환, `dlq/replay`·`backfill`에 운영 `is_mock_target` 차단 추가 |
| `R5-DB-03` | `High` | `golden_fixtures` `target_url` 누락으로 `verify-repair` 시 1순위 `externalIdFromUrl` 및 상대 정본 URL 회귀 실패 | `DESIGN_SPEC` §6.2 #3, `API_CONTRACT` §3.2.1: `golden_fixtures.target_url` (`NOT NULL <= 2048B`) 및 `headers_jsonb` 추가, `verify-repair` 주입 및 `addBundleToGoldenFixtures=true` 시 함께 영속 저장 |
| `R5-DB-04` | `Medium` | `crawl-forge-drainer` 세션 잠금 `(40000002, 0)`의 "단기 연결" 오기 및 풀 `<= 4` 슬롯 초과 | `DESIGN_SPEC` §6.4·§7.2, `TEST_STRATEGY` L2: 획득 실패 시 즉시 종료, 성공 시 전용 잠금 연결 `1`개 유지 + 작업 풀 `<= 3`으로 총 `<= 4` 연결 정확 정렬 |
| `R5-DB-05` | `Medium` | `allowed_redirect_hosts` 오리진 분리로 차단 검증·`clearAutoPause` 초기화·호스트 지표 누락 | `DESIGN_SPEC` §3.6, `API_CONTRACT` §3.2.3~5, `CICD_STRATEGY` §3.1: `target_origins(target)` 집합 정의 후 차단 검사·`GET/PATCH /v1/targets`·호스트 지표 전체를 연관 오리진 집합 전체에 일괄 적용 |
| `R5-DB-06` | `Low` | `DESIGN_SPEC` 비허용 헤더 `[REDACTED]` 허용 vs `TEST_STRATEGY` S-13 `0`건 모순 | `DESIGN_SPEC` §5.4: 11종 허용 헤더 외 모든 헤더 무조건 폐기(Drop)로 통일 |
| `R5-DB-07` | `Low` | 무조건적 `pg_has_role(..., 'cloudsqlsuperuser', 'MEMBER')`가 표준 PostgreSQL 18 CI에서 `42704` 실패 | `DESIGN_SPEC` §6.3, `RUNBOOK` §1, `TEST_STRATEGY` L2: `rolsuper = FALSE` 상시 단언 + `EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cloudsqlsuperuser')` 조건부 검사로 통일 |

### 6.3 인프라 · SRE · DevSecOps (`R5-OPS-01`~`R5-OPS-07`, 7건)

| 식별자 | 심각도 | 핵심 결함 요약 | v6 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R5-OPS-01` (`R5-DB-01` 중복) | `High` | `metrics-pusher` `활성 crawl_targets` 필터로 Alert #1 도달 불가 및 Alert #3~#6 맹점 | `CICD_STRATEGY` §3.1: 전체 등록 `crawl_targets` + `target_origins(target)` 집계로 교정 |
| `R5-OPS-02` | `High` | `RUNBOOK` §2 비밀 회전 `--set-tags=canary=<new-rev>`가 `stable`/`prev-stable` 삭제 및 태그 미재할당 | `RUNBOOK` §2: 비파괴 `--update-tags=canary=<new-rev>` -> `--update-tags=prev-stable=<old-rev>,stable=<new-rev> --remove-tags=canary --to-tags=stable=100` 2단계 명시 |
| `R5-OPS-03` | `High` | `crawl-forge-migrator` 5종 런타임 DSN env 마운트와 `--rotate-role --secret-version=<N>` 모순 및 구 버전 폐기 시 기동 실패 | `DESIGN_SPEC` §7.1, `RUNBOOK` §1·§2.3: `migrator`는 `MIGRATOR_DSN`+`SERVER_CA`만 마운트, 5종 런타임 DSN은 `AccessSecretVersion` 온디맨드 API 조회, `CRAWL_FORGE_GCP_PROJECT_ID` 추가 |
| `R5-OPS-04` | `Medium` | Phase 1 (`infra/phase1-foundation`)이 Phase 3 생성 잡에 잡 단위 `roles/run.invoker` 바인딩(`404`) | `RUNBOOK` §1 Phase 1·3: 7종 SA 계정 생성은 Phase 1, `google_cloud_run_v2_job_iam_member` (`sa-api`·`sa-scheduler`)는 Phase 3 `infra/phase2-compute`로 이동 |
| `R5-OPS-05` | `Medium` | `deploy.yml` Step 2 (`migrator` 실행) 실패 시 `crawl-forge-migrator` 이미지 미복귀 | `CICD_STRATEGY` §2: Step 2 실행 실패 및 Step 3 카나리 실패 모두 `if: failure()` 공통 핸들러로 `crawl-forge-migrator` 즉시 복귀 |
| `R5-OPS-06` | `Medium` | `DESIGN_SPEC` §7.1·`RUNBOOK` §3.4에서 `crawl-forge-drainer` 크롤·Playwright 환경 변수·OOM 완화 누락 | `DESIGN_SPEC` §7.1, `RUNBOOK` §3.4: 5종 크롤/Playwright 환경 변수와 OOM `RECYCLE_PAGES=50` 완화에 `drainer` 명시 추가 |
| `R5-OPS-07` | `Low` | `deploy.yml` Step 4 `PREV != NEW` 가드가 API 전용 변경 릴리스 시 2릴리스 구 워커 롤백 편차 유발 | `CICD_STRATEGY` §2: `releases/worker-prev-stable.json`에 `deploymentSha` 저장 후 `deploymentSha != GITHUB_SHA` 가드로 변경 |

---

## 7. 6차 신규 무문맥(Cold-Read) 교차 검증 해소 원장 (16건 · `Critical 0` · 인프라 `GO` -> v7)

### 7.1 크롤링 컴플라이언스 · 프로토콜 · SSRF (`R6-COMP-01`~`R6-COMP-05`, 5건)

| 식별자 | 심각도 | 핵심 결함 요약 | v7 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R6-COMP-01` | `High` | 교차 호스트 `Sitemap: <S>` 예외가 §1.4 #6 모순·제3자 `robots.txt`/`TDMRep` 우회·`https -> http` 다운그레이드 허용 | `DESIGN_SPEC` §3.2.1: `host(S) IN crawl_targets.allowed_redirect_hosts`, `https -> http` 다운그레이드 거부, 조회 전 `origin(S)`의 `/robots.txt`·`/.well-known/tdmrep.json`·§3.6 차단 게이트 통과 필수화 |
| `R6-COMP-02` | `Medium` | `sync_references.py` Python 3.9.6 전각 퍼센트(`％lo0`/`﹪`) IPv6 영역 식별자 및 말미 점(`[ipv6].`) 통과 | `references/sync_references.py`: `netloc` 대괄호 접미사 검증, IPv6 비ASCII 거부 + `ipaddress.IPv6Address` 엄격 파싱, `getaddrinfo` `AF_INET6` `scope_id != 0` 거부(Python 3.9.6/3.14.11 실증) |
| `R6-COMP-03` (`R6-DB-04` 중복) | `Medium` | `http://` 대상의 `https://` 업그레이드 리다이렉트 시 `target_origins(target)` 스킴 파생 누락 | `DESIGN_SPEC` §3.6: `http://` 대상은 `host(origin_url)` 및 `allowed_redirect_hosts` 전체에 대해 `http://`·`https://` 이중 스킴 오리진 생성 명시 |
| `R6-COMP-04` | `Low` | `sync_references.py` 단독 `ruff check` `RUF100` 3건 및 `_fetch_official_doc` `http.client.HTTPException` 미포획 | `ruff.toml` 추가(`E,F,W,I,B,UP,S,C901,RUF`), `sync_references.py` `http.client.HTTPException` 포획 추가(단독 `ruff check` exit 0 실증) |
| `R6-COMP-05` | `Low` | `ssrf_proxy` 평문 HTTP 전달 시 `Proxy-Authorization`/`Proxy-Connection` 홉바이홉 헤더 미제거 | `DESIGN_SPEC` §3.7.5: `RFC 9110 §11.7.1`에 따라 상류 전달 전 `Proxy-Authorization`·`Proxy-Connection` 제거 명시 |

### 7.2 `PostgreSQL 18` · 동시성 · 추출 · API (`R6-DB-01`~`R6-DB-08`, 8건)

| 식별자 | 심각도 | 핵심 결함 요약 | v7 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R6-DB-01` | `High` | `drainer` ②단계 실제 `OOMKilled` 시 `lease_expired_window_jsonb` 미기록(Alert #6 실명), 게이트-회수 순서 역전, `max_attempts` 미강제 | `DESIGN_SPEC` §6.4: ②단계에서 컴플라이언스 게이트 최우선 평가(실패 시 `BLOCKED`/`ABORTED_COMPLIANCE`, DLQ·OOM 미기록), 통과 시에만 고아 `CLAIMED`를 `lease_expired_window_jsonb`에 기록하고 `resume_count < 2` 시 `attempt_count >= max_attempts` 기준 `DEAD`+DLQ/`PENDING` 분기 |
| `R6-DB-02` | `High` | `drainer` ①단계 `r.platform_code` 미필터 및 `crawl-forge-worker` 대응 `(40000003, target_lock_id)` 전용 연결·잠금 경합 폴백 누락 | `DESIGN_SPEC` §6.4: ①단계 `AND r.platform_code = $platform_code` 추가, `crawl-forge-worker` 전용 잠금 연결 `1 + <= 3 = <= 4` 행 신설, 잠금 경합 시 `run_type='SCHEDULED', status='QUEUED'` 적재 및 ③단계 전 유형 FIFO 드레인 명시 |
| `R6-DB-03` (`R6-OPS-03` 중복) | `Medium` | `crawl_forge_dlq_unreplayed_total` `WHERE replayed_at_utc IS NULL` 외부 필터로 전량 재생 후 `0` 방출 깨짐 | `CICD_STRATEGY` §3.1: `LEFT JOIN dead_letter_jobs d ON d.platform_code = t.platform_code AND d.replayed_at_utc IS NULL` (`COUNT(d.dlq_id)`)로 교정 |
| `R6-DB-04` (`R6-COMP-03` 중복) | `Medium` | `http://` 대상 `target_origins(target)` 이중 스킴 미정의 | `DESIGN_SPEC` §3.6: `http://` 대상 `http`/`https` 이중 스킴 확장 명시 |
| `R6-DB-05` | `Medium` | `nosnippet`/`max-snippet:0` 절단이 `review_fingerprint`/`simhash_64` 계산보다 선행해 무식별자 리뷰 충돌 유실 | `DESIGN_SPEC` §5.3: PII 정제 전체 정규화 본문 기준으로 `review_fingerprint`·`simhash_64` 산출 후 `body_excerpt` 저장 열에만 절단 적용 |
| `R6-DB-06` | `Low` | `golden_fixtures.target_url <= 2048`이 `[REDACTED]` 치환 팽창 시 `23514` 실패 가능 | `DESIGN_SPEC` §6.2 #3: `CHECK (octet_length(target_url) <= 4096)`으로 확장 |
| `R6-DB-07` (`R6-OPS-02` 중복) | `Low` | `CRAWL_FORGE_GCP_PROJECT_ID` 대상 컴포넌트에서 `api` 및 리전 변수 누락 | `DESIGN_SPEC` §7.1: `CRAWL_FORGE_GCP_PROJECT_ID`에 `api` 추가 및 `CRAWL_FORGE_GCP_REGION` 신설 |
| `R6-DB-08` | `Low` | `RUNBOOK` `EXISTS (...) AND pg_has_role(..., 'cloudsqlsuperuser', ...)` 비단락 평가 시 `42704` 가능 | `RUNBOOK` §1: OID 기반 상관 서브쿼리 `EXISTS (SELECT 1 FROM pg_roles cs WHERE cs.rolname = 'cloudsqlsuperuser' AND pg_has_role(r.oid, cs.oid, 'MEMBER'))`로 교정 |

### 7.3 인프라 · SRE · DevSecOps (`R6-OPS-01`~`R6-OPS-03`, 3건 — **`GO` 판정**)

| 식별자 | 심각도 | 핵심 결함 요약 | v7 반영 위치 및 해소 내용 |
|---|---|---|---|
| `R6-OPS-01` | `Medium` | `deploy.yml` Step 3 동일 `GITHUB_SHA` 재시도 시 `prev-stable` API 태그 덮어쓰기 | `CICD_STRATEGY` §2: API 리비전 `deployment-sha=<GITHUB_SHA_SHORT>` 레이블로 동일 SHA 재시도 시 `prev-stable` 이전 생략 가드 추가 |
| `R6-OPS-02` (`R6-DB-07` 중복) | `Low` | `CRAWL_FORGE_GCP_PROJECT_ID`에 `api` 및 리전 변수 누락 | `DESIGN_SPEC` §7.1: `api` 포함 및 `CRAWL_FORGE_GCP_REGION` 추가 |
| `R6-OPS-03` (`R6-DB-03` 중복) | `Low` | `crawl_forge_dlq_unreplayed_total` `WHERE` 외부 필터 | `CICD_STRATEGY` §3.1: `LEFT JOIN ... ON ... AND d.replayed_at_utc IS NULL` 교정 |

---

## 8. 7차 신규 무문맥(Cold-Read) 3인 최종 교차 검증 기록 (만장일치 `GO` 확정 · 잔여 7건 보강 반영)

7차 신규 무문맥 감사에서 컴플라이언스·프로토콜(`Critical 0`, `High 0`), PostgreSQL 18·추출·API(`Critical 0`, `High 0`), 인프라·SRE·DevSecOps(`Critical 0`, `High 0`) **3인 전원 만장일치 `GO`** 판정을 달성했다. 함께 보고된 `Medium 3`·`Low 4` (중복 제외 6건) 보강 항목까지 최종 출판본(`status: published`)에 모두 반영 완료했다.

| 식별자 | 담당 감사관 | 심각도 | 핵심 보강 내용 | 반영 위치 |
|---|---|---|---|---|
| `R7-COMP-01` | Compliance (`GO`) | `Medium` | Python 3.9.6 `validate_https_url` 대괄호 접두·이중 대괄호·비표준 포트(`:+443`/`4_4_3`/`0443`) 엄격 거부 | `references/sync_references.py` (`_validate_netloc_syntax`, Python 3.9.6/3.14.11 실증) |
| `R7-COMP-02` (`R7-DB-01` 중복) | Compliance / DB (`GO`) | `Medium`/`Low` | `product_snapshots.canonical_url` 및 `ranking_snapshots.canonical_url` 상한 `<= 4096B`로 확장해 `[REDACTED]` 치환 팽창 흡수 | `DESIGN_SPEC.md` §6.2 #8·#11 |
| `R7-COMP-03` | Compliance (`GO`) | `Low` | `ssrf_proxy` `Proxy-Authorization`/`Proxy-Connection` 홉바이홉 제거 RFC 절 번호 정정(`RFC 9110 §11.7.2`·`§7.6.1`) | `DESIGN_SPEC.md` §3.7.5 |
| `R7-DB-01` (`R7-COMP-02` 중복) | PostgreSQL/API (`GO`) | `Medium` | `canonical_url <= 4096B` 상한 확장 (`SQLSTATE 23514` 방지) | `DESIGN_SPEC.md` §6.2 #8·#11 |
| `R7-DB-02` | PostgreSQL/API (`GO`) | `Low` | 보조 인덱스 #9 `ix_dlq_platform_created`에 키셋 커서 타이브레이커 `dlq_id DESC` 추가 | `DESIGN_SPEC.md` §6.2 인덱스 #9 |
| `R7-OPS-01` | Infra SRE (`GO`) | `Medium` | `google_cloud_run_v2_service` `lifecycle { ignore_changes }`에 `template[0].labels`, `labels`, `effective_labels`, `terraform_labels` 추가(`deployment-sha` 드리프트 방지) | `CICD_STRATEGY.md` §2.1, `RUNBOOK.md` §1 |
| `R7-OPS-02` | Infra SRE (`GO`) | `Low` | Cloud SQL PostgreSQL `work_mem` 플래그를 단위 문자열(`2MB`) 대신 정수 KB(`"2048"`)로 교정 | `DESIGN_SPEC.md` §7.2, `RUNBOOK.md` §1 |
