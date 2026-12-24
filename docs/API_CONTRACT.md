---
title: crawl-forge 사내 조회 및 운영 제어 API 계약 정본
description: 'crawl-forge-api의 OpenAPI 3.1 엔드포인트, camelCase DTO 스키마, 파티션 프루닝 키셋 페이지네이션, lock_token 2단계 Idempotency-Key, RFC 9457 오류 15종, 계층별 속도 제한 및 보안 헤더 정본'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 사내 조회 및 운영 제어 `API` 계약 정본

- 상위 설계 정본: [DESIGN_SPEC.md](DESIGN_SPEC.md)
- 연계 테스트·운영 정본: [TEST_STRATEGY.md](TEST_STRATEGY.md), [RUNBOOK.md](RUNBOOK.md), [CICD_STRATEGY.md](CICD_STRATEGY.md)
- 표준 근거: `RFC 9110` (`HTTP`), `RFC 9457` (`Problem Details`), `RFC 8259` (`JSON`), `IETF Idempotency-Key`, `OpenAPI 3.1` ([official-docs.md](../references/official-docs.md))

---

## 1. 왜 명시적 API 계약 정본이 필요한가 (Why)

- 사업·마케팅 팀은 수집된 상품·순위·가격·리뷰 시계열을 안정적인 `camelCase` JSON 계약으로 조회해야 하며, 운영 팀은 격리된 실패 번들·컴플라이언스 감사 로그·DLQ 목록·대상 설정·프로필 이력을 조회하고 복구 패치 승격·프로필 롤백·DLQ 재처리·백필 실행·대상 설정 변경을 운영 DB 직접 SQL 없이 멱등하게 제어해야 한다.
- 제어 엔드포인트(`POST`/`PATCH`)에 `PK (idempotency_key)`와 `lock_token` 펜싱 2단계 멱등 키 및 구체 경로 포함 정규화 페이로드 해시(`SHA-256`)가 없으면 네트워크 타임아웃 재전송이나 교차 경로 키 재사용 시 중복 백필·중복 프로필 승격·경로 교차 오응답이 발생한다.
- 조회 엔드포인트에 파티션 키를 포함한 키셋 페이지네이션과 기본 30일 기간 경계가 없으면 대량 시계열 조회 시 전체 월별 파티션 스캔과 메모리 고갈이 발생한다.

---

## 2. 공통 헤더, 자격 분리, 미들웨어 순서, 본문 상한 및 계층별 속도 제한 (How)

### 2.1 엔드포인트별 자격 분리 · DB 역할 풀 · 본문 상한 · 계층별 속도 제한 매트릭스

마스터 `CRAWL_FORGE_API_KEY`가 헬스 프로브나 지표 스크래퍼에 노출되지 않도록 자격을 3종으로 분리한다. 인증 전 엣지 IP 보호(`EdgeIpRateLimitMiddleware`), `/health/ready`, `/metrics` 속도 제한은 **인스턴스 인메모리 고정 윈도(DB 쓰기 `0`건)**로 처리해 비인가 요청의 `Cloud SQL` 연결 고갈을 차단하고, 인증 통과한 `/v1/*` 요청의 `PerKeyRateLimitMiddleware`만 `api_control` 풀을 통해 `api_rate_limit_windows`에 **계층 접두사가 분리된 키**로 기록한다(`GET` 라우터 핸들러 본체는 순수 `SELECT` 전용 `api_ro` 풀만 사용).

| 경로 패턴 | 필수 인증 헤더 (상수 시간 비교) | 핸들러 DB 풀 | 속도 제한 저장 · 계층 `bucket_key` · 한도 | 추가 필수/선택 헤더 | 본문 · 페이지 상한 |
|---|---|---|---|---|---|
| `GET /health/live` | 없음 (Cloud Run 프로브) | 없음 | 제한 없음 | — | 본문 `0`B |
| `GET /health/ready` | `X-Health-Probe-Key` (`CRAWL_FORGE_PROBE_KEY`) | `api_ro` (5초 단일 비행 캐시) | 인메모리 `ready:<sha256(ip)>` 분당 `30`회 (DB 쓰기 `0`) | — | 본문 `0`B |
| `GET /metrics` | `X-Metrics-Token` (`CRAWL_FORGE_METRICS_TOKEN`, Cloud Run IAM `Authorization` 미충돌) | `api_ro` (30초 캐시) | 인메모리 `metrics:<sha256(token_slot)>` 분당 `60`회 (DB 쓰기 `0`) | — | 본문 `0`B |
| `GET /v1/products`, `/v1/rankings`, `/v1/reviews`, `/v1/runs`, `/v1/compliance/audits`, `/v1/failures/quarantined`, `/v1/dlq`, `/v1/targets`, `/v1/profiles/{platformCode}` | `X-Api-Key` (`API_KEY` / `API_KEY_PREV`) | `api_ro` (`SELECT` 전용) | PG `api_control` -> `read:<sha256(slot)>:<sha256(ip)>` 분당 `120`회 | `X-Correlation-Id` (선택, `^[A-Za-z0-9._:-]{1,64}$`) | 본문 `0`B, 경로별 `limit` 상한은 3.1절 기준 (`1..200`/`1..100`/`1..50`) |
| `GET /v1/failures/repro-bundles/{bundleId}` | `X-Api-Key` | `api_ro` | PG `api_control` -> `bundle:<sha256(slot)>:<sha256(ip)>` 분당 `30`회 | `X-Correlation-Id` (선택) | 본문 `0`B, 응답 최대 `512 KiB` 정제 JSON |
| `POST /v1/profiles/{platformCode}/verify-repair` | `X-Api-Key` | `api_control` | PG `api_control` -> `control:<sha256(slot)>:<sha256(ip)>` 분당 `20`회 | `Idempotency-Key` (`1..128자`), `X-Correlation-Id` | 요청 본문 최대 `256 KiB` |
| `POST /v1/profiles/{platformCode}/rollback`, `POST /v1/dlq/{dlqId}/replay`, `POST /v1/runs/backfill`, `PATCH /v1/targets/{platformCode}` | `X-Api-Key` | `api_control` | PG `api_control` -> `control:<sha256(slot)>:<sha256(ip)>` 분당 `20`회 | `Idempotency-Key` (`1..128자`), `X-Correlation-Id` | 요청 본문 최대 `64 KiB` |

### 2.2 미들웨어 실행 순서, 청크 본문 상한, 보안 헤더 및 비밀·개인정보 마스킹
1. **정본 미들웨어 실행 순서 (바깥쪽 -> 안쪽)**:
   `SecurityHeadersMiddleware` -> `CorrelationIdMiddleware` -> `ProblemDetailsExceptionMiddleware` -> `RequestSizeLimitMiddleware` -> `EdgeIpRateLimitMiddleware` -> `ApiKeyAuthMiddleware` -> `PerKeyRateLimitMiddleware` -> 라우터 핸들러.
   - `SecurityHeadersMiddleware`가 최외곽에서 예외 응답 포함 전 응답에 보안 헤더를 보장한다.
   - `CorrelationIdMiddleware`는 유효한 `X-Correlation-Id`를 전파하거나 대체 ID를 생성하되, 형식 위반 플래그를 `ProblemDetailsExceptionMiddleware` 내부에서 `400 VALIDATION_ERROR` (`application/problem+json`)로 변환한다.
   - `RequestSizeLimitMiddleware`는 `ProblemDetailsExceptionMiddleware` 안쪽에서 동작해 `413 PAYLOAD_TOO_LARGE`가 반드시 `RFC 9457` 봉투로 반환되게 한다. 정규화 경로(`path.rstrip("/")`)별로 본문 상한(`256 KiB` / `64 KiB` / `GET` `0`B)을 매핑하며, **`Content-Length` 정수 파싱 사전 검사**(비정수·음수는 `400 VALIDATION_ERROR`)와 **`Transfer-Encoding: chunked` 대비 ASGI `receive` 누적 바이트 실시간 카운팅**을 모두 강제한다.
   - `EdgeIpRateLimitMiddleware`는 인증 전 무작위 키 플러딩을 DB 쓰기 `0`건으로 차단하기 위해 **인스턴스 인메모리 `edge:<sha256(client_ip)>` (분당 300회)**만 적용하고, `PerKeyRateLimitMiddleware`는 인증 통과 후 위 2.1절 계층별 접두사(`read:`, `bundle:`, `control:`, 인메모리 `ready:`, `metrics:`)로 할당량을 분리해 조회 트래픽이 제어 API나 헬스 프로브 한도를 잠그지 않게 한다(`/health/live`는 예외).
2. **HTTP 보안 응답 헤더 (예외 응답 포함 전 응답 유지)**:
   - `X-Content-Type-Options: nosniff`
   - `X-Frame-Options: DENY`
   - `Referrer-Policy: no-referrer`
   - `Cache-Control: no-store` (운영·감사·번들 응답)
   - 운영(`CRAWL_FORGE_ENV=production`) 한정 `Strict-Transport-Security: max-age=31536000; includeSubDomains`
3. **키 회전 센티넬**: `CRAWL_FORGE_API_KEY_PREV`가 `"__DISABLED__"`이거나 빈 문자열이면 보조 키 비교를 즉시 비활성화한다.
4. **비밀 마스킹 및 개인정보 배제**:
   - 구조화 JSON 로그와 `SanitizedReproBundleDto`에는 `X-Api-Key`, `X-Health-Probe-Key`, `X-Metrics-Token`, `Authorization`, `Cookie`, `Set-Cookie`, `X-Csrf-Token`, DB DSN 비밀번호가 `0`건 기록된다.
   - `AnonymizedReviewDto`에는 작성자 실명·닉네임·계정 ID·이메일 필드를 정의하지 않으며 `bodyExcerpt`는 PII 정제 완료 텍스트(`nosnippet` 시 `null`)만 반환한다.

---

## 3. 엔드포인트 · 키셋 페이지네이션 · 2단계 멱등 제어 · `DTO` 스키마 정본

### 3.1 조회 엔드포인트 (파티션 프루닝 키셋 커서 기반, `OFFSET` 전면 금지)

모든 불투명 `cursor`는 URL-safe Base64로 인코딩된 JSON 튜플이며, 잘못된 커서 형식은 `400 VALIDATION_ERROR`를 반환한다.

| 메서드 · 경로 | 쿼리 파라미터 및 기본 경계 | 응답 `DTO` 구조 |
|---|---|---|
| `GET /v1/products` | `platformCode` (필수), `externalProductId` (선택), `snapshotBucket` 또는 `fromBucket`/`toBucket` (미지정 시 최근 `30`일 자동 제한 -> 파티션 프루닝 보장), `cursor` (불투명 `(snapshotBucket, id)`), `limit` (`1..200`, 기본 `50`) | `{ items: ProductSnapshotDto[], nextCursor: string \| null }` |
| `GET /v1/rankings` | `platformCode` (필수), `keyword` (필수), `snapshotBucket` (미지정 시 최신 버킷 자동 조회), `afterRank` (`0..9999`, 기본 `0`), `limit` (`1..200`, 기본 `50`) | `{ items: RankingSnapshotDto[], snapshotBucket: string \| null, nextAfterRank: int \| null }` |
| `GET /v1/reviews` | `platformCode` (필수), `externalProductId` (필수), `beforeId` (`> 0`), `limit` (`1..200`, 기본 `50`) | `{ items: AnonymizedReviewDto[], nextBeforeId: int \| null }` |
| `GET /v1/runs` | `platformCode` (선택), `status` (선택), `cursor` (불투명 `(startedAtUtc, runId)`), `limit` (`1..100`, 기본 `50`) | `{ items: CrawlRunDto[], nextCursor: string \| null }` |
| `GET /v1/compliance/audits` | `runId` (선택), `platformCode` (선택), `decisionCode` (선택), `fromUtc`/`toUtc` (미지정 시 최근 `30`일 기본 -> 파티션 프루닝 보장), `cursor` (불투명 `(createdAtUtc, id)`), `limit` (`1..200`, 기본 `50`) | `{ items: ComplianceAuditDto[], nextCursor: string \| null }` |
| `GET /v1/failures/quarantined` | `runId` (선택), `platformCode` (선택), `unresolvedOnly` (기본 `false`), `beforeId` (`> 0`), `limit` (`1..200`, 기본 `50`) | `{ items: QuarantinedRecordDto[], nextBeforeId: int \| null }` |
| `GET /v1/failures/repro-bundles/{bundleId}` | `bundleId` 경로 매개변수 (소문자 UUIDv7 `^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`) | `SanitizedReproBundleDto` (30일 만료 `NoSuchKey` 시 `410 BUNDLE_EXPIRED`, `SHA-256` 불일치 시 `500 BUNDLE_INTEGRITY_MISMATCH`) |
| `GET /v1/dlq` | `platformCode` (선택), `unreplayedOnly` (기본 `true`), `cursor` (불투명 `(createdAtUtc, dlqId)`), `limit` (`1..200`, 기본 `50`) | `{ items: DeadLetterJobDto[], nextCursor: string \| null }` |
| `GET /v1/targets` | `enabled` (선택), `autoPausedOnly` (기본 `false`) | `{ items: CrawlTargetDto[] }` |
| `GET /v1/profiles/{platformCode}` | `activeOnly` (기본 `false`), `limit` (`1..50`, 기본 `20`) | `{ items: SelectorProfileSummaryDto[] }` |
| `GET /metrics` | 없음 | `text/plain; version=0.0.4` (`Prometheus` 노출 지표) |

### 3.2 운영 제어 엔드포인트 5종 (`lock_token` 2단계 `Idempotency-Key` + 구체 경로 포함 해시)

1. **`POST /v1/profiles/{platformCode}/verify-repair`** -> 성공 `200 OK` (`RepairVerificationResultDto`):
   - 요청 본문: `{ bundleId: string (UUIDv7), candidateProfileVersion: int (> 0), candidateRules: SelectorProfileRulesDto, promoteOnPass: bool, addBundleToGoldenFixtures?: bool }`
   - 동작: DB 트랜잭션 바깥에서 ① `quarantined_records.bundle_id == bundleId` 및 `platform_code == platformCode` 소속 확인(불일치 시 `404 RESOURCE_NOT_FOUND`)과 동시에 **`quarantined_records.source_job_id`로 `crawl_jobs.job_meta_jsonb` (순위 `keyword` 등 비-PII 문맥)를 조인 로드**, ② 실패 번들 로드 및 `bundle_sha256` 검증, ③ `golden_fixtures` 전체(최소 5종, 각 `target_url`·`headers_jsonb`·`job_meta_jsonb` 포함)와 실패 번들(`targetUrlRedacted`·`headersRedacted`·`job_meta_jsonb` 주입) 대상 `verify_repair_patch` 순수 실행을 완료한다. 실패 시 `422 REPAIR_REGRESSION_FAILED`를 반환한다. `promoteOnPass=false` 드라이런에서는 `addBundleToGoldenFixtures=true`를 무시(부작용 `0`건, `addedGoldenFixtureId: null`)한다. `promoteOnPass=true`이고 모든 검사가 통과하면 짧은 트랜잭션에서 `SELECT 1 FROM crawl_targets WHERE platform_code = $1 FOR UPDATE` 잠금 후 신규 버전을 원자적 승격(중복 버전은 `409 PROFILE_VERSION_CONFLICT`, `addBundleToGoldenFixtures=true` 시 **`golden_fixtures.target_url = bundle.targetUrlRedacted`, `headers_jsonb = bundle.headersRedacted`, `job_meta_jsonb`를 함께 영속 저장**)하고 `api_idempotency_keys`를 `COMPLETED`로 확정한다.
2. **`POST /v1/profiles/{platformCode}/rollback`** -> 성공 `200 OK` (`ProfileRollbackResultDto`):
   - 요청 본문: `{ targetProfileVersion: int (> 0), reason: string (1..200자) }`
   - 동작: 장애 유발 `SelectorProfile`을 실패 번들 없이 즉시 직전 검증 버전으로 복귀하기 위한 전용 제어 경로다. `SELECT 1 FROM crawl_targets WHERE platform_code = $1 FOR UPDATE` 잠금 하에 대상 `(platformCode, targetProfileVersion)` 존재 여부를 확인(없으면 `404 RESOURCE_NOT_FOUND`)하고, 기존 활성 버전을 `is_active=FALSE`로 내리고 대상 버전을 `is_active=TRUE`로 원자 전환하며 `compliance_audit_logs`에 `PROFILE_ROLLBACK`을 기록한다.
3. **`POST /v1/dlq/{dlqId}/replay`** -> 성공 `202 Accepted` (`DlqReplayResultDto`):
   - 요청 본문: `{ reason: string (1..200자), targetSnapshotBucket?: string (ISO-8601 UTC), bypassHttpCache?: bool (기본 true) }`
   - 동작: 대상 월 파티션(`COALESCE($targetSnapshotBucket, orig.snapshot_bucket)`) 존재(미생성 시 `400 VALIDATION_ERROR`) 및 `target_origins(target)` (`crawl_targets.origin_url` + `allowed_redirect_hosts` 파생 오리진 전체) 기준 `enabled = TRUE`, `(is_mock_target OR tos_reviewed_at_utc IS NOT NULL)`, **`(CRAWL_FORGE_ENV != "production" OR NOT is_mock_target)`**, `NOT EXISTS (origin_policies WHERE origin_url = ANY(target_origins) AND compliance_blocked_until_utc > now())` 조건(위반 시 `400 VALIDATION_ERROR`)을 사전 검증한다. 단일 트랜잭션에서 `dead_letter_jobs` (`WHERE dlq_id = $1 FOR UPDATE`)를 잠그고 이미 `replayed_at_utc IS NOT NULL`이면 `409 DLQ_ALREADY_REPLAYED`를 반환한다. 미재처리 행이면 현재 활성 `selector_profiles` 버전으로 ① 신규 `crawl_runs (run_type='DLQ_REPLAY', status='QUEUED', bypass_http_cache=$bypassHttpCache, snapshot_bucket=...)`를 생성(`bypassHttpCache` 기본 `true`로 `304 Not Modified`에 의한 누락 스냅샷 유실 차단)하고, ② 해당 신규 `run_id`로 `PENDING` `crawl_jobs` 행을 삽입하며, ③ `dead_letter_jobs`에 `replayed_at_utc`, `replayed_run_id`, `replayed_job_id`, `replay_reason`을 기록하고 영속 `QUEUED` 영수증으로 `api_idempotency_keys`를 `COMPLETED` 확정한다. 커밋 직후 `sa-api` (`roles/run.invoker`)가 **30초 디바운스(최근 30초 내 트리거 시 병합 생략)를 적용해** 컨테이너 오버라이드 없이 `Cloud Run Job crawl-forge-drainer`를 최선 노력(best-effort) 비동기 트리거한다(트리거 생략·일시 실패 시에도 실행 중이거나 5분 주기인 `crawl-forge-drainer`가 `QUEUED`를 FIFO 자동 인계하며, 멱등 재생 응답은 커밋된 영수증을 그대로 반환한다).
4. **`POST /v1/runs/backfill`** -> 성공 `202 Accepted` (`BackfillRunResultDto`):
   - 요청 본문: `{ platformCode: string, snapshotBucket: string (ISO-8601 UTC), reason: string (1..200자), bypassHttpCache: bool (기본 true), resolveQuarantinedRunId?: string (UUID) }`
   - 동작: 대상 월 파티션 존재(미생성 시 `400 VALIDATION_ERROR`) 및 `target_origins(target)` 전체 기준 `enabled = TRUE`, `(is_mock_target OR tos_reviewed_at_utc IS NOT NULL)`, **`(CRAWL_FORGE_ENV != "production" OR NOT is_mock_target)`**, `NOT EXISTS (origin_policies WHERE origin_url = ANY(target_origins) AND compliance_blocked_until_utc > now())` 조건(위반 시 `400 VALIDATION_ERROR`)을 사전 검증한다. `resolveQuarantinedRunId`가 지정된 경우 해당 실행 존재 및 `platform_code == platformCode` 소속을 확인(불일치·미존재 시 `404 RESOURCE_NOT_FOUND`)하고, 미해결 `quarantined_records`가 `0`건이면 `400 VALIDATION_ERROR`를 반환한다. 단일 트랜잭션에서 `crawl_runs (run_type='BACKFILL', status='QUEUED', bypass_http_cache=$bypassHttpCache, resolve_quarantined_run_id=...)`를 생성한 뒤, `resolveQuarantinedRunId` 지정 시 **`quarantined_records.source_job_id` (`NOT NULL`)로 원본 `crawl_jobs`를 조인해 비정제 `normalized_url`과 `job_meta_jsonb` (순위 `keyword` 보존)를 복원하며 `ON CONFLICT (run_id, normalized_url_sha256) DO NOTHING`으로 중복 제거 시딩**한다(시딩 결과 `seededJobCount == 0`이면 트랜잭션을 롤백하고 `400 VALIDATION_ERROR` 반환; `resolveQuarantinedRunId` 미지정 시 대상 `crawl_targets`의 시드·사이트맵 탐색 작업 1건 시딩). 커밋 직후 `sa-api`가 30초 디바운스로 컨테이너 오버라이드 없이 `crawl-forge-drainer`를 비동기 트리거하고, 백필 완료 시 **해당 URL·`page_type`의 백필 `crawl_jobs`가 실제로 `status = 'DONE'`에 도달한 격리 레코드에 한해** `quarantined_records.resolved_at_utc`·`resolved_by_run_id`를 갱신한다.
5. **`PATCH /v1/targets/{platformCode}`** -> 성공 `200 OK` (`CrawlTargetDto`):
   - 요청 본문: `{ enabled?: bool, politenessDelayMs?: int (100..60000), maxConcurrency?: int (1..8), clearAutoPause?: bool, reason: string (1..200자) }`
   - 동작: `enabled = true` 요청 시 `(is_mock_target OR tos_reviewed_at_utc IS NOT NULL)`과 `CRAWL_FORGE_ENV != "production" OR NOT is_mock_target` 게이트를 검증하고, **`clearAutoPause`가 `true`가 아니면 `target_origins(target)` 전체 기준 `crawl_targets.auto_paused_reason IS NULL` 및 `NOT EXISTS (origin_policies WHERE origin_url = ANY(target_origins) AND compliance_blocked_until_utc > now())` 조건까지 함께 검증**한다(미충족 시 `400 VALIDATION_ERROR`). `clearAutoPause=true`이면 동일 트랜잭션에서 `crawl_targets.auto_paused_reason = NULL`, 그리고 **`target_origins(target)` 전체에 대해** `origin_policies.compliance_blocked_until_utc = NULL`과 `host_runtime_states.compliance_block_window_jsonb = '[]'::jsonb, consecutive_compliance_blocks = 0`까지 일괄 초기화해 재가동 직후 서킷 재발동을 방지하며, 변경 전후 요약을 `compliance_audit_logs`에 `TARGET_CONFIG_UPDATED`로 불변 기록한다(`GET /v1/targets`의 `complianceBlockedUntilUtc` 역시 `target_origins(target)` 전체의 `MAX(compliance_blocked_until_utc)`를 반환).
6. **`PK (idempotency_key)` + `lock_token` 2단계 멱등 키 및 경로 포함 정규화 해시 규칙**:
   - `Idempotency-Key` 누락 또는 `1..128` ASCII 출력 가능 문자 위반 시 `400 VALIDATION_ERROR`를 반환한다.
   - `api_idempotency_keys`의 기본 키는 **`PK (idempotency_key)`**이며, `endpoint_key` (`"{METHOD} {concrete_path}"`, 예: `POST /v1/dlq/42/replay`)와 `pathParams`, `body`를 모두 결합한 `{ "endpointKey": ..., "pathParams": ..., "body": ... }`의 키 사전순·무공백 직렬화(`json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=False)`) `SHA-256` 64자 소문자 헥스를 `payload_sha256`에 저장한다. 따라서 동일 `Idempotency-Key`를 다른 경로(`/v1/dlq/42/replay` vs `/v1/dlq/99/replay`)에 재사용하면 동일 PK에서 해시 불일치를 즉시 감지해 `409 IDEMPOTENCY_CONFLICT`를 반환한다.
   - 1단계 짧은 트랜잭션에서 만료·리스 초과 행을 삭제하고 `status='IN_PROGRESS'`, `lock_token = gen_random_uuid()`, `locked_until_utc = now() + 60s`, `expires_at_utc = now() + 7d`를 삽입·커밋한다. 동일 키 동시 요청 시 해시 불일치면 `409 IDEMPOTENCY_CONFLICT`, `IN_PROGRESS`면 `409 IDEMPOTENCY_IN_PROGRESS` (`retryable: true`, `Retry-After: 2`), `COMPLETED`면 저장 응답을 재생한다.
   - 2단계: 성공(`200`/`202`) 또는 확정 충돌(`409`) 응답은 `AND status='IN_PROGRESS' AND lock_token=$lock_token` 조건으로 도메인 변경과 동일 트랜잭션에서 `COMPLETED` 확정한다(`0`행 갱신 시 전체 롤백). 사전 검증 거절(`400`, `401`, `404`, `410`, `422`)이나 일시 `5xx`는 동일 `lock_token` 펜싱으로 `IN_PROGRESS` 행을 즉시 삭제해 60초 잠금 잔류를 방지한다.

### 3.3 정본 `camelCase` 응답 `DTO` 필드 스키마

모든 API JSON 응답은 `camelCase`를 단일 와이어 규약으로 사용한다(`RUNBOOK.md` 조회 절차와 100% 일치).

- **`ProductSnapshotDto`**: `{ id: int, platformCode: string, externalProductId: string, snapshotBucket: string, canonicalUrl: string, productName: string, currencyCode: "KRW" | "JPY" | "USD", listPriceMinor: int, salePriceMinor: int, listPriceInferred: bool, ratingScore: float | null, reviewCount: int, extractionStage: "json_ld" | "static_html" | "dynamic_browser", contentSha256: string, lastRunId: string, createdAtUtc: string, updatedAtUtc: string }`
- **`RankingSnapshotDto`**: `{ id: int, platformCode: string, keyword: string, snapshotBucket: string, rankPosition: int, externalProductId: string, canonicalUrl: string, lastRunId: string, createdAtUtc: string }`
- **`AnonymizedReviewDto`**: `{ id: int, platformCode: string, externalProductId: string, reviewFingerprint: string, ratingScore: float, bodyExcerpt: string | null, simhash64: string, publishedDate: string | null, createdAtUtc: string }`
- **`CrawlRunDto`**: `{ runId: string, platformCode: string, profileVersion: int, resolveQuarantinedRunId: string | null, runType: "SCHEDULED" | "BACKFILL" | "DLQ_REPLAY", bypassHttpCache: bool, snapshotBucket: string, status: "QUEUED" | "RUNNING" | "COMPLETED" | "DEGRADED_DRIFT" | "ABORTED_COMPLIANCE" | "FAILED", resumeCount: int, startedAtUtc: string, finishedAtUtc: string | null, attemptedExtractPages: int, quarantinedPages: int, notModifiedCount: int, productsInsertedCount: int, productsUpdatedCount: int, rankingsInsertedCount: int, rankingsUpdatedCount: int, reviewsInsertedCount: int, reviewsUpdatedCount: int }`
- **`ComplianceAuditDto`**: `{ id: int, runId: string | null, platformCode: string | null, targetUrl: string, decisionCode: string, policySource: string, detail: string | null, createdAtUtc: string }`
- **`QuarantinedRecordDto`**: `{ id: int, bundleId: string, runId: string, sourceJobId: int, platformCode: string, targetUrl: string, pageType: "product" | "ranking" | "review", violationCodes: string[], bundleSha256: string, resolvedAtUtc: string | null, resolvedByRunId: string | null, createdAtUtc: string }`
- **`SanitizedReproBundleDto`**: `{ bundleId: string, platformCode: string, targetUrlRedacted: string, httpStatus: int, headersRedacted: Record<string, string>, jobMeta: Record<string, string> | null, sanitizedHtml: string, violationCodes: string[], bundleSha256: string, capturedAtUtc: string }`
- **`DeadLetterJobDto`**: `{ dlqId: int, runId: string, jobId: int, platformCode: string, normalizedUrl: string (응답 직렬화 시 민감 쿼리 정제), lastHttpStatus: int | null, errorCode: string, replayedAtUtc: string | null, replayedRunId: string | null, replayedJobId: int | null, replayReason: string | null, createdAtUtc: string }`
- **`CrawlTargetDto`**: `{ platformCode: string, originUrl: string, enabled: bool, isMockTarget: bool, politenessDelayMs: int, maxConcurrency: int, maxUrlsPerRun: int, autoPausedReason: string | null, tosReviewedAtUtc: string | null, complianceBlockedUntilUtc: string | null, updatedAtUtc: string }`
- **`SelectorProfileSummaryDto`**: `{ platformCode: string, profileVersion: int, isActive: bool, verifiedGoldenCount: int, createdAtUtc: string, activatedAtUtc: string | null }`
- **`RepairVerificationResultDto`**: `{ platformCode: string, candidateProfileVersion: int, bundleRecovered: bool, goldenPassedCount: int, goldenTotalCount: int, promoted: bool, addedGoldenFixtureId: string | null }`
- **`ProfileRollbackResultDto`**: `{ platformCode: string, previousActiveVersion: int, restoredActiveVersion: int, auditId: int, rolledBackAtUtc: string }`
- **`DlqReplayResultDto`**: `{ dlqId: int, replayedRunId: string, replayedJobId: int, snapshotBucket: string, status: "QUEUED" }` (커밋 시점 영속 영수증과 멱등 재생 응답 100% 바이트 일치; 커밋 직후 `crawl-forge-drainer` 최선 노력 비동기 트리거)
- **`BackfillRunResultDto`**: `{ runId: string, platformCode: string, snapshotBucket: string, bypassHttpCache: bool, resolveQuarantinedRunId: string | null, seededJobCount: int, status: "QUEUED" }` (커밋 시점 영속 영수증과 멱등 재생 응답 100% 바이트 일치; 커밋 직후 `crawl-forge-drainer` 최선 노력 비동기 트리거)

---

## 4. `RFC 9457` 오류 봉투 및 HTTP 상태 매핑 (`ApiProblemCode` 15종 정본)

모든 `4xx`/`5xx` 오류는 `Content-Type: application/problem+json`과 8개 필수 필드로 구성된 아래 고정 봉투를 반환한다:

```json
{
  "type": "https://crawl-forge.internal/problems/IDEMPOTENCY_CONFLICT",
  "title": "Idempotency Conflict",
  "status": 409,
  "detail": "Idempotency-Key was already used with a different request payload.",
  "instance": "/v1/dlq/42/replay",
  "errorCode": "IDEMPOTENCY_CONFLICT",
  "retryable": false,
  "correlationId": "req-0194f7b2"
}
```

| HTTP 상태 | `errorCode` (`ApiProblemCode`) | `retryable` | 발생 조건 및 필수 헤더 |
|---:|---|:---:|---|
| `400` | `VALIDATION_ERROR`, `REJECTED_SSRF_POLICY` | `false` | 쿼리/본문/커서/대상 월 파티션 누락/미검토 약관 위반, 잘못된 `X-Correlation-Id`·`Idempotency-Key`·`Content-Length`, 금지 URL |
| `401` | `UNAUTHORIZED` | `false` | `X-Api-Key` / `X-Health-Probe-Key` / `X-Metrics-Token` 누락 또는 불일치 |
| `404` | `RESOURCE_NOT_FOUND` | `false` | 존재하지 않는 `bundleId`(또는 플랫폼 불일치), `dlqId`, `platformCode`, `targetProfileVersion` |
| `409` | `IDEMPOTENCY_CONFLICT`, `DLQ_ALREADY_REPLAYED`, `PROFILE_VERSION_CONFLICT` | `false` | 동일 멱등 키의 상이한 경로·본문, 이미 재처리된 DLQ 항목, 이미 존재하는 `(platformCode, profileVersion)` |
| `409` | `IDEMPOTENCY_IN_PROGRESS` | `true` | 동일 멱등 키가 다른 요청에서 처리 중 (`Retry-After: 2` 포함) |
| `410` | `BUNDLE_EXPIRED` | `false` | 30일 Object Storage 수명 주기로 실패 번들 객체 만료(`NoSuchKey`) |
| `413` | `PAYLOAD_TOO_LARGE` | `false` | 본문 크기 상한(`0`B / `64 KiB` / `256 KiB`) 초과 (`Content-Length` 및 청크 누적 기준) |
| `422` | `REPAIR_REGRESSION_FAILED` | `false` | 후보 `SelectorProfile` 패치가 실패 번들 또는 골든 회귀 검증 실패 |
| `429` | `RATE_LIMIT_EXCEEDED` | `true` | 계층별 속도 제한 초과 (`Retry-After` 헤더 필수 포함) |
| `500` | `INTERNAL_SERVER_ERROR`, `BUNDLE_INTEGRITY_MISMATCH` | `false` | 예기치 않은 서버 오류 또는 실패 번들 `SHA-256` 무결성 불일치 |
| `503` | `STORAGE_UNAVAILABLE` | `true` | `PostgreSQL 18` 또는 Object Storage 일시 불가 (`Retry-After: 30` 포함) |

---

## 5. 계약 드리프트 검증 기준 (Verify)

- 커밋된 `contracts/openapi/crawl-forge-v1.openapi.json`과 실행 중인 `FastAPI` `app.openapi()` 출력이 매 `PR`에서 100% 바이트·스키마 일치해야 한다.
- 모든 `4xx`/`5xx` 오류 응답(외곽 `400` 상관 ID 오류와 청크 스트리밍 `413` 포함)이 보안 헤더와 `application/problem+json` 8개 필수 필드를 포함함을 슬라이스 테스트로 단언한다.
