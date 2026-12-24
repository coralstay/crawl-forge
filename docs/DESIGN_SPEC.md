---
title: crawl-forge 실무 수준 최종 설계 명세서
description: 'RFC 9309·Sitemap·X-Robots-Tag·llms.txt·W3C TDMRep 준수 커머스 데이터 수집·정제·실패 스냅샷 복구 백엔드 설계 정본 (v7 최종판 — 7회전 3인 교차 검증 만장일치 GO 확정)'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 실무 수준 최종 설계 명세서 (v7 최종판 — 7회전 3인 무문맥 교차 검증 만장일치 `GO` 확정)

- **프로젝트명 / `GitHub` 저장소명**: `crawl-forge` (`coralstay/crawl-forge`)
- **저장소 담당 에이전트**: `antigravity`
- **로컬 레퍼런스 재현**: 저장소 클론·이동 직후 `python3 references/sync_references.py --links`로 35개 심볼릭 링크를 재검증한다(CI·외부 환경은 `--allow-missing-local` 또는 `CRAWL_FORGE_DOCTREE_ROOT` / `CRAWL_FORGE_OSS_MIRROR_ROOT` 재지정 지원).
- **Python 루트 패키지**: `crawl_forge` (`crawl_forge.core`, `crawl_forge.runtime`, `crawl_forge.storage`, `crawl_forge.api`, `crawl_forge.mock_commerce`)
- **운영 데이터베이스 (`PostgreSQL 18`, `C.UTF-8` 내장 로케일) 및 6종 최소 권한 역할군**:
  - `crawlforge_migrator` (Terraform `google_sql_user`로 유일하게 생성되는 DDL · 월별 파티션 · `DETACH PARTITION` · 런타임 SQL 롤 관리 전용)
  - `crawlforge_worker_role` (`_a`/`_b` SQL 비슈퍼유저 이중 로그인, 수집·적재·감사 원장 `INSERT` 한정)
  - `crawlforge_api_ro_role` (`_a`/`_b` SQL 비슈퍼유저 이중 로그인, `GET` 조회·`/health/ready`·`/metrics` 순수 `SELECT` 전용)
  - `crawlforge_api_control_role` (`_a`/`_b` SQL 비슈퍼유저 이중 로그인, `POST`/`PATCH` 제어 API 및 인증 후 속도 제한 쓰기 한정)
  - `crawlforge_housekeeper_role` (`_a`/`_b` SQL 비슈퍼유저 이중 로그인, TTL 만료 테이블 정리 전용)
  - `crawlforge_backup_role` (`_a`/`_b` SQL 비슈퍼유저 이중 로그인, 일일 `pg_dump` 테이블·시퀀스 읽기 + `backup_runs` 기록 전용)
- **로컬 개발 환경**: Apple Silicon (`arm64`), `macOS`, `Python 3.14` (`uv`), `PostgreSQL 18` (`Podman` / `Docker Compose`), 보조 무설치 단위 테스트 `SQLite 3 WAL`
- **정본 운영 배포 토폴로지 (`Google Cloud Platform`, `asia-northeast3`, 월 예산 상한 `$35`)**: `Cloud Run Service` (`crawl-forge-api`, 서비스 상한 `max_instance_count=3`, 리비전 상한 `2`) + `Cloud Run Jobs` 6종 (`crawl-forge-worker`, `crawl-forge-drainer`, `crawl-forge-migrator`, `crawl-forge-housekeeper`, `crawl-forge-backup`, `crawl-forge-metrics-pusher` — 모두 불변 `crawl-forge-worker@sha256` 공유, `sa-api`/`sa-scheduler` 호출 시 컨테이너 오버라이드 `0`건) + `Cloud Scheduler` 6종 (`sa-scheduler`) + `Cloud SQL PostgreSQL 18` (`db-f1-micro`, Private IP `ipv4_enabled=false`, `ssl_mode="ENCRYPTED_ONLY"`, `sslmode=verify-ca`, Direct VPC Egress `PRIVATE_RANGES_ONLY`) + `Cloud Storage` (런타임 버킷 3종: `repro-bundles` 30일 · `golden-fixtures` 영속 · `backups` 보존 잠금 + 1단계 기반 관리 버킷 2종: `tfstate` · `release-metadata`, 런타임 SA 접근 금지) + `Cloud Monitoring` / Managed Prometheus 경보 + `Artifact Registry` (`2`종 불변 `@sha256` 이미지). 관리형 `Redis`는 운영 비용 가드레일과 회전 단순화를 위해 제외하고 `PostgreSQL 18 UNLOGGED` 조율 테이블로 일원화한다.
- **선택 자가 호스팅 참조 프로필 (`deploy/k8s-reference/`)**: `Kubernetes` (`Deployment` · `CronJob` · `NetworkPolicy` · `emptyDir(Memory)`) 및 `Argo Workflows` (`CronWorkflow`) 매니페스트는 자가 호스팅 클러스터용 선택 참조 프로필로 별도 관리하며, 정본 GCP `deploy.yml`·`rollback.yml`에서는 호출하지 않는다.

---

## 1. 아키텍처 의사결정 요약 (왜 · 어떻게 · 확인 · 한계)

### 1.1 왜 필요한가 (Why · 문제와 배경)
- 커머스 상품·순위·가격·리뷰 데이터 수집 백엔드에서 발생하는 실제 장애는 단순 HTML 파싱 문법이 아니라 ① 봇 정책·배제 문서(`robots.txt`, `sitemap.xml`, `X-Robots-Tag`, `<meta name="robots">`, `/llms.txt`, `W3C TDMRep`) 미준수, ② 호스트별 요청 속도 제어·`ETag/304`·`HTTP 429` 백오프 부재로 인한 서버 부하·차단, ③ 동적 페이지 변경에 의한 무음 오염(할인가 역전·`0원`·순위 결측·통화 혼선), ④ 다중 워커 배치 `UPSERT` 교착(`40P01`)·좀비 리스 덮어쓰기와 `Playwright` Chromium SSRF·메모리 누수에서 발생한다.
- 매 요청에 거대 언어 모델(Large Language Model)을 호출하면 일 수만 건 규모에서 비용과 지연이 폭증하고 비결정적 환각 위험이 생기므로, **평상시 대량 수집은 100% 결정론적 코드(거대 언어 모델 호출 `0`회)로 처리하고 마크업 드리프트로 불변식이 깨진 예외 시점에만 PII·비밀이 정제된 실패 재현 번들과 선언형 파서 복구 회귀 게이트를 결합**한다.

### 1.2 어떻게 동작하는가 (How · 정본 서버리스 운영 아키텍처 — 아스키아트)

```text
+------------------------------------------------------------------------------+
|  개발자 · AI 코딩 에이전트 (macOS arm64 / Backlog.md / ai-antigravity 서명 PR)|
+---------------------------------------+--------------------------------------+
                                        | Squash 병합 (main)
                                        v
+------------------------------------------------------------------------------+
|  GitHub Actions (PR 6종 필수 게이트 / Trivy + CycloneDX + SLSA v1.0 증명)      |
|  불변 @sha256 이미지 2종: crawl-forge-api, crawl-forge-worker                 |
+------------------------+----------------------------------+------------------+
                         | WIF OIDC (production 승인)        |
                         v                                  v
+-----------------------------------+    +-------------------------------------+
|  Cloud Scheduler -> Cloud Run Jobs|    |  Cloud Run Service (:8080)          |
|  - crawl-forge-worker (일간 배치) |    |  crawl-forge-api (FastAPI)          |
|    * max_retries=0, timeout=1800s |    |  - min=0, svc_max=3, rev_max=2      |
|  - crawl-forge-drainer (5분·온디맨드)|  |  - OpenAPI 3.1 + RFC 9457           |
|    * 좀비 리퍼 + QUEUED FIFO 드레인|   |  - /v1/* 키셋 페이징 · 제어 멱등 API |
|  - crawl-forge-migrator (DDL/파티션)|   |  - /health/live · /health/ready     |
|  - crawl-forge-housekeeper (TTL)  |    |  - /metrics (30초 캐시 DB 지표 노출) |
|  - crawl-forge-backup (일일 덤프) |    +------------------+------------------+
|  - crawl-forge-metrics-pusher(5분)|                       | Direct VPC Egress
+-----------------+-----------------+                       | (PRIVATE_RANGES_ONLY)
                  | Direct VPC Egress                       | RO 풀 / Control 풀
                  v                                         |
+----------------------------------------------------+      |
|  crawl-forge-worker (Python 3.14 asyncio + httpx)  |      |
|   [0계층] 오리진 봇 문서 탐색 (분리 TTL · PG 정본)   |      |
|     - /robots.txt (RFC 9309, O(N+M), 401/403/407/  |      |
|       451 중단, 429/5xx Unreachable, 500 KiB, <=5홉)|      |
|     - /.well-known/tdmrep.json (W3C TDMRep §6.1)   |      |
|     - /llms.txt (robots 허용 후, v2.1 H1, 512 KiB) |      |
|     - /sitemap.xml (index/urlset 경로범위, Expat   |      |
|       DTD 금지, 전 요청 공용 aiter_raw 50 MiB 해제) |      |
|   [1계층] SSRF 3중 방어 + 예의 프런티어              |      |
|     - 전 홉(동일/교차) URL·robots·TDMRep·다운그레이드|      |
|     - 재귀 공인 IP(27 CIDR·3fff::/20 차단) + SNI    |      |
|     - PG UNLOGGED 자기치유 리스 + 429 10분 서킷     |      |
|   [2계층] 비우회 차단·페이지 지시어 게이트           |      |
|     - 401/403/407/451/로그인벽/WAF 챌린지(재시도 전) |      |
|     - X-Robots-Tag / meta robots / TDMRep(§6.7)    |      |
|   [3계층] 3단계 추출 에스컬레이션                    |      |
|     1) JSON-LD (schema.org, Decimal 최소 단위)      |      |
|     2) 선언형 SelectorProfile (CSS 한정) 정적 HTML  |      |
|     3) Playwright (컨텍스트별 프록시 인증·포트443   |      |
|        + CDP 3xx 차단 + subrequest·WebSocket 봉쇄)  |      |
|   [4계층] 8종 불변식 + 배치 드리프트 게이트          |      |
|     - 4단계 통과 후에만 http_cache_entries 갱신      |      |
+---------+--------------------------+---------------+      |
          | 정상 통과 (중복제거+정렬) | 위반 · 드리프트 격리  |
          v                          v                      v
+------------------------------+  +-----------------------------+  +---------------------------+
|  Cloud SQL PostgreSQL 18     |  | Cloud Storage 런타임 3종     |  |  오프라인 복구 검증 경로    |
|  (Private IP, verify-ca, 40) |  | 1) repro-bundles/           |  |  POST /v1/profiles/...    |
|  - 19개 물리 테이블           |  |    - 허용 헤더·PII 정제 번들 |  |    /verify-repair         |
|    (17 표준 + 2 UNLOGGED)    |  |    - 30일 Lifecycle,        |  |  - 실패 번들 + golden_    |
|  - 34개 보조 인덱스           |  |      soft_delete_policy=0   |  |    fixtures 100% 회귀 통과 |
|  - 월별 RANGE 파티션 3종      |  | 2) golden-fixtures/ (영속)  |  |  - POST /v1/profiles/...  |
|  - SKIP LOCKED + lease_token |  | 3) backups/ (보존 잠금)     |  |    /rollback (즉시 복구)  |
|  - 부모 ROW + 자식별 STATEMENT|  |    - pg_export_snapshot()   |  |  - POST /v1/runs/backfill |
|    불변 감사 원장 트리거      |  |      덤프 + 매니페스트      |  |    (bypass_http_cache)    |
+------------------------------+  +-----------------------------+  +---------------------------+
```

### 1.3 무엇으로 확인하는가 (Verify · 판정 기준)
- **규약 정확성**: `RFC 9309` §5.1~§5.2 예시, 빈 `Disallow:`·`Crawl-Delay:` 그룹 경계(`in_rule_section`), `%2A`/`%24` 리터럴 정규화, `O(N + M)` 선형 매칭, `401/403/407/451`/`429`/`5xx`/HTML Soft-404, `sitemaps.org 0.9` `<sitemapindex>`·`<urlset>` 경로 접두사·Expat DTD 금지·공용 `aiter_raw` 스트리밍 해제, `X-Robots-Tag` 다중 헤더·쉼표 포함 `unavailable_after`·`max-snippet:<N>`·`nofollow`·`nosnippet`, `/llms.txt` v2.1, `W3C TDMRep` `§6.1`·`§6.1.1`·`§6.7` 우선순위(`HTML <meta> > HTTP > tdmrep.json`) 및 엄격 정수(`type(val) is int`) 판별 전수 단위 테스트 통과.
- **종단 간 무오염·보안·멱등성**: 로컬 모의 커머스 서버 **16대 시나리오 (`S-01`~`S-16`)** 대상 ① 동일 배치 2회 실행 시 `304 Not Modified` 및 데이터베이스 중복 `0`건, ② `HTTP 429` 리스 반납 재스케줄링 백오프 복구 및 `401/403/407/451`/로그인벽/CAPTCHA/`TDMRep`/`noai`/`robots 429·5xx` 비우회 중단, ③ `httpx` + `Playwright` 양쪽 경로에서 `169.254.169.254`·`64:ff9b::169.254.169.254`·`fec0::1`·`2002:0808:0808::1`·`224.0.0.1`·`127.0.0.1` `302`/`fetch`/`<iframe>`/WebRTC/DNS 리바인딩 및 `HTTPS -> HTTP` 다운그레이드·동일 오리진 `302 -> /admin/secret` 차단, ④ `v1 -> v2` 마크업 드리프트 격리(PII·비밀 정제 번들) -> `verify-repair` 승격 -> `bypass_http_cache` 백필 복구 확인.
- **동시성·계층·품질**: 실물 `PostgreSQL 18`에서 8워커 병렬 배치 `UPSERT` 교착(`40P01`)·중복 오류(`21000`) `0`건, `SKIP LOCKED` + `lease_token` 좀비 덮어쓰기 `0`건, 미인덱싱 외래 키 `0`건, `compliance_audit_logs` 부모 및 자식 파티션 `UPDATE`/`DELETE`/`TRUNCATE` 차단 트리거 확인, 10개 런타임 `_a`/`_b` 계정 `cloudsqlsuperuser` 미소속 확인, `crawl_forge.core` 외부 입출력 임포트 `0`건(AST 피트니스), 핵심 게이트 변이 사멸률 `>= 80%`, `ruff`·`gitleaks`·`sqlfluff`·`kubeconform`·`source-header lint --strict` `0`건 위반.

### 1.4 어디까지이고 대가·한계는 무엇인가 (Limit & Trade-off · 의도적 제외 및 법령 공학 경계)
*(아래 법령 매핑은 기술적 안전장치 설계를 위한 공학적 경계이며 법률 자문이 아니다. 실제 외부 상용 대상 등록 전에는 반드시 약관 검토와 법률 자문을 선행하고 `crawl_targets.tos_reviewed_at_utc`를 기록해야 한다.)*

- **도메인 · 컴플라이언스 · 법령 공학 경계 (6건)**:
  1. **무단 침입·접근통제 비우회 (`정보통신망 이용촉진 및 정보보호 등에 관한 법률` 경계)**: 실제 상용 커머스 플랫폼 무단 수집, 로그인 필수 비공개 페이지 크롤링, `HTTP 401/403/407/451`·CAPTCHA·WAF 기술적 우회, 주거용 프록시 회전, TLS 지문(JA3/JA4) 스푸핑, 헤드리스 탐지 회피 플러그인은 원천 금지한다(모든 자동화 검증은 로컬 모의 커머스 서버로 격리).
  2. **사전 이용약관 검토 게이트 (`약관의 규제에 관한 법률` 및 `민법` 경계)**: 외부 상용 `crawl_targets`는 이용약관 검토 시각(`tos_reviewed_at_utc`) 없이는 데이터베이스 `CHECK` 제약과 API 게이트에서 활성화(`enabled = TRUE`)를 원천 차단한다(`is_mock_target = TRUE`는 `production` 환경에서 기동·실행 금지).
  3. **개인정보 원천 미수집 (`개인정보 보호법` 경계)**: 리뷰어 실명·닉네임·계정 식별자·연락처·이메일·주소 등 개인정보(PII) 컬럼을 스키마에서 배제하고, `product_reviews.body_excerpt`·`quarantined_records.target_url`·`compliance_audit_logs.target_url`·`ReproBundle` HTML/허용 헤더/JSON-LD까지 저장 전 결정론적 PII 정제를 강제한다.
  4. **저작물·성과물 무단 복제 방지 (`저작권법` 및 `부정경쟁방지 및 영업비밀보호에 관한 법률` 데이터 부정사용 경계)**: 상품 이미지·상세 설명 HTML 원문·데이터베이스 제작자 성과물의 대량 복제·재배포를 배제하고 사실 메타데이터(가격·통화·순위·재고·평점·정제 요약)만 최소한으로 수집하며, `W3C TDMRep`·`X-Robots-Tag: noai` 유보 신호와 호스트 예의 지연을 엄격 준수한다(`형법` 업무방해 예방 경계 포함).
  5. **단일 원시 통화 보존**: 국가별 실시간 환율 변환·정산 회계 엔진은 범위 밖이며 원시 ISO 4217 통화 코드(`KRW`, `JPY`, `USD`)와 정수 최소 단위(`list_price_minor`, `sale_price_minor`)만 보존한다.
  6. **사전 승인 없는 교차 도메인 확장 금지**: 사이트맵·리다이렉트·정본 링크(`<link rel="canonical">`)가 등록된 `crawl_targets` 오리진(또는 명시 허용된 `allowed_redirect_hosts`) 밖으로 벗어나면 즉시 차단한다.
- **아키텍처 · 운영 제외 경계 (6건)**:
  1. 초당 수만 요청 규모의 분산 검색엔진 크롤러(Apache Kafka + HBase + 전용 Redis 클러스터) 대신 일 수만~수십만 건 커머스 배치 파이프라인(`Cloud Run` + `PostgreSQL 18`)에 최적화한다. `Cloud SQL db-f1-micro`는 공유 코어·무 SLA 티어이며 `UNLOGGED` 조율 테이블은 장애 재기동 시 초기화되므로, 영속 컴플라이언스 차단 상태는 반드시 로그드 테이블 `origin_policies.compliance_blocked_until_utc`와 `crawl_targets.auto_paused_reason`에 동시 기록한다(상용 트래픽 확대 시 `db-custom` HA 티어로 상향).
  2. 실시간 스트리밍 수집(WebSocket/SSE 구독)은 배제하고 정기 배치(`Cloud Scheduler -> Cloud Run Jobs`) + 멱등 수동 백필(`POST /v1/runs/backfill`)만 지원한다.
  3. 라이브 수집 요청 경로 내 외부 거대 언어 모델 API 직접 호출은 금지한다(오프라인 실패 번들 기반 패치 작성·회귀 검증 승격만 허용).
  4. 멀티 리전 능동-능동 데이터베이스 복제는 배제하고 단일 리전(`asia-northeast3`) 일일 암호화 백업(`RPO <= 24시간`, `RTO <= 60분`)으로 경계를 둔다.
  5. 사내 조회 API의 조직 통합 SSO(SAML/OIDC) UI는 배제하고 서비스 간 전용 키 분리(`API_KEY`, `PROBE_KEY`, `METRICS_TOKEN`) + 향후 리버스 프록시 OIDC 위임 경계만 정의한다.
  6. 로컬 무설치 빠른 단위 검증은 `SQLite 3 WAL` 보조 어댑터를 허용하되, 파티셔닝·`SKIP LOCKED`·`ON CONFLICT` 병렬 잠금·자식 파티션 불변 트리거·역할 권한 분리는 반드시 실물 `PostgreSQL 18` 통합 테스트에서 확인한다.

---

## 2. 계층 분리 및 패키지 구조 (`Functional Core, Imperative Shell`)

```text
+------------------------------------------------------------------------------+
|  Layer 3: 진입점 · API · 모의 서버                                            |
|    crawl_forge.cli  |  crawl_forge.api (FastAPI)  |  crawl_forge.mock_commerce|
+---------------------------------------+--------------------------------------+
                                        | 호출
                                        v
+------------------------------------------------------------------------------+
|  Layer 2: 명령형 런타임 셸 (crawl_forge.runtime)                              |
|    frontier (PG UNLOGGED / 로컬 세마포어) | fetcher (httpx + SSRF + aiter_raw)|
|    ssrf_proxy (Playwright 로컬 포워드 프록시) | browser (Playwright 격리)     |
|    engine (배치·백필·리퍼 조율) | bundle_writer (GCS/로컬 정제 번들 저장)     |
+------------------+----------------------------------------+------------------+
                   | 호출                                   | 호출
                   v                                        v
+------------------------------------------+  +--------------------------------+
|  Layer 1: 영속성 어댑터 (crawl_forge.storage) |  Layer 0: 순수 코어 (core/)   |
|    postgres_store (psycopg 3 주 구현)      |    외부 I/O·프레임워크 import 0건 |
|    sqlite_store (로컬 단위 테스트 보조)     |    models · url_normalizer     |
|                                          |    robots · sitemap · bot_docs |
|                                          |    pii_redactor · dedup        |
|                                          |    extractor · validator       |
|                                          |    repair_harness              |
+------------------------------------------+  +--------------------------------+
```

- **불변 의존성 규칙**: `crawl_forge.core`는 `httpx`, `httpcore`, `fastapi`, `uvicorn`, `playwright`, `psycopg`, `sqlite3`, `socket`, `urllib.request`, `subprocess` 및 상위 패키지(`runtime`, `storage`, `api`, `mock_commerce`)를 일절 `import`하지 못한다(AST 아키텍처 피트니스 테스트로 빌드 시점 차단).

---

## 3. 봇 식별 · 기계 판독 문서 사전 판독 및 비우회 컴플라이언스 규약

모든 수집 요청은 대상 페이지 본문을 받기 전후로 아래 **7단계 컴플라이언스 게이트**를 순서대로 통과해야 한다. 또한 모든 `httpx` 요청은 `Accept-Encoding: gzip, identity`를 고정 송신하고 **`response.aiter_raw()` + 공용 `O(N)` 경계 스트리밍 해제기(`zlib.decompressobj(16 + zlib.MAX_WBITS)`, `<= 64 KiB` 입력 슬라이스 공급으로 `unused_data` `O(N)` 상한 보장, `max_length=65536`, 최대 gzip 멤버 `<= 1,024`개, 매 반복 `decompressor.eof` 검사 및 미종료 스트림 `EOFError`, `flush()` 크기 상한 오용 금지, `unconsumed_tail`/`unused_data` 다중 멤버 루프, 다중 헤더 `get_list("content-encoding")` 쉼표 분할 기준 미지원·중첩 인코딩 `br`/`zstd`/`deflate` 즉시 거절)**를 통과해 리소스별 압축/해제 상한(`/robots.txt` `500 KiB`/`500 KiB`, `tdmrep.json` `500 KiB`/`500 KiB`, `/llms.txt` `512 KiB`/`512 KiB`, 일반 HTML·JSON-LD `10 MiB`/`10 MiB`, `sitemap.xml(.gz)` `20 MiB`/`50 MiB`)을 강제한다.

### 3.1 `robots.txt` (`IETF RFC 9309`)
1. **명시적 봇 신원 (`RFC 9110 §10.1.5` · `RFC 9309 §2.2.1`)**: 모든 HTTP 요청에 `User-Agent: CrawlForgeBot/0.1 (+https://github.com/coralstay/crawl-forge)`를 고정 송신하고, 제품 토큰 `CrawlForgeBot`으로 대소문자 구분 없이 매칭한다.
2. **ABNF 줄·그룹 파싱 및 `in_rule_section` 경계 규약 (`§2.2.1`~`§2.2.4`)**:
   - UTF-8 BOM(`EF BB BF`)을 제거하고 `\r\n`, `\n`, `\r` 기준으로 줄을 분할한다. 각 줄에서 `#` 이후 인라인 주석을 제거하고 앞뒤 ASCII 공백(`SP`, `HTAB`)을 제거한다.
   - 파서는 불리언 상태 `in_rule_section`을 유지한다. `Allow:`, `Disallow:` (**빈 값 `Disallow:` 포함**), `Crawl-Delay:` 지시어를 만나면 `in_rule_section = True`로 전환한다. `in_rule_section == True` 상태에서 새 `User-Agent:` 줄이 나오면 즉시 새 그룹을 열고 `in_rule_section = False`로 초기화한다(따라서 빈 `Disallow:`나 `Crawl-Delay:` 뒤에 나오는 다른 봇 그룹 규칙이 `CrawlForgeBot` 그룹에 병합되지 않는다). `Sitemap:`, 빈 줄, 주석, 알 수 없는 지시어는 `in_rule_section`을 바꾸지 않는다(`§2.2.4`). 첫 `User-Agent:` 이전 규칙은 무시한다.
   - 일치하는 `User-Agent: CrawlForgeBot` 줄이 등장한 즉시(하위에 빈 `Disallow:`만 있더라도) 매칭된 그룹으로 등록해 `*` 폴백을 차단한다. 동일 제품 토큰 그룹이 여럿이면 단일 그룹으로 병합한다. 일치 그룹이 없으면 `*` 그룹을, `*`도 없으면 기본 허용을 적용한다.
   - 빈 값 `Disallow:` 및 빈 값 `Allow:`, 그리고 `/`로 시작하지 않는 비어 있지 않은 경로 규칙은 매칭 목록에서 무시한다(`§2.2.2`).
3. **퍼센트 인코딩 정규화 및 `O(N + M)` 선형 와일드카드 매처 (`§2.2.2`~`§2.2.3`)**:
   - 규칙 값에서 원시 `*`(연속 `***`는 단일 `*`로 축약)와 **규칙 문자열 맨 끝 바이트의 `$`**(문자열 중간의 `$`는 리터럴 문자)를 퍼센트 정규화 이전에 먼저 토큰화한다.
   - 리터럴 조각에 대해서만 `RFC 3986` 비예약 ASCII(`A-Z a-z 0-9 - . _ ~`) 퍼센트 인코딩을 디코딩하고, 남아 있는 예약·특수 `%XX`(예: `%2A`, `%24`, `%2F`, `%3F`, `%25`)는 디코딩하지 않은 채 16진수만 대문자화하며, `0x7F` 초과 원시 비ASCII 바이트는 UTF-8 대문자 `%XX`로 인코딩한다.
   - 매칭 대상 문자열은 정규화된 `path [ "?" query ]` (`#fragment` 제외, 항상 `/` 시작, 최대 `N <= 2,048` 바이트)이다.
   - 패턴을 `*` 기준으로 분할해 접두사·접미사 앵커와 중간 리터럴을 `str.find()`로 전진시키는 **`O(N + M)` 시간 · `O(1)` 추가 공간 선형 투포인터 알고리즘**을 사용한다(ReDoS 원천 차단).
   - 일치한 규칙 중 **정규화된 규칙 문자열의 UTF-8 옥텟 길이**가 가장 긴 규칙을 채택하며, 길이가 동일하면 `Allow`가 `Disallow`보다 우선한다. `/robots.txt` 경로 자체는 항상 암묵 허용한다.
   - **리소스 상한 및 보수적 Fail-Closed 오버플로 처리**: 정규화 규칙 길이 `M > 2,048` 바이트 또는 축약 후 `*` 개수 `> 32`개인 `Allow:` 규칙은 무시(Fail-Closed)한다. 반대로 상한을 초과한 `Disallow:` 규칙이 존재하거나 `500 KiB` 내 파싱된 규칙 총수가 `10,000`건을 초과하면 해당 오리진을 `Disallow: /`로 보수적 차단하고 감사 경고를 기록한다.
4. **`Crawl-Delay:` 및 `Sitemap:` 스코프 분리 (`§2.2.4`)**:
   - `Sitemap:`은 파일 전역으로 수집하고, `Crawl-Delay:`는 **매칭된 `User-Agent` 그룹(병합된 `CrawlForgeBot` 그룹 또는 `*` 폴백) 내부의 값만** 채택한다.
   - 유한한 비음수 소수(`math.isfinite(v) and v >= 0`)만 파싱하며(잘못된 토큰 무시), 매칭 그룹 내 복수 항목이 있으면 최댓값을 취한다.
   - `Crawl-Delay > 60.0`초이면 절대 하향 클램핑하지 않고 해당 호스트를 **보류(`DEFERRED_CRAWL_DELAY_EXCEEDED`)** 처리한다. 양수 `Crawl-Delay > 0`이 활성화된 오리진은 유효 동시성을 강제로 `1`로 축소한다.
5. **접근 결과 분류 · 리다이렉트 비재귀 · Soft-404 방어 · 캐시 TTL (`§2.3`~`§2.5`)**:
   - **리다이렉트 비재귀**: `/robots.txt` 요청의 리다이렉트 홉(최대 `5`회)에서는 무한 재귀를 막기 위해 `robots.txt` 재평가를 생략하되 SSRF 1~3차 검증, `HTTPS -> HTTP` 다운그레이드 금지, 3.6절 로그인·챌린지 경로 차단은 엄격히 적용하고, 최종 응답 규칙을 원래 요청 오리진에 귀속한다(`§2.3.1.2`). `5`회 초과 또는 리다이렉트 루프는 보수적 **`Unreachable`**(`DISALLOWED_ROBOTS_REDIRECT_LIMIT`)로 간주한다.
   - **3.6절 차단 선행 검사**: 상태 코드 분류 전에 모든 `/robots.txt` 응답에 대해 3.6절 비우회 차단(`401`/`403`/`407` -> `BLOCKED_HTTP_FORBIDDEN`, `451` -> `BLOCKED_HTTP_451`, 로그인·챌린지 리다이렉트 경로, 모든 상태 코드의 WAF 챌린지 헤더 -> `BLOCKED_ANTI_BOT_CHALLENGE`)을 **최우선 실행**한다.
   - **`200..299`**: `Content-Type` 미디어 타입이 `text/html`, `application/xhtml+xml`, `application/json`이거나 본문이 `<!doctype html`/`<html`로 시작하는 Soft-404/WAF 응답은 허용으로 오인하지 않고 보수적 차단(`DISALLOWED_ROBOTS_INVALID_CONTENT`)한다. 유효한 `text/plain`/빈 타입 본문만 `aiter_raw()` 최대 `500 KiB` (`512,000` 바이트)까지 읽어 `utf-8` (`errors="replace"`)로 디코딩한 뒤, 치환 문자(`U+FFFD`) 팽창으로 DB `CHECK (octet_length <= 512000)`가 실패하지 않도록 디코딩 후 문자열을 **다시 UTF-8 `<= 512,000` 바이트 경계로 절단한다. 원본 `500 KiB` 초과 또는 디코딩 후 UTF-8 `512,000` 바이트 재절단이 발생한 경우에만 말미 미완성 줄을 폐기**해 파싱·저장한다(절단 시 `Allow: /products/secret`이 `Allow: /pro`로 오파싱되는 사고 차단; 미절단 파일의 말미 개행 없는 최종 규칙은 그대로 보존).
   - **`429`**: `RFC 9309 §2.3.1.4` 예외 규정에 따라 `Unavailable`이 아닌 **`Unreachable`**(`DISALLOWED_ROBOTS_429`)로 분류하고 `Retry-After` 백오프를 적용한다.
   - **기타 비차단 `4xx` (`401`, `403`, `407`, `429`, `451` 제외, 예: `404`, `410`)**: `Unavailable` (`§2.3.1.3`) — 전체 허용으로 처리한다.
   - **`5xx`, DNS·TLS·연결 오류, 타임아웃**: `Unreachable` (`§2.3.1.4`).
   - **무모순 `429`/`5xx` 캐시 폴백 및 TTL**: `origin_policies.robots_last_success_at_utc`가 존재하고 `now() - robots_last_success_at_utc < 24시간`이면 직전 정상 캐시 규칙(`robots_rules_jsonb`)을 유지하면서 경고 로그·`robots_unreachable_since_utc` 갱신·조건부 재검증(`retry_ttl = 15분`)을 예약한다. 이때 폴백 캐시가 `RFC 9309 §2.4` 24시간 상한을 넘지 않도록 **`robots_expires_at_utc = min(robots_fetched_at_utc + INTERVAL '15 minutes', robots_last_success_at_utc + INTERVAL '24 hours')`**로 클램핑하고, 캐시 읽기 시에도 `now() - robots_last_success_at_utc < INTERVAL '24 hours'`를 재검증한다. 유효한 24시간 미만 캐시가 없거나 24시간이 경과한 경우에만 보수적 전면 거부(`DISALLOWED_ROBOTS_5XX` 또는 `DISALLOWED_ROBOTS_429`)를 발동한다. 정상 응답의 `robots_expires_at_utc`는 `robots_fetched_at_utc + TTL` (`TTL = min(Cache-Control: max-age, 86400)`, 누락 시 기본 `3,600`초, `max-age=0`/`no-cache` 시 `ETag`/`If-Modified-Since` 조건부 재검증 + 최소 `60`초 하한)로 계산한다.

### 3.2 `sitemap.xml` (`sitemaps.org 0.9`)
1. **탐색 및 `<sitemapindex>` · `<urlset>` 동일 오리진·경로 접두사 보안 범위 (`sitemaps.org 0.9`)**:
   - `robots.txt`의 `Sitemap:` 지시어를 우선 사용하고 선언이 없으면 `/sitemap.xml`을 1회 조회한다.
   - 경로 접두사는 항상 말미 `/`를 정규화(`dirname_with_slash("/catalog/sitemap.xml") == "/catalog/"`, 루트는 `"/"`)해 형제 디렉터리(`/catalog-admin/`) 오허용을 원천 방지한다.
   - **동일 오리진 규칙**: 정규화 URL `S`의 `<sitemapindex>` 하위 `<sitemap><loc>C</loc>`와 `<urlset>` 하위 `<url><loc>U</loc>`는 모두 **`S`와 동일한 정본 `(scheme, host, port)`이고 경로가 `dirname_with_slash(S.path)`로 시작하는 경우**에만 수용한다.
   - **교차 호스트 예외 (사전 승인 호스트·스킴 비다운그레이드·교차 오리진 컴플라이언스 필수)**: 대상 오리진 `T` 자체의 `/robots.txt`가 `Sitemap: <S>`를 명시하고, `T`가 `crawl_targets`에 등록되어 있으며, **`host(S) IN crawl_targets.allowed_redirect_hosts`**(§1.4 6항·§3.7.2 3단계와 100% 일치)이고 **`T`가 `https`일 때 `S` 역시 `https`**(`https -> http` 다운그레이드 시 `REJECTED_HTTPS_DOWNGRADE` 즉시 거부)인 경우에만 교차 호스트 사이트맵 `S`를 허용한다. `S` 및 하위 `<sitemap><loc>C</loc>`를 조회하기 전에 **반드시 `origin(S)` 자체의 `/robots.txt`, `/.well-known/tdmrep.json`, 3.6절 비우회 접근 차단 게이트를 통과**해야 하며, `S` 하위의 `<sitemap><loc>C</loc>`는 `origin(S)` + `dirname_with_slash(S.path)`를 만족하고 최종 `<url><loc>U</loc>`는 반드시 **`origin(U) == origin(T)`**를 만족해야 한다(제3자 도메인이나 `origin(S)` 자체 주입 차단). 범위 위반 URL은 `DISALLOWED_SITEMAP_SCOPE`로 감사 기록하고 폐기한다.
   - 모든 `<sitemap><loc>`는 SSRF 1~3차 검증과 방문 URL 집합(순환 루프 차단)을 거치며, 재귀 깊이 최대 `2`단계, 총 사이트맵 파일 최대 `20`개, 파일당 최대 `50,000` URL 및 실행 전체 누적 상한 `min(50_000, target.max_urls_per_run)`을 강제한다. 발견된 모든 URL은 `RFC 3986` 정규화와 `robots.txt` 평가를 통과해야만 큐에 등록한다.
2. **파서 수준 XXE 금지 및 `aiter_raw()` 스트리밍 Gzip 폭탄 방어**:
   - UTF-16/UTF-32 우회를 막기 위해 `defusedxml` (`forbid_dtd=True`, `forbid_entities=True`, `forbid_external=True`) 또는 커스텀 Expat 파서(`StartDoctypeDeclHandler`, `EntityDeclHandler`, `UnparsedEntityDeclHandler`, `ExternalEntityRefHandler` 즉시 예외)로 **파서 수준 DTD·엔티티 전면 금지**(`INVALID_SITEMAP_XML`)를 강제한다.
   - 공용 `aiter_raw()` 스트리밍 해제기(압축 `20 MiB` 상한, `max_length=65536` 루프, 해제 `52,428,800` 바이트 `50 MiB` 하드 컷)와 XML `iterparse` (`elem.clear()`)를 결합하며, 네임스페이스 `{http://www.sitemaps.org/schemas/sitemap/0.9}`와 선택 평문 `.txt` 사이트맵(`text/plain`)을 모두 지원한다.
3. **W3C Datetime `<lastmod>` 파싱 및 우선순위 정렬**:
   - `YYYY`, `YYYY-MM`, `YYYY-MM-DD`, `YYYY-MM-DDThh:mmTZD`, `YYYY-MM-DDThh:mm:ss(.s)TZD` 전체 형식을 UTC 인식 `datetime`으로 정규화한다(누락 월/일/시각은 `01`/`00:00:00`, 누락 시간대는 `UTC`, 구문 오류 `<lastmod>`는 `None`).
   - 미래 `<lastmod>`는 `now_utc`로 클램핑하고, `lastmod DESC NULLS LAST, normalized_url ASC` 결정론 순서로 정렬한다.

### 3.3 `X-Robots-Tag`, `<meta name="robots">` 및 `<link rel="canonical">`
1. **`X-Robots-Tag` 다중 헤더, 쉼표 포함 날짜 및 `max-snippet` 파싱**:
   - `httpx`는 `response.headers.get_list("x-robots-tag")`, `Playwright`는 쉼표 결합을 막는 **`await response.header_values("x-robots-tag")`**로 헤더 줄을 개별 순회하고, 프록시가 결합한 단일 줄(`RFC 9110 §5.3`)도 `<bot>:` 범위 전환과 쉼표 포함 `unavailable_after:` 날짜(`ISO 8601`, `RFC 850`, `RFC 822`/`RFC 2822` 예: `Tue, 25 Jun 2024 15:00:00 GMT`)를 인식하는 상태 기반 렉서로 파싱한다.
   - 선행 `<token>:` 접두사를 봇 이름으로 해석하기 전에 알려진 매개변수형 지시어(`unavailable_after`, `max-snippet`, `max-image-preview`, `max-video-preview`)를 먼저 판별한다.
   - HTML `<meta name="robots">`/`<meta name="crawlforgebot">`는 `<head>` 내부 요소로 한정해 파싱한다(본문 `<body>` 위조 방지). 전역 규칙과 `crawlforgebot` 지정 규칙을 HTTP·HTML(3단계 렌더 후 DOM 포함) 전부에 대해 **가장 제한적인 합집합(Most-Restrictive Union)**으로 결합한다.
   - `noindex`, `none`, `noai`, `noimageai` 또는 만료된 `unavailable_after` 타임스탬프가 존재하면 적재를 차단하고 `DISALLOWED_X_ROBOTS_TAG` 또는 `DISALLOWED_META_ROBOTS`를 기록한다.
   - `nofollow`(및 `none`)가 존재하면 후속 링크 발견·큐 등록을 억제하고, `nosnippet` 또는 `max-snippet:0`이면 `product_reviews.body_excerpt`를 `NULL`로 저장하며, 양수 `max-snippet:<N>` (`0 < N < 300`)이면 `body_excerpt` 최대 길이를 `min(300, N)`으로 절단한다.
2. **정본 URL (`<link rel="canonical">` 및 `RFC 6596`/`RFC 8288` HTTP `Link:` 헤더)**:
   - HTTP `Link: <...>; rel="canonical"` (및 `RFC 8288` 비인용 `rel=canonical`) 헤더(`httpx`: `get_list("link")`, `Playwright`: `await response.header_values("link")`)와 HTML **`<head>` 내부 `<link>`**(공백 분리 소문자 `rel` 토큰에 `canonical` 포함)만 파싱한다. 상대 `href`는 교차 오리진 `<base href>`를 무시한 채 최종 응답 URL 기준으로 해석한 뒤 4.1절 `RFC 3986` 정규화(`<= 2,048B`, 유효 스킴, 백슬래시 없음)를 통과해야 한다.
   - 복수의 서로 다른 정본 URL이 충돌하거나, 교차 오리진이거나, 지정 경로가 `robots.txt` 금지 대상이면 무시하고 최종 응답 URL을 유지한다. 확정된 `canonical_url`은 `product_snapshots`와 `ranking_snapshots` 모두에 저장한다.

### 3.4 `/llms.txt` (`llmstxt.org v2.1`)
- `/llms.txt`는 `RFC 9309` 예외 대상이 아니므로 반드시 `robots.txt` 허용 확인을 통과한 뒤 SSRF 1~3차 검증·최대 `5`홉 리다이렉트·공용 `aiter_raw()` 최대 `512 KiB` 상한으로 조회한다.
- `Content-Type`이 `text/markdown` 또는 `text/plain`인 응답만 허용(`text/html` SPA Soft-404 거부)하며, v2.1 필수 `# Title` H1 제목이 존재할 때만 유효 문서로 파싱한다.
- 선택적 `Base URL:` 지시어는 `http`/`https` 동일 오리진·SSRF 검증 통과 시에만 수용(말미 `/` 보정)한다.
- `origin_policies.llms_metadata_jsonb` 갱신은 개별 상품 페이지가 아니라 **오리진 수준 탐색(`/llms.txt` 및 오리진 루트/홈페이지 `Link:`·`<head><link>` 태그)으로 한정**하고, 중복 제거 및 상한(`<= 64` URL, `<= 64 KiB` JSONB)을 강제해 JSONB 비대화와 동시 행 잠금 경합을 방지한다. `llms_expires_at_utc` TTL은 `Cache-Control: max-age` 상한 `86,400`초, 누락 시 기본 `3,600`초, 하한 `60`초를 적용한다. 고정 스키마: `{ "present": bool, "title": str | null, "baseUrl": str | null, "sections": [{ "heading": str, "links": [{ "label": str, "url": str }] }], "alternateMarkdownUrls": str[], "describedbyUrls": str[] }`.

### 3.5 `W3C TDMRep` (`CG-FINAL-tdmrep-20240510`)
- **`/.well-known/tdmrep.json` 탐색 규칙 (`§6.1` · `§6.1.1`)**:
  - 오리진 수준 정책 파일 `/.well-known/tdmrep.json`은 `robots.txt` 경로 금지 대상에서 예외 적용하되, SSRF 1~3차 검증·최대 `5`홉 리다이렉트(최종 응답 정책은 원래 요청 오리진에 귀속, 리다이렉트 홉에서 재귀 `robots.txt`/`tdmrep.json` 조회 면제)·공용 `aiter_raw()` `500 KiB` 상한·3.6절 차단 게이트(`401/403/407/451`/WAF)를 적용한다.
  - 상태 분류: `404`/`410`은 미존재(`unset`)로 처리한다. 반대로 `200..299` `text/html` Soft-404, 유효 JSON 배열 아님, `> 500 KiB` 초과, `> 5`홉 리다이렉트, `429`, 기타 비차단 `4xx` (`400`/`405` 등), `5xx`/타임아웃 불가 도달은 모두 보수적 Fail-Closed `DISALLOWED_TDM_UNREACHABLE`로 차단한다. `tdm_expires_at_utc` TTL은 `Cache-Control: max-age` 상한 `86,400`초, 기본 `3,600`초, 하한 `60`초를 적용한다.
  - 배열 내 규칙 평가는 `§6.1.1`에 따라 배열 순서상 최초 일치(`location` 대소문자 구분, 비예약 퍼센트 디코딩, 정규화 `path[?query]` 대상 선형 `*`/`$` 매칭)를 채택하며, 3.1절 3항과 동일한 규칙 상한(`location` 길이 `M <= 2,048B`, `* <= 32`, 총 규칙 수 `<= 10,000`건; 초과 시 보수적 유보 차단)을 강제한다.
- **규격 정본 우선순위 (`§6.7 Processing Priority`) 및 보수적 사전 단락(Pre-Fetch Short-Circuit) 경계**:
  - `/.well-known/tdmrep.json` 평가 결과가 해당 URL에 대해 **`tdm-reservation == 1`이면 `crawl-forge`는 보수적 Fail-Closed 사전 단락을 적용해 모든 경로(`httpx` 최초 요청, 리다이렉트 홉, `Playwright` 서브요청)에서 와이어 요청을 보내지 않고 즉시 차단**한다(`1 -> 0` 페이지 수준 완화 덮어쓰기는 의도적으로 비활성화하여 유보 경로에 단 1건의 트래픽도 보내지 않는다). 반대로 `tdmrep.json`이 `0` 또는 `unset`인 경로에서는 아래 낮은 계층에서 높은 계층 순서로 `0 -> 1` 강화 평가를 수행하며, 높은 계층이 `tdm-reservation`만 설정하고 `tdm-policy`를 생략하면 하위 계층의 유효 `tdm-policy`를 보존한다:
  1. **최하위**: 오리진 `/.well-known/tdmrep.json` (`§6.1` · `§6.1.1`).
  2. **중간**: 페이지 HTTP 응답 헤더 `tdm-reservation`, `tdm-policy` — `httpx`는 `response.headers.get_list(...)`, `Playwright`는 **`await response.header_values("tdm-reservation")` 및 `await response.header_values("tdm-policy")`**로 원시 헤더 목록을 추출한 뒤, **프록시 결합(`RFC 9110 §5.3`, 예: `tdm-reservation: 0, 1`)까지 방어하기 위해 `tdm-reservation`의 각 항목을 `,`로 분할하고 앞뒤 ASCII 공백(`SP`/`HTAB`)을 제거한 토큰 중 `("0", "1")`만 수집해 하나라도 `"1"`이면 보수적으로 `"1"` 확정**(없고 `"0"`이 있으면 `"0"`, 그 외 `unset`)한다. `tdm-policy`는 URI 내 쉼표 허용을 위해 분할하지 않고 원시 목록을 유지한다.
  3. **최상위**: HTML `<head>` 내 `<meta name="tdm-reservation">`, `<meta name="tdm-policy">` (**3단계 `Playwright` 렌더링 후 DOM에서 재평가 필수**, 복수 `<meta>` 충돌 시 `"1"` 우선).
- **엄격한 타입 파싱 규약 (`§5.1`)**:
  - `/.well-known/tdmrep.json` 내부 `tdm-reservation`은 **`type(val) is int and val in (0, 1)`**만 유효값으로 수용한다(`bool` `True`/`False`뿐만 아니라 Python에서 `1.0 == 1`인 `float` `0.0`/`1.0`까지 원천 거부; 그 외 값은 `unset`).
  - HTTP 헤더와 HTML `<meta>`는 앞뒤 ASCII 공백 제거 후 정확히 `"0"` 또는 `"1"`만 수용하며 그 외 값은 `unset`으로 처리한다.
- 최종 유효값이 `1`이면 해당 URL 적재를 금지하고 `DISALLOWED_TDM_RESERVATION`과 **5.4절 공용 URL 쿼리 정제를 거친 `tdm-policy` URL**을 `compliance_audit_logs.detail`에 기록한다(`tdm-policy` URL 조회 시에도 SSRF 1~3차 검증 적용).

### 3.6 비우회 접근 차단 게이트 (`HTTP 401/403/407/451` · 로그인 벽 · `CAPTCHA` · `WAF`)
- **실행 순서 고정**: 본 게이트는 **4.2절 재시도 로직보다 엄격히 먼저** 모든 HTTP 상태 코드(`/robots.txt`·`tdmrep.json`·콘텐츠 `401`, `403`, `407`, `451`, `429`, `503`, `200` 인터스티셜 포함)와 3단계 `Playwright` 메인 문서 응답·렌더 후 DOM에 대해 실행된다.
- **즉시 확정 차단 (Hard Block, 우회·재시도 `0`회)**:
  - 상태 코드 `401`, `403`, `407` -> `BLOCKED_HTTP_FORBIDDEN`
  - 상태 코드 `451` (법적 사유 불가) -> `BLOCKED_HTTP_451`
  - 로그인·인증·챌린지 경로 리다이렉트(`/login`, `/signin`, `/auth/`, `/captcha`, `/cdn-cgi/challenge-platform`) -> `BLOCKED_LOGIN_WALL` 또는 `BLOCKED_ANTI_BOT_CHALLENGE`
  - 챌린지 응답 헤더(`cf-mitigated: challenge`, `x-datadome-protected`, `x-amzn-waf-action: challenge`, `x-sucuri-block`) 또는 `403`/`429`/`503` 응답과 CAPTCHA 마커 결합 -> `BLOCKED_ANTI_BOT_CHALLENGE`
- **`HTTP 200 OK` 인터스티셜 오탐 방지 휴리스틱**: 정상 상품 페이지 `<head>`의 수동 `<script src="...recaptcha...">` 오탐을 막기 위해, `200 OK` 응답은 CAPTCHA·봇 챌린지 마커(`g-recaptcha`, `h-captcha`, `cf-turnstile`, `verify you are human`, `bot protection`)가 **인터스티셜 구조 신호**(챌린지 `<title>` `Just a moment...`/`Attention Required`/`Access Denied`, 챌린지 `<form action>`, 또는 상품 스키마·대상 DOM 마커 전무 + 소형 본문 `<= 64 KiB`)와 함께 나타날 때만 `BLOCKED_ANTI_BOT_CHALLENGE`로 판정한다.
- **슬라이딩 윈도 서킷 브레이커 및 24시간+영속 정지 (`target_origins` 명시 정의 및 통합 적용)**:
  - **`target_origins(target)` 정본 정의**: `crawl_targets.origin_url`이 `https://`이면 `{ origin_url } ∪ { f"https://{h}" for h in allowed_redirect_hosts }`를, `http://`이면 `http -> https` 허용 업그레이드까지 포괄하도록 **`{ f"{scheme}://{h}" for scheme in ("http", "https") for h in ({ host(origin_url) } ∪ set(allowed_redirect_hosts)) }`** (`testing` 모드에서는 명시적 테스트 포트 보존)를 해당 대상의 연관 오리진 집합으로 정의한다.
  - `target_origins(target)` 기준 `host_runtime_states`에서 **최근 15분간 확정 컴플라이언스 차단 누적 `>= 5`건 OR 연속 `>= 5`건**(`CICD_STRATEGY` 경보 #1과 일치) 발생 시 즉시 현재 실행을 `ABORTED_COMPLIANCE`로 중단하고, **차단이 발생한 오리진 및 기본 `crawl_targets.origin_url`의 `origin_policies.compliance_blocked_until_utc = now() + INTERVAL '24 hours'`와 `crawl_targets.enabled = FALSE`, `auto_paused_reason`, `updated_at_utc = now()`를 PostgreSQL에 영속 기록**한다. `POST /v1/runs/backfill`, `POST /v1/dlq/{dlqId}/replay`, `PATCH /v1/targets/{platformCode}`, 워커·드레이너 기동 단계 모두 `target_origins(target)` 전체에 걸쳐 `enabled = TRUE`, `(is_mock_target OR tos_reviewed_at_utc IS NOT NULL)`, `(CRAWL_FORGE_ENV != 'production' OR NOT is_mock_target)`, **`NOT EXISTS (SELECT 1 FROM origin_policies op WHERE op.origin_url = ANY(target_origins) AND op.compliance_blocked_until_utc > now())`** 조건을 강제하며, 운영자가 `PATCH /v1/targets/{platformCode}` (`clearAutoPause: true`)로 명시 해제할 때 **`target_origins(target)` 전체**의 `origin_policies.compliance_blocked_until_utc = NULL`과 `host_runtime_states`의 차단 카운터·윈도까지 일괄 초기화한다.

### 3.7 `SSRF` 3중 방어 (`httpx` + `Playwright` 전수 적용 · 27 CIDR · Fail-Closed 환경 격리)
1. **1차 (스킴 · 포트 · 문자열 · IDNA 후 비정규 IPv4 검증)**:
   - `http`/`https` 외 스킴(`file`, `ftp`, `gopher`, `data`, `javascript`), 사용자 정보(`user:pass@host`), 원시 백슬래시(`\`), 제어 문자(`0x00..0x1F`, `0x7F`), 공백, IPv6 영역 식별자(`%`)를 즉시 거부한다(`REJECTED_SSRF_POLICY`).
   - 비-IPv6 호스트명은 먼저 UTS #46 / IDNA2008 ASCII 변환(`ascii_host`)을 수행한 뒤 **비정규 숫자 IPv4 리터럴**(선행 0 8진수 `0177.0.0.1`·전각/유니코드 구분자 `0177。0。0。1`·16진수 `0x7f000001`·단축 1~3레이블 `127.1`·`2130706433`·`>255` 옥텟)을 즉시 거부해 OS·파서 간 SSRF 차이를 원천 봉쇄한다.
   - 아웃바운드 TCP 포트는 `{80, 443}`만 허용한다(비표준 포트는 `CRAWL_FORGE_ENV == "testing"`의 `CRAWL_FORGE_ALLOWED_TEST_HOSTS` 루프백 `(ip, port)` 정확 일치에 한해 허용).
2. **2차 (전 리다이렉트 홉 수동 검증 — 동일·교차 오리진 무관)**:
   - `httpx.AsyncClient`는 반드시 `follow_redirects=False`, `trust_env=False`, 무상태 쿠키(모든 응답 `Set-Cookie` 폐기)로 초기화한다.
   - 최대 `5`홉까지 **동일 오리진과 허용된 교차 오리진 리다이렉트 홉 모두에 대해** 다음 6단계를 빠짐없이 재실행한다: ① `Location` `CR`/`LF` 차단 및 1차 URL 검증(`<= 2,048B`, 포트, 스킴), ② **`https -> http` 다운그레이드 즉시 차단(`REJECTED_HTTPS_DOWNGRADE`)**, ③ 대상 호스트가 동일 정본 오리진 또는 `crawl_targets.allowed_redirect_hosts`에 속하는지 확인, ④ 3.6절 로그인·챌린지 경로 검사, ⑤ 오리진 정책 부트스트랩 요청(`/robots.txt` 및 `/.well-known/tdmrep.json`)이 아닌 경우 새 정규화 URL에 대한 **`robots.txt` 및 `tdmrep.json` 재평가**, ⑥ URL이 바뀐 홉에서 `If-None-Match`·`If-Modified-Since` 헤더 제거(교차 오리진 홉은 `Cookie`·`Authorization`도 제거) + 3차 DNS/IP 고정 연결.
3. **3차 (비동기 DNS 해석 · 선차단 재귀 공인 IP 검증 · 소켓 IP 고정 TLS SNI)**:
   - `await asyncio.wait_for(asyncio.get_running_loop().getaddrinfo(...), timeout=5.0)`으로 비동기 해석한다.
   - 해석된 모든 주소는 아래 **`is_public_routable_ip(ip)` 함수**를 통과해야 한다(**언래핑 전**에 플래그와 27개 CIDR 차단 목록을 먼저 평가해 `2002::/16`·`2001::/32` 조기 반환 우회를 원천 차단한다):
     1. IPv6 영역 식별자(`%`) 포함 시 즉시 거부.
     2. `not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified or getattr(ip, "is_site_local", False)`이면 즉시 거부.
     3. **27개 명시 CIDR 차단 목록 (`references/sync_references.py` `BLOCKED_NETWORKS`와 1:1 동일)**: `0.0.0.0/8`, `10.0.0.0/8`, `100.64.0.0/10`, `127.0.0.0/8`, `169.254.0.0/16`, `172.16.0.0/12`, `192.0.0.0/24`, `192.88.99.0/24`, `192.168.0.0/16`, `198.18.0.0/15`, `224.0.0.0/4`, `240.0.0.0/4`, `::/96`, `::ffff:0:0/96`, `::ffff:0:0:0/96`, `64:ff9b::/96`, `64:ff9b:1::/48`, `100::/64`, `2001::/32`, `2001:db8::/32`, `2002::/16`, `3fff::/20`, `fc00::/7`, `fe80::/10`, `fec0::/10`, `ff00::/8`, `fd00:ec2::254/128`.
     4. 위 선차단을 통과한 IPv6 주소에 대해 `ip.ipv4_mapped`, `ip.sixtofour`, `ip.teredo`가 존재하면 언래핑된 IPv4 주소를 재귀 검증한다.
   - 커스텀 `httpcore.AsyncNetworkBackend`는 검증 통과한 IP 목록만 순회해 소켓을 열고(폴백 시 DNS 재조회 금지), `start_tls(server_hostname=original_host)`로 TLS SNI 및 인증서 호스트 검증을 유지한다.
4. **Fail-Closed 테스트 허용 목록 (`CRAWL_FORGE_ALLOWED_TEST_HOSTS`)**:
   - `CRAWL_FORGE_ENV == "testing"`(소문자 정확 일치) 환경에서만 `CRAWL_FORGE_ALLOWED_TEST_HOSTS` (예: `127.0.0.1:18080`, `[::1]:18080` — 엄격히 루프백 `(ip, port)` 정확 튜플 일치만 허용하며 프록시 자체 포트 및 `5432` DB 포트 제외)를 허용해, 테스트 중에도 `169.254.169.254`·`fec0::1`·`3fff::1`·`10/8`·`192.168/16`을 실물 그대로 차단한다. `CRAWL_FORGE_ENV != "testing"`에서 해당 변수가 비어 있지 않으면 기동 시 즉시 치명 오류(Fail-Fast)로 종료한다.
5. **3단계 `Playwright` Chromium 전수 SSRF · 컨텍스트 프록시 인증 · WebSocket/WebRTC/QUIC · CDP `3xx` · 서브요청 컴플라이언스 격리**:
   - Chromium 네이티브 스택·UDP·QUIC 우회를 차단하기 위해 `crawl_forge.runtime.ssrf_proxy`가 로컬 임시 포트(`127.0.0.1:<ephemeral_port>`)에서 로컬 SSRF 강제 HTTP/CONNECT 포워드 프록시를 기동하고 Chromium을 아래 10종 필수 플래그로 실행한다:
     - `--proxy-server=http://127.0.0.1:<ephemeral_port>`, `--proxy-bypass-list=<-loopback>`, `--disable-features=AsyncDns`, `--host-resolver-rules="MAP * ~NOTFOUND , EXCLUDE 127.0.0.1"`, `--force-webrtc-ip-handling-policy=disable_non_proxied_udp`, `--disable-quic`, `--disable-background-networking`, `--disable-component-update`, `--dns-prefetch-disable`, `--no-pings`.
   - **동시 컨텍스트 정책 격리 (`Proxy-Authorization`)**: 각 `browser.new_context(proxy={"server": f"http://127.0.0.1:{port}", "username": context_id, "password": context_token})`에 고유 컨텍스트 인증 정보를 부여해 `ssrf_proxy`가 모든 HTTP/`CONNECT` 연결에서 `Proxy-Authorization`을 검증(미인증 시 `407`)하고 컨텍스트별 허용 호스트(`origin` + `allowed_redirect_hosts`)와 전송량 상한(`20 MiB`)을 정확히 격리한다.
   - **엄격한 `ssrf_proxy` 포트·다운그레이드·프로토콜 업그레이드·홉바이홉 헤더 차단 정책**: 운영 `https` 타깃 컨텍스트에서는 **`CONNECT <allowed_host>:443`만 허용**하고 모든 평문 `http://` 요청과 `443` 외 모든 `CONNECT` 포트(`ws://` 80번 다운그레이드·`8443` 터널링 포함)를 즉시 거절한다. 운영 `http` 오리진은 포트 `80`(평문, 단 **`Upgrade` 헤더 또는 `Connection: ...upgrade...` 포함 시 `403` 즉시 거부** 및 `RFC 9110 §11.7.2`·`§7.6.1`에 따라 상류 전달 전 **`Proxy-Authorization`·`Proxy-Connection` 홉바이홉 헤더 반드시 제거**) 또는 `443`(`CONNECT`)만 허용하고, `testing` 모드는 프록시 자체 포트를 제외한 `(resolved_ip, port) in ALLOWED_TEST_TUPLES`만 허용(평문 HTTP `Upgrade:` 거부 및 `Proxy-Authorization`/`Proxy-Connection` 제거 동일 적용)하며, 모든 아웃바운드 연결은 비동기 DNS 후 **`asyncio.open_connection(verified_ip, port)` IP 고정**을 강제한다.
   - **WebSocket · SSE · WebRTC · Web Worker · 팝업 전면 차단**: `BrowserContext`에 `service_workers="block"`, `context.route_web_socket("**/*", lambda ws: ws.close())`, 그리고 `window.RTCPeerConnection`·`window.webkitRTCPeerConnection`·`window.WebSocket`·`window.EventSource`·**`window.Worker`·`window.SharedWorker`·`window.open`** 호출 시 즉시 예외를 던지는 `context.add_init_script(...)`를 주입한다. 또한 `context.on("page", ...)`로 주 페이지 외 생성되는 모든 예기치 않은 팝업을 즉시 `close()`해 단일 페이지 경계 밖 탈출을 원천 봉쇄한다.
   - **컨텍스트 전역 서브요청(`fetch`/`XHR`/`<iframe>`/`script`) · 팝업 경합 · 교차 오리진 OOPIF · 서버 `3xx` 와이어 전송 전 차단**:
     - 페이지 단위가 아닌 **컨텍스트 전역 `context.route("**/*")`**로 ① **`route.request.frame.page != main_page`인 모든 팝업 요청(`<a/form target="_blank">` 경합 포함)을 무조건 즉시 `abort()`**하고, ② 이미지·폰트·미디어·광고/트래커를 `abort()`하며, ③ **비-메인 프레임(`route.request.frame != main_page.main_frame`)의 모든 교차 오리진(동일 사이트 서브도메인 `Origin-Agent-Cluster` 포함) `document`/`iframe` 네비게이션을 무조건 즉시 `abort()`**해 Out-of-Process Iframe (`OOPIF`)의 CDP 세션 이탈을 원천 차단한다. 통과 대상 **모든 `http`/`https` 요청(메인 문서, 동일 오리진 `iframe`, `fetch`, `xhr`, `script`)**에 대해 `route.continue_()` 전에 §4.1 URL 검증, `HTTPS -> HTTP` 금지, 허용 호스트, §3.6 로그인/챌린지 경로, **`robots.txt` 및 `tdmrep.json` 평가**를 수행해 금지 시 즉시 `abort()`하고 감사 기록을 남긴다.
     - HTTPS 서버 측 `3xx` 리다이렉트가 금지 경로(`/admin/secret`)나 `> 5`홉 또는 비-메인 프레임 교차 오리진 OOPIF로 와이어 요청을 보내기 전에 차단하기 위해 페이지별 **Chrome DevTools Protocol 세션(`context.new_cdp_session(page)` -> `Fetch.enable(patterns=[{"requestStage": "Response"}])`)**으로 `301/302/303/307/308`의 `Location` 헤더를 `<= 5`홉·다운그레이드·허용 호스트·§3.6 경로·`robots.txt`·`tdmrep.json`에 대해 검증하고, 특히 **비-메인 프레임(`frameId != main_frame_id`)의 `3xx` 리다이렉트가 메인 프레임 정본 오리진을 벗어나는 경우를 포함해** 모든 위반 시 즉시 `Fetch.failRequest`로 차단한다.

---

## 4. 예의 프런티어 · 백오프 · URL 정규화 · 중복 감지

### 4.1 `RFC 3986` (`§6.2.2.2` -> `§6.2.2.3`) + IDNA URL 정규화 및 크롤러 트랩 방어
- 원시 백슬래시(`\`), 제어 문자(`0x00..0x1F`, `0x7F`), 공백, 잘못된 퍼센트 시퀀스(`%ZZ`, 불완전 `%`), 호스트 내 IPv6 영역 식별자(`%`) 포함 URL은 즉시 거부한다.
- 스킴 소문자화; 호스트명이 대괄호 IPv6 리터럴(`[::1]`)이면 IDNA2008 변환에서 제외하고 `ipaddress.IPv6Address.compressed`로 정규화하며, 도메인명 호스트는 UTS #46 / IDNA2008 ASCII Punycode 변환 + 소문자화 + 말미 루트 점(`.`) 제거(빈 레이블·`..` 거부, **IDNA 변환 후 비정규 숫자 IPv4 리터럴(8진수·16진수·단축 1~3레이블·`>255` 옥텟) 즉시 거부** -> 정본 `origin_url = scheme://host[:non-default-port]` 통일)를 적용한다. 기본 포트(`http:80`, `https:443`) 및 빈 포트 `:`를 제거한다.
- **정규화 실행 순서 엄수 (`%2e%2e` 경로 탈출 차단)**: 빈 경로는 `/`로 보정한 뒤, **먼저 `RFC 3986 §6.2.2.2` 퍼센트 인코딩 정규화**를 경로와 쿼리 모든 토큰에 적용해 비예약 ASCII `%XX` (`%2e`/`%2E` -> `.` 포함)를 디코딩하고 `0x7F` 초과 원시 비ASCII 바이트를 UTF-8 대문자 `%XX`로 인코딩하며 남아 있는 예약 `%XX` (`%2F`, `%3F`, `%26`, `%3D`, `%2B` 포함)는 16진수만 대문자화한다. **그 직후 `RFC 3986 §6.2.2.3` `remove_dot_segments`(`..`는 `/`에서 클램핑)**를 실행해 `/catalog/%2e%2e/admin/secret`이 반드시 `/admin/secret`으로 정규화되도록 보장한다.
- 쿼리 파싱에는 `+`를 공백으로 훼손하는 `urllib.parse.parse_qsl`을 사용하지 않고 원시 `&`/`=` 직접 분할로 빈 값 키(`?in_stock`)와 `+` 대 `%20` 차이를 100% 보존한다. 프래그먼트(`#...`)와 빈 말미 `?`를 제거한다.
- 원시 쿼리 파라미터 수 `> 64`이면 즉시 거부하고, 전역 추적·세션 파라미터(대소문자 무관: `utm_*`, `fbclid`, `gclid`, `gbraid`, `wbraid`, `msclkid`, `mc_cid`, `mc_eid`, `yclid`, `igshid`, `_ga`, `_gl`, `jsessionid`, `phpsessid`) 및 플랫폼별 `crawl_targets.strip_query_params`(예: `ref`)를 제거한 뒤 키·값 사전순으로 정렬한다.
- **하드 상한**: 최종 정규화 URL UTF-8 길이 `<= 2,048` 바이트(`normalized_url_sha256 CHAR(64)` 고유 키 병행), 경로 깊이 `<= crawl_targets.max_path_depth` (기본 `8`), 제거 후 쿼리 파라미터 수 `<= crawl_targets.max_query_params` (기본 `12`), 실행당 최대 URL `<= crawl_targets.max_urls_per_run` (기본 `10,000`).

### 4.2 호스트별 예의 프런티어, `ETag/304` 및 `HTTP 429` 백오프
- **자기 치유 동시성 리스·지연 (`PostgreSQL 18 UNLOGGED` `host_runtime_states`)**:
  - `host_runtime_states.active_leases_jsonb` (`{ "<lease_uuid>": <expires_at_epoch> }`, 개별 요청 리스 만료 `max(45s, PLAYWRIGHT_TIMEOUT_MS/1000 + 15s)`)를 짧은 트랜잭션(`SELECT ... FOR UPDATE` / `ON CONFLICT DO UPDATE`)으로 관리한다. 슬롯 획득 시 만료된 엔트리를 먼저 정리(prune)한 뒤 남은 슬롯 수 `< effective_max_concurrency`(`robots.crawl_delay > 0`이면 `1`, 아니면 `target.max_concurrency` 기본 `2`)와 `next_allowed_at_utc <= now()`(`max(target.politeness_delay_ms, robots.crawl_delay_ms)`)를 검증한다. 워커가 `OOMKilled` (`SIGKILL`)로 비정상 종료하더라도 최대 45초 내 슬롯이 자동 치유되어 영구 교착이 발생하지 않는다.
- **조건부 요청 (`RFC 9110 §13`) — 4단계 검증 후 캐시 기록**:
  - `crawl_runs.bypass_http_cache == FALSE`일 때만 `http_cache_entries`의 `etag`·`last_modified`를 송신해 `304 Not Modified` 수신 시 파싱·DB 쓰기를 생략한다.
  - **`http_cache_entries` 갱신은 반드시 4단계 8종 불변식 검증이 통과한 직후에만 수행**해 드리프트 시점의 `ETag`가 사후 백필을 방해하지 않게 한다.
- **리스 즉시 반납 재스케줄링 및 10분 `429` 서킷 브레이커**:
  - 3.6절 비우회 차단 게이트를 통과한 `HTTP 429` (`RFC 6585`)·`503` 및 일시 네트워크 오류에 한해 **총 최대 `max_attempts` (기본 `3`, 최초 1회 + 재시도 2회)** 시도한다.
  - 대기 시간은 `Retry-After` 헤더(초 또는 HTTP-Date, `[0, 60]`초 클램핑) 우선, 없으면 `Full Jitter` (`uniform(0, min(60, 1.5 * 2^attempt))`)를 적용한다.
  - **워커는 대기 시간 동안 `CLAIMED` 리스를 붙잡고 슬립하지 않는다.** 즉시 `UPDATE crawl_jobs SET status='PENDING', next_attempt_at_utc = now() + $backoff, lease_token=NULL, lease_expires_at_utc=NULL WHERE job_id=$1 AND status='CLAIMED' AND lease_token=$2`로 리스를 반납하며, 능동 실행 중인 잡은 `LIMIT effective_max_concurrency` 선점 + 주기적 리스 하트비트 갱신(6.4절)으로 `Crawl-Delay`·`Playwright` 대기 중 오판 만료를 원천 차단한다.
  - 동일 오리진에서 **최근 10분 내 `HTTP 429`가 `>= 10`회 누적**(`CICD_STRATEGY` 경보 #3과 일치)되면 `host_runtime_states.rate_429_cooldown_until_utc = now() + 300s`로 호스트 서킷을 개방하고, 최대 시도 횟수를 소진한 작업만 `dead_letter_jobs` (`UQ (job_id)`)로 격리한다.

---

## 5. 3단계 추출 · 8종 불변식 · 정제 실패 번들 및 파서 복구 하네스

### 5.1 3단계 추출 에스컬레이션 및 `SelectorProfile` · `JSON-LD` 결정론 규칙
1. **교차 단계 `external_product_id` 우선순위 통일**: 1~3단계 어느 경로로 추출되더라도 상품 시계열 분열을 막기 위해 `rules_jsonb.product.externalIdFromUrl` > `JSON-LD productID` > `JSON-LD sku` > `rules_jsonb.product.externalId` 고정 우선순위를 적용한다.
2. **1단계 (`json_ld`) 결정론 규칙**:
   - 문서 내 모든 `<script type="application/ld+json">` 블록을 순회하며 개별 블록 JSON 구문 오류는 건너뛴다(`@graph` 배열 및 문자열/배열 `@type` 지원, `http(s)://schema.org/` 접두사 정규화).
   - 다중 `offers[]` 배열은 `availability` (`InStock` > `PreOrder` > 기타) 필터 후 양수 최저 유효 가격 오퍼를 결정론적으로 선택하며, `AggregateOffer`는 `offers[]` 부재 시 `lowPrice`를 사용한다.
   - 모든 금액 문자열(쉼표·소수점 포함)은 부동소수점(`float`)을 금지하고 **`decimal.Decimal` + ISO 4217 최소 단위 지수(`KRW: 0`, `JPY: 0`, `USD: 2`)**로 반올림 오류 없이 정수 `BIGINT` (`*_minor`) 변환한다.
   - `priceSpecification` (`priceType=ListPrice`)가 있으면 `list_price_minor`로 추출하고, 표준 `Offer`에 정가가 별도 없으면 2단계 정적 HTML 정가 보조 선택자를 우선 확인한 뒤 여전히 부재하면 `list_price_minor = sale_price_minor`, `list_price_inferred = TRUE`로 명시 표기한다. `Review` 노드의 `author`·`email`·`telephone`·`address` 필드는 원천 무시한다.
3. **2단계 (`static_html`) 및 `SelectorProfile` (`rules_jsonb`) 고정 스키마**:
   - 1단계가 필수 필드를 채우지 못하면 `selector_profiles` 활성 버전(`profile_version INTEGER > 0`, 단조 증가)의 선언형 CSS 선택자로 추출한다.
   - ReDoS 공격을 막기 위해 임의 정규식 추출기는 허용하지 않으며, 허용 변환기는 내장 결정론 파서(`text`, `attr:<name>`, `digits_decimal`, `iso_currency`, `rating_decimal`, `int_count`, `url_path_segment:<idx>`)로 제한한다.
   - `rules_jsonb` 정본 JSON 구조:
     `{ "schemaVersion": 1, "product": { "externalIdFromUrl": ..., "externalId": ..., "name": ..., "listPrice": ..., "salePrice": ..., "currency": ..., "rating": ..., "reviewCount": ... }, "ranking": { "keywordSource": "job_meta" | "selector", "keywordSelector": str | null, "itemSelector": ..., "rank": ..., "externalId": ..., "url": ... }, "review": { "itemSelector": ..., "externalReviewId": ..., "rating": ..., "body": ..., "publishedDate": ... }, "dynamic": { "dynamicRootMarker": str | null, "waitForSelector": str | null } }`.
4. **3단계 (`dynamic_browser`) 엄격 에스컬레이션 및 렌더링 후 전수 컴플라이언스 재검사**:
   - 대상 페이지가 3.6절 차단 게이트를 통과하고, 1·2단계에서 필수 필드를 얻지 못했으며, **`rules_jsonb.dynamic.dynamicRootMarker`로 사전 검증된 정상 SPA 루트 마커가 감지된 경우**에만 3단계로 에스컬레이션한다.
   - 3단계 렌더링 중 및 완료 직후 추출에 진입하기 전에 반드시 다음 3가지를 **전수 재검사**한다:
     - (a) 메인 문서뿐만 아니라 **`page.on("response")`로 포착된 모든 동일 오리진·허용 리다이렉트 호스트의 `document`/`iframe`/`fetch`/`xhr` 응답**에 대해 `response.status`, WAF 챌린지 헤더(`401/403/407/451` 포함), 및 다중 원시 컴플라이언스 헤더(**`await response.header_values("x-robots-tag")`, `await response.header_values("tdm-reservation")`, `await response.header_values("tdm-policy")`** — 쉼표 결합을 유발하는 `response.headers` 사용 금지)를 비동기 태스크 목록(`pending_response_checks`)에 등록해 검사한다(단 `await response.header_values("link")` `rel="canonical"` 추출은 서브요청 오염을 막기 위해 **최종 메인 프레임 네비게이션 응답으로 한정**). **DOM 추출 진입 직전과 DB 커밋 직전에 `while pending_response_checks:` 루프로 큐가 완전히 빌 때까지 `await asyncio.gather(...)` 드레인 배리어를 수행**해 지연 응답 경합 없이 어느 하나라도 차단·유보 시 즉시 추출 중단 및 감사 기록
     - (b) CDP `Fetch` 리다이렉트 검사와 전체 `request.redirected_from` 체인 및 최종 `page.url`에 대한 `allowed_redirect_hosts`, `HTTPS -> HTTP` 다운그레이드 금지, 로그인·챌린지 경로, `robots.txt`, `tdmrep.json` 평가
     - (c) 렌더 후 DOM `<head>`의 `<meta name="robots">`, `<meta name="crawlforgebot">`, `<meta name="tdm-reservation">`, `<link rel="canonical">` 및 3.6절 인터스티셜 판별

### 5.2 격리 `Playwright` 워커 운영 규약 (OOM · 좀비 · SSRF 방어)
- 워커 컨테이너 이미지 `ENTRYPOINT`를 **`["tini", "--", "crawl-forge"]`** (`PID 1` `tini` 고정, Cloud Run Jobs는 `command`를 덮어쓰지 않고 `args`만 바인딩; API 이미지는 `ENTRYPOINT ["tini", "--"]`, `CMD ["uvicorn", ...]`)로 강제하고, 브라우저 재활용·종료 시 Chromium 프로세스 그룹 전체를 회수해 `<defunct>` 좀비 누적을 원천 차단한다.
- 3.7절 5항의 컨텍스트별 인증 로컬 SSRF 포워드 프록시, Chromium 10종 보안 플래그, `service_workers="block"`, `route_web_socket` 및 `RTCPeerConnection`/`WebSocket`/`EventSource`/`Worker`/`SharedWorker`/`window.open` 차단 init script, `context.on("page")` 팝업 차단, `context.route("**/*")` 컨텍스트 전역 서브요청·OOPIF 차단 게이트 및 CDP `Fetch` `3xx` 차단을 필수 적용한다.
- `wait_until="networkidle"`을 금지하고 `wait_until="domcontentloaded"` + `wait_for_selector(timeout=10_000)` + 페이지 전체 하드 타임아웃 `CRAWL_FORGE_PLAYWRIGHT_TIMEOUT_MS` (기본 `20,000` ms)를 적용한다.
- 요청마다 독립 `BrowserContext`를 생성해 `finally`에서 `close()`하며, 환경 변수 **`CRAWL_FORGE_BROWSER_RECYCLE_PAGES`** (기본 `200`, 장애 시 코드 배포 없이 `50`으로 하향 조정 가능)마다 Chromium 프로세스를 재시작한다.
- Cloud Run 환경에서는 `--disable-dev-shm-usage`를 기본 활성화하고, 선택 자가 호스팅 Kubernetes 참조 프로필에서는 `emptyDir: { medium: Memory, sizeLimit: 512Mi }` `/dev/shm` 마운트와 아웃바운드 차단 `NetworkPolicy`를 병행한다.

### 5.3 8종 불변식 검증 · PII 정제 · 연속 `DEGRADED_DRIFT` 판정 공식
적재 직전 순수 도메인 `crawl_forge.core.validator`가 아래 불변식을 검증한다(직전 정상 가격은 배치 청크 단위로 일괄 조회해 순수 함수에 주입하므로 코어 내부 DB I/O `0`건 유지):
1. `EMPTY_EXTERNAL_PRODUCT_ID`: 상품 식별자 공백
2. `EMPTY_PRODUCT_NAME`: 상품명 공백
3. `NON_POSITIVE_LIST_PRICE`: `list_price_minor <= 0`
4. `NON_POSITIVE_SALE_PRICE`: `sale_price_minor <= 0`
5. `SALE_EXCEEDS_LIST_PRICE`: `sale_price_minor > list_price_minor`
6. `RATING_OUT_OF_RANGE`: `rating_score` 미유효(`not 0.0 <= score <= 5.0`)
7. `RANK_OUT_OF_RANGE`: `rank_position` 미유효(`not 1 <= rank <= 10_000`)
8. `ABNORMAL_PRICE_SWING` 및 `INVARIANT_CURRENCY_CHANGE`:
   - 최신 정규 배치에서는 `product_latest_prices`에서 1회 일괄 조회하고, **과거 시점 백필(`snapshot_bucket < last_snapshot_bucket`)에서는 미래 가격 오비교를 막기 위해 `product_snapshots`에서 `[snapshot_bucket - 30일, snapshot_bucket)` 범위의 직전 스냅샷을 인덱스 #15(`ix_product_snapshots_sku_keyset`)로 일괄 조회**한다.
   - 직전 기록이 없으면(최초 관측) 통과하고, 통화가 바뀌면 `INVARIANT_CURRENCY_CHANGE`로 격리하며, 동일 통화에서 `abs(new_minor - prev_minor) * 100 > prev_minor * 80`이고 만료 전 `price_swing_overrides` 행이 없으면 `ABNORMAL_PRICE_SWING`으로 격리한다.
- **리뷰 자유 텍스트 PII 결정론 정제 (`product_reviews.body_excerpt`)**:
  - `crawl_forge.core.pii_redactor`가 휴대전화·유선전화, 이메일, 주민등록번호 패턴, 카드·계좌 숫자열, 민감 쿼리 포함 URL을 `[REDACTED_PII]`로 치환해 PII가 제거된 전체 정규화 본문(`redacted_normalized_body`)을 생성한 뒤, **① 비가역 해시인 `review_fingerprint`와 64비트 `SimHash`를 `redacted_normalized_body` 기준으로 먼저 계산**하고, **② 저장 열 `body_excerpt`에 한해 `nosnippet`/`max-snippet:0` (`NULL`) 또는 `min(300, max_snippet)` 절단을 적용해 DB에 저장**한다(`nosnippet` 페이지에서 `external_review_id`가 없는 서로 다른 리뷰가 빈 문자열로 해시 충돌해 유실되는 사고 차단).
  - `review_fingerprint`는 플랫폼이 비개인정보 `external_review_id`를 제공하면 `SHA-256(external_review_id)`, 없으면 `SHA-256(published_date || '|' || rating_score || '|' || redacted_normalized_body)`를 사용한다.
- **배치 오염 차단 게이트 (`DEGRADED_DRIFT`) 연속 공식 및 종료 상태 우선순위**:
  - 분모 `attempted_extract_pages`는 **1~3단계 추출에 실제 진입한 페이지(잡) 수**로 한정하고(`304`, 컴플라이언스 차단, `404`, 네트워크/DLQ 제외), 분자 `quarantined_pages` 역시 동일한 페이지 단위로 계수한다.
  - `5..7`페이지 사각지대가 없는 연속 정수 공식: **`attempted_extract_pages > 0` AND (`(quarantined_pages >= 5 AND quarantined_pages * 10 > attempted_extract_pages)` OR `(quarantined_pages * 2 > attempted_extract_pages)`)**이면 `DEGRADED_DRIFT`로 마킹한다(`CICD_STRATEGY` 경보 #2와 100% 일치).
  - 복합 장애 시 `crawl_runs.status` 최종 전이 우선순위: **`FAILED` > `ABORTED_COMPLIANCE` > `DEGRADED_DRIFT` > `COMPLETED`**.

### 5.4 허용 헤더·전처리 PII 정제 실패 재현 번들 (`ReproBundle`) 및 파서 복구 하네스
- **컴플라이언스 차단 응답 번들 금지**: `DISALLOWED_*`, `BLOCKED_*`, `REJECTED_*`로 차단된 응답에서는 `ReproBundle`을 생성하지 않는다.
- **공용 URL 전수 정제 (사용자 정보 · 프래그먼트 · 민감 쿼리)**: 모든 저장·직렬화 URL에 대해 ① **사용자 정보(`username[:password]@`)를 `[REDACTED_USERINFO]@`로 치환**, ② **프래그먼트(`#...`, 예: `#access_token=...`)를 전면 제거**, ③ 민감 쿼리 키는 `keyword` 같은 정상 커머스 파라미터를 오손하지 않도록 **정확·구분자 경계 토큰 일치**(`token`, `api_key`, `access_key`, `auth_key`, `key`, `secret`, `auth`, `session`, `sig`, `signature`, `email`, `phone`, `user`, `pass`, `password`)로 값을 `[REDACTED]` 치환한다. 이 정제는 `ReproBundle` 본문·보존된 `Link`/`TDM-Policy` 헤더 값뿐만 아니라 **`compliance_audit_logs.target_url`, `compliance_audit_logs.detail`에 기록되는 모든 URL(`tdm-policy` 포함), `quarantined_records.target_url`, `golden_fixtures.target_url`, `canonical_url`, 그리고 `DeadLetterJobDto.normalizedUrl` API 직렬화 시에도 빠짐없이 공통 적용**한다(내부 `dead_letter_jobs.normalized_url`은 재생 실행을 위해 원문 보존).
- **저장 및 `bundle_sha256` 봉인 전 정제 파이프라인 (반드시 `512 KiB` 절단 이전에 전처리 완료)**:
  1. **엄격한 허용 헤더 목록(Allowlist)**: 부정확한 차단 목록 대신 오직 11개 안전 진단 헤더(`Content-Type`, `Content-Language`, `Cache-Control`, `ETag`, `Last-Modified`, `Vary`, `X-Robots-Tag`, `Link`, `TDM-Reservation`, `TDM-Policy`, `Retry-After`)만 보존하고 그 외 모든 헤더(`Cookie`, `Set-Cookie2`, `X-Session-Id`, `X-User-Email`, `X-Amz-Security-Token`, `X-Real-IP` 등)는 **모두 폐기(Drop)한다**(TEST_STRATEGY `S-13` `0`건 단언과 100% 일치).
  2. **HTML · `JSON-LD` 선택자 비의존 전처리 후 절단**: 전체 원시 HTML에서 `application/ld+json` 외 `<script>`, `<style>`, `<svg>`, HTML 주석, `data:` URI, `mailto:`/`tel:` `href`, CSRF·작성자 `<meta>` 태그를 제거한다. `application/ld+json`은 **`@type`에 `Person`이 포함된 모든 객체(단독 `@graph` 노드 포함)를 재귀 삭제**해 `Product`/`Offer`/`AggregateOffer`/`AggregateRating` 스키마만 남기고 `review`, `reviewBody`, `author`, `creator`, `reviewer`, `contributor`, `givenName`, `familyName`, `alternateName`, `contactPoint`, `email`, `telephone`, `address` 키를 전면 제거한다. 모든 `<input value>`·`<textarea>` 내용과 전화·이메일·주민번호·계좌 패턴을 `[REDACTED_PII]`로 치환한다. DOM 리뷰 PII 마스킹은 드리프트(`v1 -> v2`)로 활성 선택자가 깨져도 누출이 없도록 **`page_type == "review"`에서는 선택자에 의존하지 않고 `<body>` 전체의 비숫자·비날짜 리프 텍스트 노드를 `[TEXT_REDACTED]`로 치환**(DOM 태그·클래스·속성·평점·날짜 구조 보존)하고, **`page_type == "product"`에서는 `SelectorProfile.review` 선택자 + 리뷰/댓글/문의 컨테이너(`review`, `comment`, `qna`, `inquiry`, `author`, `writer`, `nickname` 클래스/ID/시맨틱 블록) 비의존 폴백 마스킹**을 병행한다. 정제 완료 후 최대 `512 KiB`로 절단하고 `bundle_sha256`을 봉인한다.
  3. 정제 번들은 `quarantined_records (bundle_id UUIDv7, platform_code, target_url, repro_bundle_uri, bundle_sha256)`와 Cloud Storage `repro-bundles/<platform>/<yyyy-mm-dd>/<bundle_id>.json` (`30`일 만료, `soft_delete_policy=0`)에 기록한다.
- **복구 패치 승격 게이트 (`verify-repair`) 및 즉시 롤백 (`rollback`)**:
  - 골든 픽스처는 `golden_fixtures` 테이블 + 영속 버킷(`CRAWL_FORGE_GOLDEN_BUCKET_URI`)에서 로드한다.
  - `POST /v1/profiles/{platformCode}/verify-repair`는 소속 검증과 `bundle_sha256` 검증을 통과한 실패 번들과 `golden_fixtures` 전체(최소 5종)에 대해 **실패 복구 100% + 기존 회귀 0건 + 불변식 위반 0건**일 때만 `SELECT 1 FROM crawl_targets WHERE platform_code = $1 FOR UPDATE` 잠금 하에 신규 버전을 원자적 승격한다.
  - 배포·승격 후 긴급 프로필 이상 시에는 `POST /v1/profiles/{platformCode}/rollback`으로 기존 검증 이력 버전을 동일 잠금 하에 즉시 재활성화하고 `PROFILE_ROLLBACK`을 감사 원장에 기록한다.

---

## 6. 물리 데이터베이스 설계 (`PostgreSQL 18`, `C.UTF-8` 내장 로케일 정본)

데이터베이스 생성 시 `LOCALE_PROVIDER = builtin, BUILTIN_LOCALE = 'C.UTF-8'`을 강제해 Python 코드포인트 정렬 순서와 PostgreSQL B-tree 정렬 순서를 100% 일치시킨다.

### 6.1 개체-관계 다이어그램 (`ERD` — 아스키아트)

```text
+--------------------+   1:N   +------------------------+   1:N   +------------------------+
|   crawl_targets    +-------->+   selector_profiles    |         |    golden_fixtures     |
| PK: platform_code  |         | PK: (platform_code,    |         | PK: (platform_code,    |
| UQ: target_lock_id |         |      profile_version)  |         |      fixture_id)       |
| (INT4 IDENTITY)    |         | is_active (부분유니크1) |         | target_url · html_uri  |
| is_mock · tos_rev  |         | rules_jsonb            |         | expected · job_meta    |
+---------+----------+         +-----------+------------+         +------------------------+
          | 1:N                            | FK (platform_code, profile_version)
          |                                v
          |                    +------------------------+         +------------------------+
          | (독립 캐시 N:0..1) |       crawl_runs       |         |    origin_policies     |
          + - - - - - - - - - >| PK: run_id (UUID)      |         | PK: origin_url         |
          |                    | FK: resolve_q_run_id   |         | robots_fetch_outcome   |
          |                    | run_type · bypass_cache|         | robots_fetched_at_utc  |
          |                    | snapshot_bucket (UTC)  |         | robots_unreachable_s.. |
          |                    | status (QUEUED/RUNNING |         | robots_raw_text(<=500K)|
          |                    |  /DONE/DRIFT/ABORT/FAIL)|         | robots/tdm/llms TTL    |
          |                    +----+-------+-------+---+         | compliance_blocked_til |
          |                         |       |       |             +------------------------+
          |        +----------------+       |       +-----------+
          |        | 1:N                    | 1:N               | 1:N
          |        v                        v                   v
+-----------------------------+  +----------------------------+ +----------------------------+
|         crawl_jobs          |  |    quarantined_records     | |  compliance_audit_logs     |
| PK: job_id (BIGSERIAL)      |  | PK: id (BIGSERIAL)         | | (월별 RANGE created_at_utc)|
| FK: run_id                  |  | UQ: bundle_id (UUIDv7)     | | PK: (created_at_utc, id)   |
| UQ: (run_id, url_sha256)    |  | FK: run_id · platform_code | | FK: run_id · platform_code |
| priority · job_meta_jsonb   |  | FK: resolved_by_run_id     | | target_url (정제 완료)      |
| status · attempt/max_att    |  | target_url (정제 완료)      | | decision_code (21종 enum)  |
| lease_token · per-job cnts  |  | violation_codes_jsonb      | | 부모 ROW + 자식별 STATEMENT|
+--------------+--------------+  +----------------------------+ | UPDATE/DELETE/TRUNCATE 차단|
               | UQ (job_id)                                    +----------------------------+
               v
+-----------------------------+  +----------------------------+ +----------------------------+
|      dead_letter_jobs       |  |     http_cache_entries     | |    api_idempotency_keys    |
| PK: dlq_id (BIGSERIAL)      |  | PK: normalized_url_sha256  | | PK: idempotency_key        |
| FK: run_id · job_id · plat  |  | normalized_url (<=2048B)   | | endpoint_key (구체 경로)   |
| FK: replayed_run_id/job_id  |  | etag · last_modified       | | payload_sha256 (경로 포함) |
| replay_reason · replayed_at |  | content_sha256 · updated   | | status · lock_token UUID   |
+-----------------------------+  +----------------------------+ +----------------------------+

[시계열 정본 · 프로젝션 · 운영 · UNLOGGED 조율 테이블]
+---------------------------------------+   +------------------------------------+
| product_snapshots (월별 RANGE bucket)  |   | ranking_snapshots (월별 RANGE bkt) |
| PK: (snapshot_bucket, id)             |   | PK: (snapshot_bucket, id)          |
| UQ: (platform_code, external_id, bkt) |   | UQ: (platform_code, keyword,       |
| FK: platform_code · last_run_id       |   |      rank_position, snapshot_bkt)  |
| currency_code · list/sale_price_minor |   | FK: platform_code · last_run_id    |
| canonical_url · extraction_stage      |   | external_product_id · canonical_url|
+-------------------+-------------------+   +------------------------------------+
                    |
                    v
+---------------------------------------+   +------------------------------------+
| product_latest_prices (단조 급변 조회) |   | price_swing_overrides (SKU 단위)   |
| PK: (platform_code, external_id)      |   | PK: (platform_code, external_id)   |
| last_currency · last_sale_price_minor |   | expires_at_utc · reason · approver |
+---------------------------------------+   +------------------------------------+
+---------------------------------------+   +------------------------------------+
| product_reviews (익명 리뷰, PII 0건)   |   | backup_runs (백업 관측 원장)        |
| PK: id (BIGSERIAL)                    |   | PK: backup_id (BIGSERIAL)          |
| UQ: (platform_code, external_id, fp)  |   | status · dump/manifest_sha256      |
| body_excerpt (<=300자, nullable)      +---+------------------------------------+
| simhash_64 BIGINT + band0..band3 LSH  |   | UNLOGGED 조율 2종 (Redis 대체)      |
+---------------------------------------+   | - host_runtime_states              |
                                            |   (active_leases_jsonb 자기치유,   |
                                            |    429/차단/lease_expired 윈도)    |
                                            | - api_rate_limit_windows (계층키)  |
                                            +------------------------------------+
```

### 6.2 19개 물리 테이블 및 34개 보조 인덱스 정본 표

| 번호 | 테이블명 | 기본 키 / 핵심 유니크 제약 | 핵심 외래 키 · `CHECK` · 파티셔닝 · 보존 규약 |
|---:|---|---|---|
| 1 | `crawl_targets` | `PK (platform_code)` · `UQ (target_lock_id)` (`INTEGER GENERATED ALWAYS AS IDENTITY`) | `politeness_delay_ms BETWEEN 100 AND 60000`, `max_concurrency BETWEEN 1 AND 8`, `max_urls_per_run BETWEEN 1 AND 100000`, `max_path_depth BETWEEN 1 AND 32`, `max_query_params BETWEEN 0 AND 32`, `origin_url`, `allowed_redirect_hosts TEXT[]`, `strip_query_params TEXT[]`, `is_mock_target BOOLEAN DEFAULT FALSE`, `enabled`, `auto_paused_reason`, `tos_reviewed_at_utc`, `updated_at_utc TIMESTAMPTZ NOT NULL DEFAULT now()`, **`CHECK (NOT enabled OR is_mock_target OR tos_reviewed_at_utc IS NOT NULL)`** |
| 2 | `selector_profiles` | `PK (platform_code, profile_version)` · 부분 유니크 `WHERE is_active = TRUE` | `FK (platform_code) -> crawl_targets`, `profile_version INTEGER CHECK (profile_version > 0)`, `rules_jsonb JSONB NOT NULL`, `verified_golden_count >= 0` |
| 3 | `golden_fixtures` | `PK (platform_code, fixture_id)` | `FK (platform_code) -> crawl_targets`, `page_type IN ('product','ranking','review')`, **`target_url TEXT NOT NULL CHECK (octet_length(target_url) <= 4096)`** (정제 완료 URL — `[REDACTED]` 치환 팽창 흡수, `externalIdFromUrl`·상대 정본 URL 회귀 검증용), `headers_jsonb JSONB NULL` (11종 허용 헤더, `Link: canonical` 등), `html_uri`, `html_sha256 CHAR(64)`, `job_meta_jsonb JSONB NULL` (순위 `keyword` 등 비-PII 문맥), `expected_jsonb JSONB NOT NULL`, `enabled` |
| 4 | `origin_policies` | `PK (origin_url)` (독립 캐시, `crawl_targets` FK 미결합) | `robots_fetch_outcome IN ('OK_2XX','UNAVAILABLE_4XX','UNREACHABLE_429','UNREACHABLE_5XX','UNREACHABLE_REDIRECT_LIMIT','UNREACHABLE_INVALID_CONTENT','UNREACHABLE_NETWORK','BLOCKED_FORBIDDEN')` (3.6절 모든 하드 차단 `401/403/407/451`/로그인/WAF는 `BLOCKED_FORBIDDEN`으로 기록하고 세부 코드는 `compliance_audit_logs`에 보존), `robots_http_status SMALLINT NULL CHECK (IS NULL OR BETWEEN 100 AND 599)`, `robots_fetched_at_utc TIMESTAMPTZ NOT NULL`, `robots_last_success_at_utc`, `robots_unreachable_since_utc`, `robots_etag`, `robots_last_modified`, `octet_length(robots_raw_text) <= 512000`, `robots_rules_jsonb`, **`CHECK (robots_expires_at_utc >= robots_fetched_at_utc AND robots_expires_at_utc <= robots_fetched_at_utc + INTERVAL '24 hours')`**, `tdm_fetch_outcome`, `tdm_rules_jsonb`, `tdm_expires_at_utc`, `llms_metadata_jsonb` (`<= 64 KiB`), `llms_expires_at_utc`, `compliance_blocked_until_utc` |
| 5 | `crawl_runs` | `PK (run_id UUID)` | `FK (platform_code, profile_version) -> selector_profiles`, `FK (resolve_quarantined_run_id) -> crawl_runs`, `run_type IN ('SCHEDULED','BACKFILL','DLQ_REPLAY')`, `bypass_http_cache BOOLEAN`, `snapshot_bucket TIMESTAMPTZ NOT NULL`, `status IN ('QUEUED','RUNNING','COMPLETED','DEGRADED_DRIFT','ABORTED_COMPLIANCE','FAILED')`, `resume_count SMALLINT NOT NULL DEFAULT 0 CHECK (resume_count BETWEEN 0 AND 2)`, `attempted_extract_pages`·`quarantined_pages`·`not_modified_count`·테이블별 `products/rankings/reviews` `*_inserted_count`/`*_updated_count >= 0` |
| 6 | `crawl_jobs` | `PK (job_id BIGSERIAL)` · `UQ (run_id, normalized_url_sha256)` | `FK (run_id) -> crawl_runs`, `octet_length(normalized_url) <= 2048`, `page_type IN ('product','ranking','review','discovery')`, `priority SMALLINT DEFAULT 0`, `job_meta_jsonb JSONB` (순위 `keyword` 등), `status IN ('PENDING','CLAIMED','DONE','BLOCKED','QUARANTINED','DEAD')`, `attempt_count >= 0`, `max_attempts BETWEEN 1 AND 10`, `lease_token UUID`, `claimed_by`, `lease_expires_at_utc`, `next_attempt_at_utc TIMESTAMPTZ NOT NULL DEFAULT now()`, 잡별 집계 열(`extracted_count`, `products_inserted`, `products_updated`, `rankings_inserted`, `rankings_updated`, `reviews_inserted`, `reviews_updated`, `was_not_modified`) |
| 7 | `dead_letter_jobs` | `PK (dlq_id BIGSERIAL)` · `UQ (job_id)` | `FK (run_id) -> crawl_runs`, `FK (job_id) -> crawl_jobs`, `FK (platform_code) -> crawl_targets`, `FK (replayed_run_id) -> crawl_runs`, `FK (replayed_job_id) -> crawl_jobs`, `normalized_url`, `replay_reason` (`1..200자`), `replayed_at_utc`, `created_at_utc` |
| 8 | `product_snapshots` | `PK (snapshot_bucket, id)` · `UQ (platform_code, external_product_id, snapshot_bucket)` | **`PARTITION BY RANGE (snapshot_bucket)`** (`[현재-1, 현재+6]`), `FK (platform_code) -> crawl_targets`, `FK (last_run_id) -> crawl_runs`, `canonical_url` (`<=4096B`, `[REDACTED]` 치환 팽창 흡수), `currency_code IN ('KRW','JPY','USD')`, `list_price_minor > 0`, `sale_price_minor > 0 AND sale_price_minor <= list_price_minor`, `list_price_inferred`, `rating_score BETWEEN 0.00 AND 5.00`, `created_at_utc`, `updated_at_utc` |
| 9 | `product_latest_prices` | `PK (platform_code, external_product_id)` | `FK (platform_code) -> crawl_targets`, `last_currency_code IN ('KRW','JPY','USD')`, `last_sale_price_minor > 0`, `last_snapshot_bucket TIMESTAMPTZ NOT NULL` |
| 10 | `price_swing_overrides` | `PK (platform_code, external_product_id)` | `FK (platform_code) -> crawl_targets`, `expires_at_utc TIMESTAMPTZ NOT NULL`, `reason` (`1..200자`), `approved_by` (프로모션 예외 등록은 CLI `crawl-forge migrate --upsert-swing-override`로 관리, 만료 행은 일간 `housekeeper` 정리) |
| 11 | `ranking_snapshots` | `PK (snapshot_bucket, id)` · `UQ (platform_code, keyword, rank_position, snapshot_bucket)` | **`PARTITION BY RANGE (snapshot_bucket)`** (`[현재-1, 현재+6]`), `FK (platform_code) -> crawl_targets`, `FK (last_run_id) -> crawl_runs`, `rank_position BETWEEN 1 AND 10000`, `canonical_url` (`<=4096B`, `[REDACTED]` 치환 팽창 흡수), `created_at_utc`, `updated_at_utc` |
| 12 | `product_reviews` | `PK (id BIGSERIAL)` · `UQ (platform_code, external_product_id, review_fingerprint)` | `FK (platform_code) -> crawl_targets`, `FK (last_run_id) -> crawl_runs`, `rating_score BETWEEN 0.00 AND 5.00`, `body_excerpt TEXT NULL CHECK (IS NULL OR char_length(body_excerpt) <= 300)` (PII 정제 완료), `simhash_64 BIGINT NOT NULL` + 부호 오프셋 16비트 생성 LSH 밴드 `simhash_band0..band3 SMALLINT GENERATED ALWAYS AS ((((simhash_64 >> (16*k)) & 65535) - 32768)::SMALLINT) STORED`, 작성자 PII 컬럼 원천 미존재 |
| 13 | `quarantined_records` | `PK (id BIGSERIAL)` · `UQ (bundle_id)` | `bundle_id UUID NOT NULL` (UUIDv7), `FK (run_id) -> crawl_runs`, **`FK (source_job_id) -> crawl_jobs` (`BIGINT NOT NULL`, 원본 `normalized_url`·`job_meta_jsonb` 백필·복구 검증 조인용)**, `FK (platform_code) -> crawl_targets`, `FK (resolved_by_run_id) -> crawl_runs`, `target_url TEXT NOT NULL` (민감 쿼리 정제 완료), `page_type`, `violation_codes_jsonb`, `repro_bundle_uri`, `bundle_sha256 CHAR(64)`, `resolved_at_utc`, `created_at_utc` |
| 14 | `compliance_audit_logs` | `PK (created_at_utc, id)` | **`PARTITION BY RANGE (created_at_utc)`** (`DETACH PARTITION` 콜드 아카이브), `FK (run_id) -> crawl_runs ON DELETE RESTRICT` (API/사전 거부 `NULL` 허용), `FK (platform_code) -> crawl_targets ON DELETE RESTRICT`, `target_url TEXT NOT NULL` (민감 쿼리 정제 완료), `detail TEXT NULL` (기록 전 모든 포함 URL 민감 쿼리 정제 완료), `decision_code` **21종** 체크, 부모 `BEFORE UPDATE OR DELETE FOR EACH ROW` (자식 자동 상속) + 부모 및 **모든 자식 파티션 `compliance_audit_logs_YYYY_MM` 개별 부착** `BEFORE UPDATE OR DELETE OR TRUNCATE FOR EACH STATEMENT` (`SQLSTATE 42501`) |
| 15 | `http_cache_entries` | `PK (normalized_url_sha256 CHAR(64))` | `octet_length(normalized_url) <= 2048`, `etag`, `last_modified`, `content_sha256 CHAR(64)`, `updated_at_utc` (4단계 통과 후 기록, 30일 미사용 `housekeeper` 정리) |
| 16 | `api_idempotency_keys` | **`PK (idempotency_key)`** | `endpoint_key TEXT NOT NULL` (`"{METHOD} {concrete_path}"`), `payload_sha256 CHAR(64)` (`endpointKey`+`pathParams`+`body` 포함), `status IN ('IN_PROGRESS','COMPLETED')`, **`lock_token UUID NULL`** (`status='IN_PROGRESS'` 시 `NOT NULL` 필수), `locked_until_utc`, `response_status`, `response_body_jsonb`, `expires_at_utc TIMESTAMPTZ NOT NULL`, 7일 TTL `housekeeper` 정리 |
| 17 | `backup_runs` | `PK (backup_id BIGSERIAL)` | `started_at_utc`, `finished_at_utc`, `status IN ('RUNNING','SUCCESS','FAILED')`, `artifact_uri`, `dump_sha256 CHAR(64)`, `manifest_sha256 CHAR(64)`, `size_bytes >= 0` |
| 18 | `host_runtime_states` (`UNLOGGED`) | `PK (origin_url)` | **`active_leases_jsonb JSONB DEFAULT '{}'::jsonb`** (45초 자기 치유 리스 맵), `next_allowed_at_utc`, `rate_429_window_jsonb`, `rate_429_cooldown_until_utc`, `compliance_block_window_jsonb`, `consecutive_compliance_blocks >= 0`, **`lease_expired_window_jsonb JSONB DEFAULT '[]'::jsonb`** (좀비 리퍼 15분 이벤트 윈도) |
| 19 | `api_rate_limit_windows` (`UNLOGGED`) | `PK (bucket_key, window_start_utc)` | 계층 분리 `bucket_key` (`read:`/`bundle:`/`control:` + `<sha256(slot)>:<sha256(ip)>`), `request_count >= 0`, `expires_at_utc` (`housekeeper` 일일 정리) |

**보조 인덱스 34종 (미인덱싱 외래 키 `0`건 · 중복 인덱스 `0`건 보장)**:
1. `ix_selector_profiles_active` (`UNIQUE` on `selector_profiles (platform_code) WHERE is_active = TRUE`)
2. `ix_crawl_runs_profile` (`crawl_runs (platform_code, profile_version)`)
3. `ix_crawl_runs_resolve_quarantined` (`crawl_runs (resolve_quarantined_run_id)`) — 비부분 FK 인덱스
4. `ix_crawl_runs_platform_started` (`crawl_runs (platform_code, started_at_utc DESC, run_id DESC)`)
5. `ix_crawl_runs_started_global` (`crawl_runs (started_at_utc DESC, run_id DESC)`)
6. `ix_crawl_jobs_claimable` (`crawl_jobs (run_id, priority DESC, job_id ASC, next_attempt_at_utc) WHERE status = 'PENDING'`)
7. `ix_crawl_jobs_lease_recovery` (`crawl_jobs (lease_expires_at_utc) WHERE status = 'CLAIMED'`)
8. `ix_dlq_run_id` (`dead_letter_jobs (run_id)`) — 비부분 FK 인덱스
9. `ix_dlq_platform_created` (`dead_letter_jobs (platform_code, created_at_utc DESC, dlq_id DESC)`)
10. `ix_dlq_replayed_run_id` (`dead_letter_jobs (replayed_run_id)`)
11. `ix_dlq_replayed_job_id` (`dead_letter_jobs (replayed_job_id)`)
12. `ix_dlq_unreplayed_created` (`dead_letter_jobs (created_at_utc DESC, dlq_id DESC) WHERE replayed_at_utc IS NULL`)
13. `ix_product_snapshots_last_run` (`product_snapshots (last_run_id)`)
14. `ix_product_snapshots_platform_keyset` (`product_snapshots (platform_code, snapshot_bucket DESC, id DESC)`)
15. `ix_product_snapshots_sku_keyset` (`product_snapshots (platform_code, external_product_id, snapshot_bucket DESC, id DESC)`)
16. `ix_ranking_snapshots_last_run` (`ranking_snapshots (last_run_id)`)
17. `ix_ranking_snapshots_keyword_bucket` (`ranking_snapshots (platform_code, keyword, snapshot_bucket DESC, rank_position ASC)`)
18. `ix_product_reviews_last_run` (`product_reviews (last_run_id)`)
19. `ix_product_reviews_product_id` (`product_reviews (platform_code, external_product_id, id DESC)`)
20. `ix_product_reviews_simhash_band0` (`product_reviews (platform_code, external_product_id, simhash_band0)`)
21. `ix_product_reviews_simhash_band1` (`product_reviews (platform_code, external_product_id, simhash_band1)`)
22. `ix_product_reviews_simhash_band2` (`product_reviews (platform_code, external_product_id, simhash_band2)`)
23. `ix_product_reviews_simhash_band3` (`product_reviews (platform_code, external_product_id, simhash_band3)`)
24. `ix_quarantined_run_id` (`quarantined_records (run_id, id DESC)`)
25. `ix_quarantined_platform_id` (`quarantined_records (platform_code, id DESC)`)
26. `ix_quarantined_resolved_run` (`quarantined_records (resolved_by_run_id)`)
27. `ix_quarantined_source_job` (`quarantined_records (source_job_id)`) — 비부분 FK 인덱스
28. `ix_compliance_audit_run_decision` (`compliance_audit_logs (run_id, decision_code, created_at_utc DESC, id DESC)`)
29. `ix_compliance_audit_platform_created` (`compliance_audit_logs (platform_code, created_at_utc DESC, id DESC)`)
30. `ix_compliance_audit_decision_created` (`compliance_audit_logs (decision_code, created_at_utc DESC, id DESC)`)
31. `ix_http_cache_updated` (`http_cache_entries (updated_at_utc)`)
32. `ix_api_idempotency_expires` (`api_idempotency_keys (expires_at_utc)`)
33. `ix_api_rate_limit_expires` (`api_rate_limit_windows (expires_at_utc)`)
34. `ix_backup_runs_status_finished` (`backup_runs (status, finished_at_utc DESC)`)

### 6.3 역할별 테이블 최소 권한 (`GRANT`/`REVOKE`) 및 파티션 권한 격리 매트릭스

- **비슈퍼유저 생성 규약**: Terraform `google_sql_user`로는 오직 `crawlforge_migrator` 1개만 생성한다. 10개 런타임 `_a`/`_b` 계정은 `crawl-forge-migrator` SQL로 생성하며, 부트스트랩 시 **활성 `_a` 5개는 `LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT IN ROLE <group>`**, **대기 `_b` 5개는 `NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT IN ROLE <group>`**으로 생성하고 모든 환경에서 `rolsuper = FALSE`를, 그리고 `EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cloudsqlsuperuser')`인 환경(Cloud SQL)에서는 `pg_has_role(rolname, 'cloudsqlsuperuser', 'MEMBER') = FALSE`까지 함께 단언한다.
- **파티션 권한 누수 방지**: 스키마 전역 `ALTER DEFAULT PRIVILEGES FOR ROLE crawlforge_migrator`는 오직 `crawlforge_backup_role` (`SELECT` on tables, `USAGE, SELECT` on sequences)에만 한정한다. 신규 월별 파티션 생성 시 `crawl-forge-migrator`가 테이블 계열별 명시 `GRANT`/`REVOKE`(특히 `compliance_audit_logs_YYYY_MM`에 대한 `REVOKE UPDATE, DELETE, TRUNCATE` 및 문장 트리거 개별 부착)를 동일 트랜잭션으로 적용한다.

| 테이블 군 | `migrator` | `worker_role` (`_a`/`_b`) | `api_ro_role` (`_a`/`_b`) | `api_control_role` (`_a`/`_b`) | `housekeeper_role` | `backup_role` |
|---|---|---|---|---|---|---|
| `crawl_targets` | ALL (DDL) | `SELECT`, `UPDATE` (`enabled`, `auto_paused_reason`, `updated_at_utc` 열 한정) | `SELECT` | `SELECT`, `UPDATE` | — | `SELECT` (+ 시퀀스 `USAGE, SELECT`) |
| `selector_profiles`, `golden_fixtures` | ALL (DDL) | `SELECT` | `SELECT` | `SELECT`, `INSERT`, `UPDATE` (+ 시퀀스) | — | `SELECT` (+ 시퀀스 `USAGE, SELECT`) |
| `price_swing_overrides` | ALL (DDL) | `SELECT` | `SELECT` | `SELECT` | `SELECT`, `DELETE` (만료 정리) | `SELECT` |
| `origin_policies`, `host_runtime_states` | ALL (DDL) | `SELECT`, `INSERT`, `UPDATE` (`host_runtime_states` `DELETE` 포함) | `SELECT` | `SELECT`, 열 한정 `UPDATE` (`origin_policies.compliance_blocked_until_utc`, `host_runtime_states.compliance_block_window_jsonb`, `consecutive_compliance_blocks`) | — | `SELECT` |
| `crawl_runs`, `crawl_jobs`, `dead_letter_jobs`, `quarantined_records` | ALL (DDL) | `SELECT`, `INSERT`, `UPDATE` (+ 시퀀스) | `SELECT` | `SELECT`, `INSERT`, `UPDATE` (+ 시퀀스) | — | `SELECT` (+ 시퀀스 `USAGE, SELECT`) |
| `product_snapshots`, `product_latest_prices`, `ranking_snapshots`, `product_reviews` | ALL (DDL) | `SELECT`, `INSERT`, `UPDATE` (+ 시퀀스) | `SELECT` | `SELECT` | — | `SELECT` (+ 시퀀스 `USAGE, SELECT`) |
| `compliance_audit_logs` (부모 + 모든 자식 파티션) | ALL (DDL · `DETACH PARTITION`) | `SELECT`, `INSERT` (+ 시퀀스, `UPDATE/DELETE/TRUNCATE` 금지) | `SELECT` | `SELECT`, `INSERT` (+ 시퀀스, `UPDATE/DELETE/TRUNCATE` 금지) | — | `SELECT` (+ 시퀀스 `USAGE, SELECT`) |
| `http_cache_entries` | ALL (DDL) | `SELECT`, `INSERT`, `UPDATE` | `SELECT` | `SELECT` | `SELECT`, `DELETE` | `SELECT` |
| `api_idempotency_keys` | ALL (DDL) | — | `SELECT` | `SELECT`, `INSERT`, `UPDATE`, `DELETE` (사전 거절·만료·`410`·`5xx` 정리) | `SELECT`, `DELETE` | `SELECT` |
| `api_rate_limit_windows` | ALL (DDL) | — | — | `SELECT`, `INSERT`, `UPDATE` (인증 후 `PerKeyRateLimitMiddleware` 전용) | `SELECT`, `DELETE` | `SELECT` |
| `backup_runs` | ALL (DDL) | — | `SELECT` | — | — | `SELECT`, `INSERT`, `UPDATE` (+ 시퀀스) |

### 6.4 잠금 · 동시성 · 교착 방지 · 고아 실행 회수 · 파티션 수명 주기 매트릭스

모든 권고 잠금은 **2인자 `(namespace_int4, key_int4)`**로 통일하며 버전 불안정한 `hashtext()`는 사용하지 않는다.

| 작업 | 잠금 대상 · 기법 | 교착 · 경합 · 장애 방지 규약 |
|---|---|---|
| 스키마 마이그레이션 / 월별 파티션 생성 | `pg_advisory_xact_lock(40000001, 0)` | 단일 마이그레이터 직렬화(`max_retries=0`); 월간 `Cloud Scheduler -> crawl-forge-migrator`가 `[현재월-1, 현재월+6]` 파티션 생성 + 자식별 권한·`compliance_audit_logs_YYYY_MM` `UPDATE/DELETE/TRUNCATE` 문장 트리거 개별 부착 |
| `selector_profiles` 승격 및 롤백 | `SELECT 1 FROM crawl_targets WHERE platform_code = $1 FOR UPDATE` | `verify-repair`, `rollback`, 마이그레이터 시드 모두 동일 행 잠금 사용; 구 버전 `is_active=FALSE` -> 신/복구 버전 `is_active=TRUE` 원자 교체; 중복 버전은 `409 PROFILE_VERSION_CONFLICT` |
| 일간 정기 수집 워커 (`crawl-forge-worker --mode=scheduled`) | 대상별 전용 잠금 보유 연결 1개에서 `pg_try_advisory_lock(40000003, crawl_targets.target_lock_id)` 유지 + 작업 풀 `<= 3` (`<= 4` 총 연결) | 대상 플랫폼 순회 시 전용 세션 연결 1개로 `(40000003, target_lock_id)`를 획득·유지해 `drainer`와의 상호 배제를 보장한다(풀 반납 금지). 이미 다른 워커나 `drainer`가 잠금을 점유 중이면 당일 정기 수집을 누락하지 않도록 대상 컴플라이언스 게이트 통과 시 `crawl_runs (run_type='SCHEDULED', status='QUEUED')` + 초기 탐색 `crawl_jobs`를 큐에 적재하고 종료한다(`drainer` ③단계가 `SCHEDULED`/`BACKFILL`/`DLQ_REPLAY` 전 유형을 FIFO 실행). |
| 5분 주기 리퍼 · 고아 실행 회수 · `QUEUED` FIFO 드레인 (`crawl-forge-drainer`) | 전용 잠금 보유 연결 1개에서 `pg_try_advisory_lock(40000002, 0)` (전역 단일 비행) 및 대상별 `pg_try_advisory_lock(40000003, crawl_targets.target_lock_id)` 유지 | **단일 비행 가드 및 연결 상한**: `crawl-forge-drainer`는 기동 시 단일 연결 1개로 `pg_try_advisory_lock(40000002, 0)`을 시도해 `false`이면 즉시 연결을 닫고 종료하고, **`true`이면 해당 전용 연결 1개를 드레이너 수명 동안 유지한 채 이후 여는 작업 풀을 `<= 3`으로 제한**해 총 활성 연결을 `<= 4` (`1 + 3`)로 엄격 통제한다(API 30초 디바운스와 결합). 대상별 루프: ① **활성 실행(대상 잠금 `(40000003, target_lock_id)` 점유 중)**: **`JOIN crawl_runs r ON r.run_id = j.run_id WHERE r.status = 'RUNNING' AND r.platform_code = $platform_code`** 조건으로 해당 플랫폼의 만료 `CLAIMED` 잡(`lease_expires_at_utc < now()`, `LIMIT 100`)만 회수해 `host_runtime_states.lease_expired_window_jsonb` (15분 윈도)를 갱신하고 `attempt_count >= max_attempts`이면 `DEAD`+DLQ (`ON CONFLICT (job_id) DO NOTHING`), 미만이면 `PENDING` 복귀(워커가 `ABORTED_COMPLIANCE`로 조기 중단할 때는 잔여 `CLAIMED` 잡을 먼저 `BLOCKED`로 정리해 Alert #6 오탐 방지). ② **대상 잠금 획득 성공(살아 있는 워커 `0`개 확정)**: 고아 `crawl_runs (status='RUNNING')` 감지 시 **먼저 대상 컴플라이언스 게이트(`enabled = TRUE`, `is_mock_target OR tos_reviewed_at_utc IS NOT NULL`, `CRAWL_FORGE_ENV != 'production' OR NOT is_mock_target`, `target_origins` 전체 차단 만료)를 최우선 평가**한다. 게이트 실패 시 DLQ 적재나 OOM 윈도 기록 없이 모든 `PENDING`/`CLAIMED` 잡을 즉시 `BLOCKED`로 전환하고 `crawl_runs`를 `ABORTED_COMPLIANCE`, `finished_at_utc = now()`로 확정 종료한다. 게이트 통과 시에만 회수 대상 고아 `CLAIMED` 잡 건수를 **`host_runtime_states.lease_expired_window_jsonb` (15분 윈도)에 기록**(실제 컨테이너 `OOMKilled` 시 Alert #6 정상 발동 보장)한 뒤, `resume_count < 2`이면 각 고아 `CLAIMED` 잡을 `attempt_count >= max_attempts -> DEAD + DLQ (ON CONFLICT (job_id) DO NOTHING)` 또는 `PENDING`으로 전환하고 `resume_count += 1`로 재개하며, `resume_count >= 2`이면 해당 `run_id`의 모든 `PENDING`/`CLAIMED` 잡을 `DEAD`+DLQ로 정리하고 `FAILED`, `finished_at_utc = now()`로 확정 종료한다(모든 정상 종료는 잔여 `PENDING`/`CLAIMED` `0`건 단언). ③ 이어서 해당 대상의 **모든 유형(`SCHEDULED`, `BACKFILL`, `DLQ_REPLAY`) `status='QUEUED'` 실행**을 `ORDER BY started_at_utc ASC, run_id ASC` FIFO로 순회하며 **동일한 대상 컴플라이언스 게이트를 재검증**한다(게이트 실패 시 `QUEUED -> ABORTED_COMPLIANCE`, 잔여 `PENDING -> BLOCKED` 원자 전환; 통과 시 `UPDATE crawl_runs SET status='RUNNING', started_at_utc=now() WHERE run_id=$1 AND status='QUEUED' RETURNING run_id`로 실행). |
| `crawl_jobs` 실행 한정 선점 · 펜싱 토큰 · 리스 하트비트 | `SELECT ... FROM crawl_jobs WHERE run_id = $run_id AND status='PENDING' AND next_attempt_at_utc <= now() ORDER BY priority DESC, job_id ASC FOR UPDATE SKIP LOCKED LIMIT $effective_max_concurrency` | `run_id` 필터로 플랫폼 간 작업 탈취 차단(인덱스 #6); 선점 배치를 **`effective_max_concurrency` (`1..8`)로 제한**해 `Crawl-Delay`·`Playwright` 실행 전 대기 잡 리스 만료를 원천 차단하고, 초기 리스 `lease_sec = max(120, ceil(effective_politeness_delay_ms/1000) + ceil(PLAYWRIGHT_TIMEOUT_MS/1000) + 60)` 및 `lease_sec / 3` 주기 백그라운드 하트비트 갱신(`UPDATE crawl_jobs SET lease_expires_at_utc = now() + $lease WHERE job_id=$1 AND status='CLAIMED' AND lease_token=$token`)을 적용한다. 선점 시 `lease_token = gen_random_uuid()`, `claimed_by`, **`attempt_count = attempt_count + 1`** 원자 증가; 모든 갱신에 `AND status='CLAIMED' AND lease_token=$token` 펜싱 필수 |
| 다건 배치 `UPSERT` (`product_snapshots`, `ranking_snapshots`, `product_reviews`, `product_latest_prices`) | `INSERT ... ON CONFLICT DO UPDATE` | `C.UTF-8` 로케일 하에 ① 배치 내 중복 키 사전 제거(`21000` 차단) 후 ② 정규 정렬 키(`product_snapshots`: `(snapshot_bucket, platform_code, external_product_id)`, `ranking_snapshots`: `(snapshot_bucket, platform_code, keyword, rank_position)`, `product_reviews`: `(platform_code, external_product_id, review_fingerprint)`, `product_latest_prices`: `(platform_code, external_product_id)` 최대 `snapshot_bucket` 보존) 오름차순 정렬 + `IS DISTINCT FROM` (`product_latest_prices`는 단조 조건 **`EXCLUDED.last_snapshot_bucket >= target.last_snapshot_bucket`** 필수 결합) + `40P01` 시 1회 지터 재시도; `RETURNING (xmax = 0)`을 잡 행에 누적 후 `crawl_runs` 종료 시 1회 반영 |
| 제어 API 2단계 멱등 키 선점 (`lock_token` 펜싱) | `api_idempotency_keys` (`PK idempotency_key`) 2단계 프로토콜 | 1단계 짧은 트랜잭션: 만료·리스 초과 행 삭제 후 `status='IN_PROGRESS'`, `lock_token = gen_random_uuid()`, `locked_until_utc = now() + 60s`, `expires_at_utc = now() + 7d` 삽입(`ON CONFLICT DO NOTHING`); 충돌 시 해시(`endpointKey`+`pathParams`+`body`) 불일치면 `409 IDEMPOTENCY_CONFLICT`, `IN_PROGRESS`면 `409 IDEMPOTENCY_IN_PROGRESS` (`Retry-After: 2`), `COMPLETED`면 저장 응답 재생; 2단계: `AND status='IN_PROGRESS' AND lock_token=$token` 조건으로 도메인 변경과 동일 트랜잭션 `COMPLETED` 확정(`0`행 시 롤백; 사전 거절 `400/401/404/410/422` 및 일시 `5xx`는 동일 펜싱 조건으로 `IN_PROGRESS` 삭제) |

### 6.5 역할별 3분할 정규 오류 · 판정 코드 정본

감사 원장, 추출 불변식 격리, HTTP API 오류 코드를 역할별 3개 열거형으로 분리한다.

1. **`ComplianceDecisionCode` (`21`종 — `compliance_audit_logs.decision_code` `CHECK` 제약)**:
   `ALLOWED`, `DISALLOWED_ROBOTS_TXT`, `DISALLOWED_ROBOTS_429`, `DISALLOWED_ROBOTS_5XX`, `DISALLOWED_ROBOTS_REDIRECT_LIMIT`, `DISALLOWED_ROBOTS_INVALID_CONTENT`, `DEFERRED_CRAWL_DELAY_EXCEEDED`, `DISALLOWED_SITEMAP_SCOPE`, `DISALLOWED_X_ROBOTS_TAG`, `DISALLOWED_META_ROBOTS`, `DISALLOWED_TDM_RESERVATION`, `DISALLOWED_TDM_UNREACHABLE`, `BLOCKED_HTTP_FORBIDDEN`, `BLOCKED_HTTP_451`, `BLOCKED_LOGIN_WALL`, `BLOCKED_ANTI_BOT_CHALLENGE`, `REJECTED_SSRF_POLICY`, `REJECTED_HTTPS_DOWNGRADE`, `INVALID_SITEMAP_XML`, `TARGET_CONFIG_UPDATED`, `PROFILE_ROLLBACK`.
2. **`ExtractionViolationCode` (`10`종 — `quarantined_records.violation_codes_jsonb`)**:
   `EXTRACTION_MISSING_REQUIRED`, `EMPTY_EXTERNAL_PRODUCT_ID`, `EMPTY_PRODUCT_NAME`, `NON_POSITIVE_LIST_PRICE`, `NON_POSITIVE_SALE_PRICE`, `SALE_EXCEEDS_LIST_PRICE`, `RATING_OUT_OF_RANGE`, `RANK_OUT_OF_RANGE`, `ABNORMAL_PRICE_SWING`, `INVARIANT_CURRENCY_CHANGE`.
3. **`ApiProblemCode` (`15`종 — `API_CONTRACT.md` 4절 `RFC 9457` `errorCode`)**:
   `VALIDATION_ERROR` (`400`), `REJECTED_SSRF_POLICY` (`400`), `UNAUTHORIZED` (`401`), `RESOURCE_NOT_FOUND` (`404`), `IDEMPOTENCY_CONFLICT` (`409`), `IDEMPOTENCY_IN_PROGRESS` (`409`), `DLQ_ALREADY_REPLAYED` (`409`), `PROFILE_VERSION_CONFLICT` (`409`), `BUNDLE_EXPIRED` (`410`), `PAYLOAD_TOO_LARGE` (`413`), `REPAIR_REGRESSION_FAILED` (`422`), `RATE_LIMIT_EXCEEDED` (`429`), `INTERNAL_SERVER_ERROR` (`500`), `BUNDLE_INTEGRITY_MISMATCH` (`500`), `STORAGE_UNAVAILABLE` (`503`).

---

## 7. 환경 변수 · 11종 비밀 정본, 연결 예산, 항목별 월 비용 가드레일 및 `RPO`/`RTO`

### 7.1 비밀 11종 및 비비밀 환경 변수 단일 정본 표

모든 런타임 마운트 비밀은 `Secret Manager`의 **고정 숫자 버전**(예: `:3`, `:latest` 금지로 카나리 격리 보장)으로 배포 시 바인딩한다. 단 `crawl-forge-migrator`는 컨테이너 환경에 `CRAWL_FORGE_DB_MIGRATOR_DSN`과 `CRAWL_FORGE_CLOUDSQL_SERVER_CA` 볼륨만 마운트하고, 5개 런타임 DSN 비밀은 `--sync-role-passwords`·`--rotate-role --secret-version=<N>` 실행 시에만 **`sa-migrator`의 scoped `secretAccessor`로 Secret Manager API (`AccessSecretVersion`)를 온디맨드 조회**한다(정기 DDL 실행 시 런타임 비밀번호 미노출 및 구 버전 비활성화 시 기동 장애 원천 차단).

| 이름 | 구분 | 저장·주입 경로 | 사용 컴포넌트 | 비고 |
|---|---|---|---|---|
| `CRAWL_FORGE_CLOUDSQL_SERVER_CA` | 비밀 | Secret Manager (고정 버전 · 읽기 전용 파일 볼륨 `/secrets/cloudsql/server-ca.pem`) | `api`, 6종 `Jobs` 전체 (6개 실행 SA `secretAccessor`) | Cloud SQL 인스턴스 자체 서명 Server CA PEM (`sslmode=verify-ca&sslrootcert=/secrets/cloudsql/server-ca.pem`) |
| `CRAWL_FORGE_DB_MIGRATOR_DSN` | 비밀 | Secret Manager (고정 버전 env 마운트) | `migrator` | `crawlforge_migrator` 전용(DDL·파티션·역할 동기화, `sslmode=verify-ca&sslrootcert=/secrets/cloudsql/server-ca.pem`) |
| `CRAWL_FORGE_DB_WORKER_DSN` | 비밀 | Secret Manager (고정 버전 env 마운트; `migrator`는 API 온디맨드 조회) | `worker`, `drainer`, `migrator` (API 온디맨드 전용) | `crawlforge_worker_a`/`_b` 비슈퍼유저 이중 로그인 (`sslmode=verify-ca&sslrootcert=...`) |
| `CRAWL_FORGE_DB_API_RO_DSN` | 비밀 | Secret Manager (고정 버전 env 마운트; `migrator`는 API 온디맨드 조회) | `api`, `metrics-pusher`, `migrator` (API 온디맨드 전용) | `crawlforge_api_ro_a`/`_b` (`SELECT` 전용, `sslmode=verify-ca&sslrootcert=...`) |
| `CRAWL_FORGE_DB_API_CONTROL_DSN` | 비밀 | Secret Manager (고정 버전 env 마운트; `migrator`는 API 온디맨드 조회) | `api`, `migrator` (API 온디맨드 전용) | `crawlforge_api_control_a`/`_b` (제어·인증 후 속도 제한, `sslmode=verify-ca&sslrootcert=...`) |
| `CRAWL_FORGE_DB_HOUSEKEEPER_DSN` | 비밀 | Secret Manager (고정 버전 env 마운트; `migrator`는 API 온디맨드 조회) | `housekeeper`, `migrator` (API 온디맨드 전용) | `crawlforge_housekeeper_a`/`_b` (TTL 정리, `sslmode=verify-ca&sslrootcert=...`) |
| `CRAWL_FORGE_DB_BACKUP_DSN` | 비밀 | Secret Manager (고정 버전 env 마운트; `migrator`는 API 온디맨드 조회) | `backup`, `migrator` (API 온디맨드 전용) | `crawlforge_backup_a`/`_b` (일일 `pg_dump`, `sslmode=verify-ca&sslrootcert=...`) |
| `CRAWL_FORGE_API_KEY` | 비밀 | Secret Manager (고정 버전 env 마운트) | `api` | `UTF-8 >= 32B`, `/v1/*` 주 API 키 |
| `CRAWL_FORGE_API_KEY_PREV` | 비밀 | Secret Manager (고정 버전 env 마운트) | `api` | 무중단 회전 보조 키(초기 `"__DISABLED__"`) |
| `CRAWL_FORGE_PROBE_KEY` | 비밀 | Secret Manager (고정 버전 env 마운트) | `api`, `ci-deployer` | `/health/ready` 전용 `X-Health-Probe-Key` |
| `CRAWL_FORGE_METRICS_TOKEN` | 비밀 | Secret Manager (고정 버전 env 마운트) | `api`, 외부/자가 호스팅 스크래퍼 | `/metrics` 전용 `X-Metrics-Token` 읽기 토큰 (`metrics-pusher`는 `api_ro`로 DB 직접 조회) |
| `CRAWL_FORGE_ENV` | 비비밀 | env | 전체 | `development` \| `testing` \| `production` (미설정 시 기동 실패) |
| `CRAWL_FORGE_GCP_PROJECT_ID` | 비비밀 | env | `api`, `migrator`, `metrics-pusher` | `crawl-forge-drainer` 실행 URI, Secret Manager API (`AccessSecretVersion`), Cloud Monitoring `projects/<id>` 경로 식별자 |
| `CRAWL_FORGE_GCP_REGION` | 비비밀 | env | `api`, `metrics-pusher` | 기본 `asia-northeast3` (`crawl-forge-drainer` 실행 리전 경로 및 `prometheus_target.location`) |
| `CRAWL_FORGE_ALLOWED_TEST_HOSTS` | 비비밀 | env | `worker`, `drainer` | `testing` 한정 루프백 `(ip:port)` 허용 목록(그 외 환경 비공백 시 기동 실패) |
| `CRAWL_FORGE_REPRO_BUCKET_URI` | 비비밀 | env | `worker`, `drainer`, `api` | 실패 번들 버킷(30일 만료, `soft_delete=0`) |
| `CRAWL_FORGE_GOLDEN_BUCKET_URI` | 비비밀 | env | `api`, `migrator` | 골든 픽스처 영속 버킷(만료 미적용) |
| `CRAWL_FORGE_BACKUP_BUCKET_URI` | 비비밀 | env | `backup` | 암호화·버전관리·보존잠금 일일 백업 버킷 |
| `CRAWL_FORGE_DEFAULT_POLITENESS_MS` | 비비밀 | env | `worker`, `drainer` | 기본 `1000` ms |
| `CRAWL_FORGE_BROWSER_RECYCLE_PAGES` | 비비밀 | env | `worker`, `drainer` | Chromium 프로세스 재시작 주기(기본 `200`, 장애 시 `50` 조정) |
| `CRAWL_FORGE_PLAYWRIGHT_TIMEOUT_MS` | 비비밀 | env | `worker`, `drainer` | 3단계 페이지 전체 하드 타임아웃(기본 `20000` ms) |

### 7.2 `Cloud SQL` TLS·인그레스·연결 예산, 항목별 월 추정 비용 (`asia-northeast3`, 상한 `$35/월`) 및 `RPO`/`RTO`

- **네트워크 · TLS · 인그레스 경계 (`Checkov CKV_GCP_60` 준수 · `CKV_GCP_6`/인그레스 정당화 명시)**:
  - `Cloud SQL PostgreSQL 18` (`db-f1-micro`)은 **Private IP 전용 (`ipv4_enabled = false`, `ssl_mode = "ENCRYPTED_ONLY"`)**으로 프로비저닝하고, 모든 Cloud Run Service/Jobs는 **Direct VPC Egress (`egress = "PRIVATE_RANGES_ONLY"`)**로 Private IP에 직접 TCP 접속한다(Cloud SQL Auth Proxy 미사용 -> 6개 런타임 SA에 불필요한 `roles/cloudsql.client` 미부여; VPC 커넥터·Cloud NAT 정액 과금 `$0`). 모든 6종 DSN과 `pg_dump`/`pg_restore`는 `CRAWL_FORGE_CLOUDSQL_SERVER_CA` 고정 버전 비밀 볼륨(`/secrets/cloudsql/server-ca.pem`)을 마운트해 **`sslmode=verify-ca&sslrootcert=/secrets/cloudsql/server-ca.pem`**을 강제한다(구식 `require_ssl = true`는 mTLS `TRUSTED_CLIENT_CERTIFICATE_REQUIRED`를 요구해 클라이언트 인증서 없는 직접 TCP 접속을 거부하므로 `ssl_mode = "ENCRYPTED_ONLY"`를 채택하고 `Checkov` `CKV_GCP_6`에 사유·근거 주석 억제 `checkov:skip=CKV_GCP_6`를 명시한다).
  - `crawl-forge-api` 인그레스는 사내 클라이언트·프로브·외부 스크래퍼 접근을 위해 앱 계층 인증(`X-Api-Key`, `X-Health-Probe-Key`, `X-Metrics-Token`)과 인메모리 `EdgeIpRateLimitMiddleware`를 전제로 `allUsers` invoker(문서화된 Checkov 억제 적용)를 사용한다. 향후 Cloud Run IAM 인증(`--no-allow-unauthenticated`)으로 전환하더라도 `GET /metrics`가 `X-Metrics-Token`을 사용하므로 `Authorization: Bearer`와 충돌하지 않는다.
- **연결 예산 (`max_connections = 40`, `superuser_reserved_connections = 3` -> 비슈퍼유저 37슬롯)**:
  - Cloud SQL 플래그 `max_connections = "40"`, `work_mem = "2048"` (KB, 2 MiB) 고정. `crawl-forge-api`는 서비스 전체 상한 `scaling.max_instance_count = 3` (카나리 중첩 하드 캡) 및 리비전 상한 `template.scaling.max_instance_count = 2`를 설정하고 인스턴스당 `api_ro <= 3` + `api_control <= 2` (`5`/인스턴스 -> 평시 `10`, 카나리 피크 `15`)로 제한한다. `crawl-forge-drainer`는 API 30초 트리거 디바운스 + 전역 잠금 보유 연결 `1`개(`pg_try_advisory_lock(40000002, 0)`) + 작업 풀 `<= 3`으로 총 활성 연결을 `<= 4`로 엄격 제한한다.
  - 컴포넌트 피크 합계: `api` (평시 `10` / 카나리 `15`) + `worker` (`<= 4`) + `drainer` (`<= 4`) + `backup` (`2` 동기화 세션) + `housekeeper` (`1`) + `migrator` (`2`) + `metrics-pusher` (`1`) = **평시 최대 `24` / 카나리 피크 최대 `29` 연결** (`37` 비슈퍼유저 슬롯 대비 `8+` 여유 확보).

| 구성 요소 | 사양 및 비용 억제 가드레일 | 월 추정 비용 (USD) |
|---|---|---:|
| `Cloud SQL PostgreSQL 18` | `db-f1-micro` (Private IP, `ssl_mode="ENCRYPTED_ONLY"`, `max_connections=40`), `10 GB` SSD, Direct VPC Egress (`$0` 정액) | `$11.00 ~ $15.00` |
| `Cloud Run Service` (`crawl-forge-api`) | `1 vCPU / 512 MiB`, `min=0`, `svc_max=3`, `rev_max=2`, `cpu_idle=true` | `$0.00 ~ $3.00` |
| `Cloud Run Jobs` 6종 (`worker`, `drainer`, `migrator`, `housekeeper`, `backup`, `metrics-pusher`) | 일간 `worker` + 5분 경량 `drainer`/`metrics-pusher` (유휴 0.5초 종료, 무료 할당량 `240,000 vCPU-s` 내 흡수) | `$2.50 ~ $6.50` |
| `Cloud Storage` (런타임 3종 + 기반 2종) | `repro-bundles` (30일, `soft_delete=0`) + `golden-fixtures` + 보존잠금 `backups` + `tfstate` · `release-metadata` (`< 5 GB`) | `$0.25 ~ $1.00` |
| `Artifact Registry` | 이미지 2종(`api`, `worker`), 14일/최근 10개 정리 정책 (`< 2 GB`) | `$0.20 ~ $0.50` |
| `Cloud Monitoring` (GMP PromQL 경보) + `Cloud Scheduler` 6종 + `Secret Manager` 11종 | 9종 저카디널리티 `prometheus.googleapis.com` 지표 5분 수집 + 스케줄러 6종 + 비밀 11종 | `$1.55 ~ $3.50` |
| **합계 (정본 서버리스 구성)** | **관리형 `Redis`·`GKE` 미사용 (`Infracost` PR 상한 `$35.00/월` 대비 `$5.50+` 여유)** | **`$15.50 ~ $29.50`** |

- **로컬 개발·검증 비용**: `$0/월` (`Podman`/`Docker` + 로컬 모의 커머스 서버 + `PostgreSQL 18`).
- **복구 목표**: `RPO <= 24시간` (일간 `pg_export_snapshot()` 동기화 `pg_dump --snapshot=<id> --no-unlogged-table-data --no-comments --format=custom --compress=zstd --lock-wait-timeout=60000` + 테이블·파티션 매니페스트), `RTO <= 60분` (컨테이너 이미지 재배포 + `OWNER crawlforge_migrator` DB 생성 후 `pg_restore -U crawlforge_migrator --exit-on-error --no-owner --no-privileges` + 매니페스트·불변식 4대 대사 검증).

---

## 8. 0~5단계 구현 로드맵 및 단계별 종료 조건 (`Exit Criteria`)

| 단계 | 범위 | 종료 조건 (`Exit Criteria`) |
|---|---|---|
| **0단계** | 저장소 스캐폴딩, `pyproject.toml`, `uv.lock`, `ruff`/`source-header`/`gitleaks`, 로컬 `docker-compose.yml` (`PostgreSQL 18` `C.UTF-8`) | `make lint`, `source-header lint --strict` (추적 디렉터리), 빈 볼륨 `PostgreSQL 18` 헬스체크 통과 |
| **1단계** | `crawl_forge.core` 순수 도메인 전체 (`RFC 9309` `O(N+M)`, `Sitemap` Expat/50 MiB, `X-Robots-Tag`, `llms.txt`, `TDMRep §6.1/§6.7`, `RFC 3986` `§6.2.2.2->§6.2.2.3`+IDNA, `pii_redactor`, `SimHash`, 3단계 추출, 8종 불변식, 복구 하네스) | `L1` 단위 + `Hypothesis` 속성 테스트 100% 통과, `core/` 줄 `>= 90%`·분기 `>= 85%`, AST 피트니스 위반 `0`건 |
| **2단계** | `PostgreSQL 18` 마이그레이션(`V001`~`V004`), 19개 테이블·34개 인덱스·6종 역할 권한 매트릭스·비슈퍼유저 `_a`(LOGIN)/`_b`(NOLOGIN) 계정·월별 파티션 생성기(`[현재-1, 현재+6]` + 자식별 트리거), `psycopg 3`·`SQLite` 어댑터 | 실물 `PostgreSQL 18`에서 8워커 병렬 배치 `UPSERT` 교착/중복 `0`건, `SKIP LOCKED`+`lease_token` 좀비 덮어쓰기 `0`건, 부모+자식 파티션 `UPDATE/DELETE/TRUNCATE` 차단 확인, 미인덱싱 FK `0`건 |
| **3단계** | `crawl_forge.runtime` (`SSRF` 3중 방어 + `Playwright` 컨텍스트 인증 프록시·WebSocket/WebRTC/QUIC 차단·CDP `3xx`·서브요청 게이트, 공용 `aiter_raw`, 자기 치유 `UNLOGGED` 프런티어, `ETag/304`, 리스 반납 `429` 서킷, `drainer` 고아 회수, `tini` 워커) + `mock_commerce` **16대 시나리오** | 16대 시나리오 종단 간 테스트 통과, `Playwright` SSRF·WebSocket·WebRTC·CDP `3xx`·서브요청 차단 및 `v1 -> v2` 드리프트 격리·패치 승격·`bypass_http_cache` 백필 자동 검증 완료 |
| **4단계** | `crawl_forge.api` (`FastAPI`, `OpenAPI 3.1`, `RFC 9457`, 미들웨어 순서, 청크 `413`, 인메모리 엣지+계층 분리 DB 속도 제한, 키셋 페이징, `lock_token` 2단계 멱등 키, `/metrics`), CLI(`crawl-forge`), AST 변이 감사기 | 커밋된 `OpenAPI 3.1` 드리프트 `0`건, 핵심 게이트 변이 사멸률 `>= 80%`, `10만 행` 키셋 조회 실행 계획 파티션 프루닝+인덱스 스캔 확인 |
| **5단계** | 비루트 `Dockerfile` (`tini`), GCP `Terraform` (4단계 부트스트랩 + Private IP `ENCRYPTED_ONLY` + Direct VPC Egress + 리소스별 `ignore_changes`), 선택 자가 호스팅 `deploy/k8s-reference/` + `deploy/schemas/`, `GitHub Actions` 6종 `PR` 게이트, `RUNBOOK` 백업·복구 대사 훈련 | `Trivy` `CRITICAL/HIGH 0`건, `Checkov` (`CKV_GCP_60` 통과 + `CKV_GCP_6`·인그레스 문서화 억제) `0`건, `kubeconform -strict` 통과, `Infracost <= $35/월`, `RUNBOOK` 동기화 스냅샷 복구 대사 불일치 `0`건, `IMPLEMENTATION_RISK_REGISTER.md` `R-01`~`R-12` 실측 판정 완료 |
