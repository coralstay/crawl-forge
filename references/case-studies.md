---
title: crawl-forge 웹 크롤링 및 데이터 파이프라인 실무 장애 사례집
description: 'RFC 9309·예의 크롤링·Playwright 메모리 누수·무음 DOM 드리프트·429 재시도 폭풍·PostgreSQL UPSERT 교착·SSRF·XXE·비용 드리프트 12건 대조표'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 웹 크롤링 및 데이터 파이프라인 실무 장애 사례집 (12건)

`docs/DESIGN_SPEC.md`의 설계 가정이 실제 대규모 수집·정제·적재 환경에서 무너지지 않도록 공개된 표준 기구·벤더 공식 문서·엔지니어링 실무 장애 사례 12건을 수집하고 설계 반영 위치를 매핑했다.

---

## 1. 봇 규약 · 예의 크롤링 · 프로토콜 장애 사례 (4건)

| 번호 | 출처 및 실무 사례 | 핵심 장애·교훈 | `crawl-forge` 설계 반영 위치 |
|---|---|---|---|
| CS-01 | **IETF RFC 9309 (§2.2~§2.5) & Google `robotstxt`**<br>https://www.rfc-editor.org/rfc/rfc9309.txt | 표준 `urllib.robotparser`는 다중 그룹 병합, 최장 옥텟 일치, `*`·`$` 와일드카드, `429`/`5xx` 보수적 전면 거부, 500 KiB 한도를 완전 구현하지 못해 허용/차단 오판과 대용량 `robots.txt` 메모리 고갈을 일으킨다. 또한 `.*` 정규식 변환 시 반복 와일드카드(`*a*a*a*...`) 입력에 ReDoS(정규식 서비스 거부) 위험이 있다. | `DESIGN_SPEC` 3.1절: 자체 순수 `O(N + M)` 선형 투포인터 매처(ReDoS 원천 차단), `401/403` 즉시 중단, `429`/`5xx` 보수적 차단, 최대 5회 리다이렉트(초과 시 `Unreachable`), 24시간 TTL, 500 KiB·10,000규칙 상한. |
| CS-02 | **Googlebot & Common Crawl — 조건부 요청(`ETag`/`304`) 및 호스트 예의 지연**<br>https://developers.google.com/search/docs/crawling-indexing/reduce-crawl-rate | 호스트별 동시성·지연 제한 없이 병렬 워커를 늘리면 대상 서버 장애와 IP 대역 차단을 유발하고, 미변경 페이지를 매번 전체 재파싱해 대역폭·CPU를 낭비한다. | `DESIGN_SPEC` 4.2절: `PostgreSQL 18 UNLOGGED` 호스트별 동시성·지연 상태(`max(default_delay, Crawl-Delay)`, `Crawl-Delay > 0` 시 동시성 `1`) + 4단계 불변식 통과 후 `http_cache_entries` `ETag`/`If-None-Match` `304 Not Modified` 처리. |
| CS-03 | **AWS Architecture Blog — Timeouts, Retries, and Backoff with Jitter**<br>https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/ | 다수 워커가 `HTTP 429` 또는 `503`을 동시에 받고 고정 간격(지터 없음)으로 재시도하면 재시도 폭풍(Retry Storm / Thundering Herd)으로 대상 서버와 내부 큐가 연쇄 마비된다. | `DESIGN_SPEC` 4.2절: `Retry-After` 우선 준수 + `Full Jitter` 지수 백오프 + 리스 즉시 반납 재스케줄링 + 호스트별 10분 `429 >= 10` 서킷 브레이커(`300`초 쿨다운) + 최대 재시도 소진 시 `dead_letter_jobs` 격리. |
| CS-04 | **W3C TDMRep & `llmstxt.org` — 기계 판독 AI·마이닝 유보 신호 무시 사고**<br>https://www.w3.org/community/reports/tdmrep/CG-FINAL-tdmrep-20240510/ | `robots.txt`만 확인하고 HTTP `X-Robots-Tag: noai`, HTML `<meta name="robots">`, `/.well-known/tdmrep.json` (`tdm-reservation: 1`)을 검사하지 않으면 권리자의 명시적 유보 의사를 침해한다. | `DESIGN_SPEC` 3.3~3.5절: 오리진 탐색(`robots.txt`·`tdmrep.json`·`llms.txt`·`sitemap.xml`) + `HTML <meta> > HTTP 헤더 > tdmrep.json`(`§6.7` 정본 우선순위) 및 3단계 렌더링 후 DOM 재검사 + 불변 `compliance_audit_logs` 기록. |

---

## 2. 동적 브라우저 · 파서 드리프트 · 데이터 정합성 장애 사례 (4건)

| 번호 | 출처 및 실무 사례 | 핵심 장애·교훈 | `crawl-forge` 설계 반영 위치 |
|---|---|---|---|
| CS-05 | **Playwright / Chromium in Docker — `/dev/shm` 64 MB 크래시 및 좀비 브라우저 OOM 누수**<br>https://playwright.dev/python/docs/docker | 컨테이너 기본 `/dev/shm` 64 MB 환경에서 Chromium이 탭 크래시(`Target crashed`)를 일으키고, `networkidle` 대기가 롱폴링·광고 트래커 때문에 영구 행(Hang)에 걸리며, `PID 1` 좀비 회수 누락·미종료 컨텍스트가 워커 메모리를 고갈시킨다. | `DESIGN_SPEC` 5.2절 · `RUNBOOK` 3.4절: 3단계 최후 수단 에스컬레이션, `tini` `PID 1` 진입점, 이미지·폰트·광고 도메인 `route.abort()`, `domcontentloaded` + 명시적 선택자 대기(`networkidle` 금지), 요청당 `BrowserContext` 생성·`finally` 회수, `CRAWL_FORGE_BROWSER_RECYCLE_PAGES` 재활용 주기, `--disable-dev-shm-usage` 또는 K8s `emptyDir(Memory)` 마운트. |
| CS-06 | **커머스 마크업 드리프트에 의한 무음 오염(Silent Data Corruption)**<br>실무 커머스 모니터링 공통 장애 패턴 | 대상 쇼핑몰 프론트엔드 배포로 클래스명이 바뀌면 요청은 `HTTP 200`으로 성공하지만 할인가·정가가 뒤바뀌거나 `0원`·누락 레코드가 대량 적재되어 사업·마케팅 리포트가 오염된다. | `DESIGN_SPEC` 5.3~5.4절: 1단계 `JSON-LD` 우선 추출 + 적재 직전 8종 불변식 검증 + 페이지 단위 격리 비율 게이트(`DEGRADED_DRIFT`) + `quarantined_records` 격리 + PII·헤더 정제 `ReproBundle` 저장 + 골든 픽스처 회귀 검증 통과 시에만 선언형 패치 승격 및 `bypass_http_cache` 백필. |
| CS-07 | **PostgreSQL `INSERT ... ON CONFLICT DO UPDATE` 병렬 배치 교착 상태 (`40P01`)**<br>https://www.postgresql.org/docs/18/explicit-locking.html | 다중 워커가 동일한 상품 집합을 서로 다른 순서로 다건 `INSERT ... ON CONFLICT`하거나 배치 내 중복 키를 포함하면 `SQLSTATE 40P01` 교착 또는 `SQLSTATE 21000` 중복 행 오류가 빈발한다. | `DESIGN_SPEC` 6.4절: `C.UTF-8` 내장 로케일 + 배치 내 사전 중복 제거 + 복합 유니크 키 오름차순 사전 정렬(Canonical Lock Order) + `IS DISTINCT FROM` + `40P01` 1회 지터 재시도 + `crawl_jobs` 선점 시 `FOR UPDATE SKIP LOCKED` + 펜싱 토큰(`lease_token`). |
| CS-08 | **Information Retrieval (Ch. 19~20) — URL 파라미터 폭발 및 근사 중복 리뷰 스팸**<br>Manning, Raghavan, Schütze — *An Introduction to Information Retrieval* | 추적 쿼리(`utm_*`, `fbclid`, 세션 ID)와 초대형 URL로 크롤러 트랩·B-tree 인덱스 크기 초과에 빠지고, 동일 문구 복사 리뷰가 통계를 왜곡한다. | `DESIGN_SPEC` 4.1절 · 6.2절: `RFC 3986` + IDNA Punycode 정규화 + `2,048B` URL 상한·`SHA-256` 유니크 키 + 추적/세션 파라미터 제거 + PII 마스킹 후 `SHA-256` 지문 및 64비트 `SimHash`(`BIGINT` + 4밴드 LSH) 근사 중복 탐지. |

---

## 3. 보안 · 공급망 · 인프라 운영 장애 사례 (4건)

| 번호 | 출처 및 실무 사례 | 핵심 장애·교훈 | `crawl-forge` 설계 반영 위치 |
|---|---|---|---|
| CS-09 | **OWASP SSRF — 302 리다이렉트, DNS Rebinding, NAT64·멀티캐스트 및 Chromium 우회**<br>https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html | 초기 URL만 검사하거나 `ip.is_global` 단일 검사에만 의존하면 멀티캐스트·NAT64(`64:ff9b::169.254.169.254`)·리다이렉트 다운그레이드·Playwright 네이티브 네트워크 스택을 통해 내부망과 메타데이터(`169.254.169.254`)가 노출된다. | `DESIGN_SPEC` 3.7절 · 5.2절: `http`/`https`·`{80,443}` 포트 제한 + `https -> http` 다운그레이드 차단 + 홉별 수동 재검증 + 재귀 `is_public_routable_ip` + 명시적 CIDR 차단 + `asyncio` DNS IP 고정 TLS SNI + Playwright 로컬 SSRF 강제 포워드 프록시(`--proxy-bypass-list=<-loopback>`) + `CRAWL_FORGE_ALLOWED_TEST_HOSTS` 루프백 한정 허용. |
| CS-10 | **XML Sitemap XXE (XML External Entity) 및 Gzip 폭탄(Zip Bomb) 메모리 고갈**<br>https://owasp.org/www-community/vulnerabilities/XML_External_Entity_(XXE)_Processing | 원시 ASCII 바이트 검사만으로는 UTF-16/UTF-32 XXE를 막지 못하고, `httpx` 투명 압축 해제와 무제한 DOM 파싱은 수십 KB gzip 폭탄으로 워커 OOM을 유발한다. | `DESIGN_SPEC` 3.2절: `defusedxml`/Expat 파서 수준 DTD·엔티티 전면 금지 + `aiter_raw()` 원시 스트림 `20 MiB` 압축 상한 + `zlib.decompressobj(max_length=65536)` 스트리밍 해제 `50 MiB` 하드 컷 + `iterparse` 스트리밍 파싱 + `sitemaps.org 0.9` 동일 오리진·디렉터리 접두사 범위 검증. |
| CS-11 | **정기 배치 동시 실행 누적 및 완료 컨테이너·Pod 누수**<br>https://argo-workflows.readthedocs.io/en/latest/walk-through/pod-gc/ | 이전 수집 배치가 지연된 상태에서 다음 스케줄이 겹치면 동일 대상에 중복 요청이 폭주하고, 완료된 배치 실행 자원이 정리되지 않아 할당량과 비용이 누적된다. | `DESIGN_SPEC` 6.4절 · 7.2절 · `CICD_STRATEGY` 2절: 정본 GCP `Cloud Run Jobs` (`task_timeout=1800s`, `max_retries=0`) + 플랫폼별 `pg_try_advisory_lock` 단일 비행 잠금; 선택 자가 호스팅 K8s/Argo 참조 프로필은 `concurrencyPolicy: Forbid`, `activeDeadlineSeconds: 1800`, `podGC: OnWorkflowCompletion`, `ttlStrategy` (`secondsAfterCompletion: 86400`) 강제. |
| CS-12 | **실패 스냅샷·로그 내 인증 쿠키·개인정보 유출 및 스토리지 비용 드리프트**<br>OWASP API Security Top 10 & Cloud Storage Lifecycle 권고안 | 디버깅용 실패 HTML/헤더 덤프에 `Cookie`·`Set-Cookie`·`Authorization`·`<input type="hidden">`·JSON-LD `author`·리뷰어 연락처가 그대로 저장되고, 수명 주기 정책 없이 보관되면 보안 사고와 비용 누적이 동시에 발생한다. | `DESIGN_SPEC` 5.4절 · `API_CONTRACT` 2절: 컴플라이언스 차단 응답 번들 생성 금지 + 민감 헤더·쿼리·`<script>`·숨김 입력·JSON-LD PII·전화/이메일/주민번호 전처리 마스킹 후 `SHA-256` 봉인 + 30일 자동 만료(`Lifecycle`) + 버킷 `soft_delete_policy=0`. |
