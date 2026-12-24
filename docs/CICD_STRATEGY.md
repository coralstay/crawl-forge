---
title: crawl-forge 지속적 통합·배포 및 운영 규율 전략 정본
description: 'PR 필수 게이트 6종, 공유 WIF OIDC 복합 CEL attribute.workflow_env + 4종 단일 principalSet 스코핑, 40자 SHA 고정, Cloud Run Service/6종 Jobs 무키 배포·카나리·롤백, GMP last_over_time PromQL 8종 경보, Backlog.md 서명 커밋 규율 정본'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` `Continuous Integration (지속적 통합)` · `Continuous Deployment (지속적 배포)` 및 운영 전략 정본

- 상위 설계 정본: [DESIGN_SPEC.md](DESIGN_SPEC.md)
- 연계 계약·테스트·운영 정본: [API_CONTRACT.md](API_CONTRACT.md), [TEST_STRATEGY.md](TEST_STRATEGY.md), [RUNBOOK.md](RUNBOOK.md)
- 참조 미러: `references/oss/linked/Backlog.md`, `ruff`, `gitleaks`, `trivy`, `kubeconform`, `sqlfluff`, `actionlint`, `checkov`, `terraform`

---

## 1. 왜 이 `CI`/`CD` 전략을 선택했는가 (Why · 문제와 배경)

- 단일 운영 환경(`production` 1개)에서는 `staging` 2차 방어선이 없으므로, **`Pull Request (풀 리퀘스트)` 단계에서 규약 결함·SQL 드리프트·보안 취약점·비용 폭증을 최대로 차단**해야 한다.
- 정본 운영 배포 토폴로지는 **Google Cloud Run Service (`crawl-forge-api`) + Cloud Run Jobs 6종 (`crawl-forge-worker`, `crawl-forge-drainer`, `crawl-forge-migrator`, `crawl-forge-housekeeper`, `crawl-forge-backup`, `crawl-forge-metrics-pusher`) + Cloud Scheduler 6종 (`sa-scheduler`) + Cloud SQL PostgreSQL 18 (Private IP + `ssl_mode="ENCRYPTED_ONLY"` + `sslmode=verify-ca` + Direct VPC Egress) + Cloud Monitoring Managed Prometheus**로 단일화해 토폴로지 불일치와 `$35/월` 예산 초과를 원천 방지한다. `deploy/k8s-reference/`의 Kubernetes/Argo Workflows 매니페스트는 자가 호스팅 참조 프로필로서 PR Gate 4 정적 스키마 검증만 수행하고 GCP `deploy.yml`·`rollback.yml`에서는 호출하지 않는다.
- 컨테이너 이미지는 2종(`crawl-forge-api`, `crawl-forge-worker`)만 불변 `@sha256` 다이제스트로 빌드·서명한다. `crawl-forge-worker` 이미지는 **`ENTRYPOINT ["tini", "--", "crawl-forge"]`**(`PID 1` `tini` 영구 유지)를 고정하고, 6종 `Cloud Run Jobs` 모두 `containers[0].command`를 덮어쓰지 않은 채 `containers[0].args`만 잡별로 바인딩한다(`worker`: `["run", "--mode=scheduled"]`, `drainer`: `["run", "--mode=reap-and-drain"]`, `migrator`: `["migrate"]`, `housekeeper`: `["housekeep"]`, `backup`: `["backup"]`, `metrics-pusher`: `["push-metrics"]`; `sa-api`·`sa-scheduler` 호출 시 컨테이너 오버라이드 `0`건). `crawl-forge-api` 이미지는 `ENTRYPOINT ["tini", "--"]`, `CMD ["uvicorn", "crawl_forge.api.app:app", ...]`를 사용한다.

---

## 2. 끝단 간 파이프라인, `WIF OIDC` 스코핑 및 공급망 규율 (How — 아스키아트)

```text
[Backlog.md 티켓 1장] -> [단기 feature/* 브랜치] -> [Conventional Commits + ai-antigravity 서명]
                                                           |
                                                      PR 생성 (main 대상)
                                                           v
+-------------------------------------------------------------------------------------------------+
| 최대 엄격 PR 필수 게이트 6종 (병렬 실행 · permissions: contents: read · 클라우드 쓰기 0건)        |
|  1. unit-and-arch      : pytest L1 단위/Hypothesis + AST 피트니스 + 커버리지(core>=90%, 전체>=85%)|
|  2. postgres-integration: 실물 PostgreSQL 18(C.UTF-8) 서비스 컨테이너 + 마이그레이션 + 8워커 병렬 |
|                           UPSERT 교착·중복 0건 + SKIP LOCKED/lease_token + 부모/자식 트리거 + sqlfluff|
|  3. mock-e2e-playwright: 실물 PostgreSQL 18 서비스 컨테이너 + Playwright 브라우저 캐시 +          |
|                           --disable-dev-shm-usage + 16대 시나리오 + OpenAPI 3.1/RFC 9457 검증    |
|  4. iac-and-lint       : ruff(S·C901) + source-header lint --strict (추적 디렉터리 한정) +        |
|                           actionlint + terraform validate + kubeconform -strict                  |
|                           (-schema-location deploy/schemas/ 로컬 고정 Argo CRD 스키마 포함)      |
|  5. security-pr        : gitleaks + uv export --frozen 기반 pip-audit + checkov(CKV_GCP_60 통과,|
|                           CKV_GCP_6·allUsers 인그레스 근거 주석 억제 검증) +                     |
|                           Trivy(IaC·로컬 이미지, .trivyignore 최대 14일 티켓 만료 정책)           |
|  6. cost-pr            : check_cost_guardrails.py(상시) + Infracost <= $35/월                    |
|                           (infra/** 변경 PR 또는 Dependabot 시크릿 구성 환경에서 실행)            |
+---------------------------------------------------------+---------------------------------------+
                                                          | 전원 통과 -> Squash and merge (main)
                                                          v
+-------------------------------------------------------------------------------------------------+
| Continuous Deployment (deploy.yml — 2잡 분리 · 40자 Action SHA 고정 · WIF OIDC 무키 인증)        |
|  [잡 1: build-and-attest (ci-builder, permissions: contents: read, id-token: write,              |
|                           attestations: write)]                                                 |
|   - 베이스 이미지 @sha256 고정 + uv sync --frozen 비루트 빌드 (crawl-forge-api, crawl-forge-worker)|
|   - Trivy CRITICAL/HIGH 0건 게이트 + CycloneDX SBOM + SLSA v1.0 Provenance 증명                   |
|   - 불변 다이제스트(@sha256) 아티팩트 출력 (mutable 태그 전달 금지)                                |
|                                                         |                                       |
|                                          [GitHub Environment: production 수동 승인]              |
|                                                         v                                       |
|  [잡 2: deploy (ci-deployer, permissions: contents: read, id-token: write, attestations: read)]  |
|   1. gh attestation verify --signer-workflow 불변 @sha256 다이제스트 검증                         |
|      + 현재 라이브 crawl-forge-worker@sha256를 메모리 변수 PREV_WORKER_DIGEST 에 캡처             |
|        (카나리 통과 전까지 release-metadata 버킷 덮어쓰기 금지)                                  |
|   2. Cloud Run Job crawl-forge-migrator 이미지 갱신·실행 (DDL + [현재-1, 현재+6] 파티션·트리거)  |
|   3. Cloud Run Service crawl-forge-api 카나리(0% 트래픽, 태그: canary, 고정 비밀 숫자 버전,       |
|      리비전 레이블 deployment-sha=<GITHUB_SHA_SHORT> 부여)                                       |
|      -> /health/live + /health/ready(X-Health-Probe-Key) 스모크 통과                             |
|      -> [if: failure() — Step 2 실행 실패 또는 Step 3 카나리 실패 공통 복귀 핸들러]               |
|         0% canary 태그 정리 + PREV_WORKER_DIGEST != NEW_WORKER_DIGEST이면                        |
|         crawl-forge-migrator를 PREV_WORKER_DIGEST로 즉시 복귀                                    |
|         (기존 stable=100 및 releases/worker-prev-stable.json 무영향)                             |
|      -> 성공 시 현재 stable 리비전의 deployment-sha != GITHUB_SHA_SHORT일 때만                   |
|         기존 stable을 prev-stable로 이전 후 신규 리비전 stable=100 승격                          |
|         (동일 GITHUB_SHA 재시도 시 prev-stable 덮어쓰기 생략; 최초 배포 시 즉시 stable=100)      |
|         · canary 태그 정리                                                                       |
|   4. Step 3 통과 후 releases/worker-prev-stable.json의 deploymentSha != GITHUB_SHA 일 때만        |
|      { deploymentSha, currentWorkerDigest: NEW, prevWorkerDigest: PREV } 원자 갱신               |
|      (API 전용 변경 릴리스 시에도 prev-stable API/워커 버전 정렬 및 재시도 멱등성 동시 보장)      |
|      + 나머지 Cloud Run Jobs 5종(worker·drainer·housekeeper·backup·metrics-pusher)               |
|        @sha256 다이제스트 원자적 갱신                                                            |
+---------------------------------------------------------+---------------------------------------+
                                                          |
      +---------------------------------------------------+----------------------------------+
      |                                                   |                                  |
      v                                                   v                                  v
[rollback.yml (ci-rollback)]                    [drift-check.yml (ci-drift-reader)] [benchmark-and-mutation.yml]
- production-rollback 수동 승인                  - 일간 읽기 전용 WIF 자격            - 주간·수동 전용
- attestations: read로 prev-stable 검증          - terraform plan -lock=false         - 10만 행 파티션 프루닝
- 실행 중 worker·drainer 잡 즉시 cancel          - 서비스/잡별 ignore_changes 감사     - AST 변이 사멸률 >= 80%
- API prev-stable + Jobs 6종 직전 @sha256 복귀
  (트래픽 전환 명령 <= 20초, E2E <= 3분)
```

### 2.1 공급망 · `WIF OIDC` 프로바이더 + 4종 `principalSet` 스코핑 · Terraform 소유권 경계
- **서드파티 Action 40자 커밋 SHA 고정**: 모든 워크플로의 `uses:`는 가변 태그(`@v4`) 대신 40자 전체 커밋 SHA(`@<40-hex> # vX.Y.Z`)로 고정하고 `Dependabot`으로 월간 갱신한다.
- **최소 `permissions:` 명시**: 모든 워크플로 최상단에 `permissions: {}`를 선언하고 잡별 최소 권한(`build-and-attest`: `contents: read`, `id-token: write`, `attestations: write`; `deploy`: `contents: read`, `id-token: write`, `attestations: read`; `rollback`: `contents: read`, `id-token: write`, `attestations: read`; `drift-check`: `contents: read`, `id-token: write`)만 부여한다.
- **GCP Workload Identity Pool Provider 복합 CEL 매핑 및 4종 단일 속성 `principalSet` IAM 바인딩 (`missing key` 및 다중 속성 미지원 원천 방지)**:
  - GCP IAM `principalSet://iam.googleapis.com/projects/<NUM>/locations/global/workloadIdentityPools/<POOL>/attribute.<key>/<val>`은 단일 속성 매칭만 지원하므로, 공유 OIDC 프로바이더 1개에 `attribute_condition = "assertion.repository_id == '<repo_id>' && assertion.repository == 'coralstay/crawl-forge' && assertion.ref == 'refs/heads/main'"`을 고정하고, `attribute_mapping`에 안전하게 null 처리한 복합 속성 **`"attribute.workflow_env" = "assertion.job_workflow_ref + '::' + (has(assertion.environment) ? assertion.environment : 'none')"`**을 매핑한다.
  - 4개 CI 서비스 계정은 각각 정확히 일치하는 단일 `principalSet` URI로 바인딩한다:
    1. `ci-builder`: `.../attribute.workflow_env/coralstay/crawl-forge/.github/workflows/deploy.yml@refs/heads/main::none` — `roles/artifactregistry.writer` 한정.
    2. `ci-deployer`: `.../attribute.workflow_env/coralstay/crawl-forge/.github/workflows/deploy.yml@refs/heads/main::production` — `roles/run.admin`, `roles/artifactregistry.reader`, 6개 Cloud Run 실행 서비스 계정(`sa-api`, `sa-worker`, `sa-migrator`, `sa-housekeeper`, `sa-backup`, `sa-metrics`)에 대한 `roles/iam.serviceAccountUser`, `release-metadata` 버킷 `roles/storage.objectAdmin`, 그리고 `CRAWL_FORGE_PROBE_KEY` 비밀 접근만 허용(마스터 `CRAWL_FORGE_API_KEY` 접근 금지).
    3. `ci-rollback`: `.../attribute.workflow_env/coralstay/crawl-forge/.github/workflows/rollback.yml@refs/heads/main::production-rollback` — `roles/run.admin` (트래픽 복귀·6종 Cloud Run Job 이미지 복귀·실행 중 `worker`/`drainer` 취소), `roles/artifactregistry.reader`, 6개 Cloud Run 실행 서비스 계정(`sa-api`, `sa-worker`, `sa-migrator`, `sa-housekeeper`, `sa-backup`, `sa-metrics`)에 대한 `roles/iam.serviceAccountUser`, `release-metadata` 버킷 `roles/storage.objectViewer` (`releases/worker-prev-stable.json` 읽기 전용; 복구 전 `gh attestation verify` 필수 검증).
    4. `ci-drift-reader`: `.../attribute.workflow_env/coralstay/crawl-forge/.github/workflows/drift-check.yml@refs/heads/main::none` — `tfstate` 버킷 `roles/storage.objectViewer` (`terraform plan -lock=false` 상태 조회 전용), 5개 GCS 버킷 메타데이터 `roles/storage.bucketViewer` (`storage.buckets.get` 전용 · 데이터 객체 열람 불가), Private Service Access `roles/servicenetworking.viewer`, WIF 풀/프로바이더 `roles/iam.workloadIdentityPoolViewer`, API 활성화 상태 `roles/serviceusage.serviceUsageViewer`, 그리고 인프라 리소스 읽기 전용(`roles/run.viewer`, `roles/cloudsql.viewer`, `roles/compute.networkViewer`, `roles/iam.securityReviewer`, `roles/monitoring.viewer`, `roles/cloudscheduler.viewer`, `roles/artifactregistry.reader`, `roles/secretmanager.viewer` — `secretAccessor` 미부여; 총 13종 최소 읽기 역할).
- **Terraform vs CD 소유권 경계 (리소스 유형별 `lifecycle { ignore_changes }` 정합성 보장)**:
  - `google_cloud_run_v2_service` (`crawl-forge-api`): `lifecycle { ignore_changes = [template[0].containers[0].image, template[0].labels, labels, effective_labels, terraform_labels, traffic, client, client_version] }` (`deploy.yml` Step 3 `deployment-sha` 리비전·서비스 레이블 변경 시 `drift-check.yml` 거짓 드리프트 방지).
  - `google_cloud_run_v2_job` (6종 잡 전체): `lifecycle { ignore_changes = [template[0].template[0].containers[0].image, client, client_version] }` (`google_cloud_run_v2_job`에는 `traffic` 속성이 없으며 컨테이너 경로가 `template[0].template[0].containers[0].image`임).
  - 이를 통해 `deploy.yml`·`rollback.yml`의 라이브 `@sha256` 이미지·트래픽 갱신이 `drift-check.yml`에서 거짓 드리프트를 일으키지 않으며, `RUNBOOK` 2절 비밀 숫자 버전 회전용 `terraform apply`가 라이브 컨테이너 이미지를 구 다이제스트로 되돌리는 사고를 원천 차단한다.
- **취약점 스캔 거버넌스**: `pip-audit`은 `uv export --frozen --no-hashes`로 잠긴 전이 의존성 전체를 스캔한다. `.trivyignore` 예외는 사유·Backlog 티켓 ID·최대 14일 만료일(`exp:YYYY-MM-DD`)을 명시한 항목에 한해 허용하며 만료 시 CI가 즉시 실패한다.
- **Dependabot PR `cost-pr` 처리**: `check_cost_guardrails.py`(오프라인 정적 비용 가드레일)는 모든 PR에서 무조건 실행하고, `INFRACOST_API_KEY`가 필요한 `Infracost` API 조회는 `infra/**` 변경 시(또는 Dependabot 전용 시크릿이 구성된 경우) 실행한다.

---

## 3. `Prometheus` 관측 지표 레지스트리 및 8종 운영 경보 규칙 (`PromQL`)

### 3.1 배치 관측성 아키텍처, 평가 엔진 및 5종 제한 레이블 경계
- **정본 GCP 지표 수집·경보 평가 엔진 (`GMP` 매핑 및 5분 푸시 지터 방어)**: `crawl-forge-api`는 `min_instances=0` 서버리스 서비스이므로 상시 풀 스크래퍼 대신 **5분 주기 `Cloud Scheduler -> Cloud Run Job crawl-forge-metrics-pusher`**(`sa-metrics`, `api_ro` 읽기 전용)가 아래 9종 경량 DB 지표를 산출해 **Google Cloud Monitoring API (`projects.timeSeries.create`)로 `prometheus.googleapis.com/<metric_name>/gauge` (`monitoredResource.type = "prometheus_target"`, 고정 리소스 레이블 `location="asia-northeast3"`, `cluster="cloud-run"`, `namespace="crawl-forge"`, `job="crawl-forge-metrics-pusher"`, `instance="crawl-forge-prod"`)** 형식으로 기록한다. Cloud Monitoring Managed Service for Prometheus (GMP)는 이 지표를 PromQL에서 `<metric_name>`으로 직접 조회하며, 5분 푸시 주기 지터(콜드 스타트·스케줄러 편차)로 인한 5분 기본 룩백 누락·`for` 타이머 리셋·`absent()` 오탐을 원천 차단하기 위해 **8종 경보 전체에 `last_over_time(...[15m])` 및 `absent_over_time(...[15m])`를 적용**한다(월 추정 `$1.55 ~ $3.50`, `DESIGN_SPEC` 7.2절 예산 반영). 동시에 `crawl-forge-api`의 `GET /metrics` (`X-Metrics-Token: <CRAWL_FORGE_METRICS_TOKEN>`, 30초 단일 비행 캐시)는 동일한 9종 지표를 표준 Prometheus 텍스트 형식으로 노출해 로컬·선택 자가 호스팅 Prometheus 환경에서도 100% 호환된다.
- **전 지표 필수 `0` 방출 및 전체 등록 `crawl_targets` 기준 규약 (`last_over_time(...[15m])` 지연 합산 및 자동 일시중지 맹점 동시 차단)**: `crawl-forge-metrics-pusher`는 서킷 브레이커로 `enabled = FALSE`가 된 자동 일시중지 대상까지 누락 없이 경보를 발동하고 창 만료 후 `0`으로 복귀시키기 위해 **`enabled = TRUE` 필터 없이 전체 등록 `crawl_targets`** (또는 고정 3개 파티션 테이블)를 기준 테이블로 사용한다. `crawl_forge_compliance_blocks_15m`(전체 `crawl_targets CROSS JOIN` 4개 차단 코드 `BLOCKED_HTTP_FORBIDDEN`, `BLOCKED_HTTP_451`, `BLOCKED_LOGIN_WALL`, `BLOCKED_ANTI_BOT_CHALLENGE`), `crawl_forge_host_rate_429_10m`, `crawl_forge_origin_robots_unreachable_duration_seconds`, `crawl_forge_dlq_unreplayed_total`, `crawl_forge_worker_oom_or_crash_15m`, `crawl_forge_partition_future_months_remaining` 모두에 `LEFT JOIN` + `COALESCE(..., 0)`으로 매 5분 주기마다 **`0` 값을 상시 방출**하며, 호스트 단위 지표(`429`, `robots` 불가 도달, OOM/리스 만료)는 `crawl_targets.origin_url`뿐만 아니라 `allowed_redirect_hosts` 파생 오리진 집합 `target_origins(target)` 전체를 합산(`SUM`/`MAX`)한다.
- **레이블 카디널리티 강제 규칙**: 허용 메트릭 레이블은 **`platform_code`, `decision_code`, `stage`, `status`, `table_name` 5종으로 엄격히 제한**한다(`table_name`은 3개 월별 파티션 테이블로 고정). `run_id` UUID, 원시 URL, 임의 리다이렉트 호스트명을 레이블로 사용하는 것은 금지한다.

| 지표명 (`GMP`: `prometheus.googleapis.com/<명>/gauge`) | 타입 | 허용 레이블 | 산출 근거 (`PostgreSQL 18` `api_ro` 읽기 전용) |
|---|---|---|---|
| `crawl_forge_compliance_blocks_15m` | Gauge | `platform_code`, `decision_code` | 전체 `crawl_targets CROSS JOIN` 4개 차단 코드 `LEFT JOIN compliance_audit_logs` 최근 15분 차단 건수 (`COALESCE(..., 0)`) |
| `crawl_forge_latest_run_attempted_extract_pages` | Gauge | `platform_code` | `run_type IN ('SCHEDULED','BACKFILL') AND status IN ('COMPLETED','DEGRADED_DRIFT','ABORTED_COMPLIANCE','FAILED') AND finished_at_utc IS NOT NULL` 최신 종료 실행 `attempted_extract_pages` |
| `crawl_forge_latest_run_quarantined_pages` | Gauge | `platform_code` | `run_type IN ('SCHEDULED','BACKFILL') AND status IN ('COMPLETED','DEGRADED_DRIFT','ABORTED_COMPLIANCE','FAILED') AND finished_at_utc IS NOT NULL` 최신 종료 실행 `quarantined_pages` |
| `crawl_forge_host_rate_429_10m` | Gauge | `platform_code` | 전체 `crawl_targets LEFT JOIN host_runtime_states` (`target_origins(target)` 전체 합산)의 `rate_429_window_jsonb` 최근 10분 건수 (`COALESCE(..., 0)`) |
| `crawl_forge_origin_robots_unreachable_duration_seconds` | Gauge | `platform_code` | 전체 `crawl_targets LEFT JOIN origin_policies` (`target_origins(target)` 전체 `MAX`)의 `robots_unreachable_since_utc` 경과 초(정상이면 `0`) |
| `crawl_forge_dlq_unreplayed_total` | Gauge | `platform_code` | 전체 `crawl_targets t LEFT JOIN dead_letter_jobs d ON d.platform_code = t.platform_code AND d.replayed_at_utc IS NULL`의 `COUNT(d.dlq_id)` (미재처리 `0`건이어도 `0` 상시 방출) |
| `crawl_forge_worker_oom_or_crash_15m` | Gauge | `platform_code` | 전체 `crawl_targets LEFT JOIN host_runtime_states` (`target_origins(target)` 전체 합산)의 `lease_expired_window_jsonb` 최근 15분 좀비 리퍼 전환 건수 (`COALESCE(..., 0)`; K8s 프로필은 `kube-state-metrics` 병행) |
| `crawl_forge_backup_last_success_timestamp_seconds` | Gauge | 없음 | `backup_runs WHERE status='SUCCESS'` 최신 `finished_at_utc` Unix 초 |
| `crawl_forge_partition_future_months_remaining` | Gauge | `table_name` | 고정 3테이블(`product_snapshots`, `ranking_snapshots`, `compliance_audit_logs`) `LEFT JOIN pg_inherits` + `pg_get_expr(c.relpartbound, c.oid)` 파싱 `COALESCE(..., 0)` (0개월이어도 `0` 시계열 상시 방출) |

### 3.2 8종 운영 경보 규칙 (실행 가능 `PromQL` 정본 — 5분 푸시 지터 방어)

| 번호 | 경보명 | `PromQL` 판정 식 | `for` | 심각도 | 연계 런북 |
|---:|---|---|---|---|---|
| 1 | `CrawlForgeComplianceBlockSpike` | `sum by (platform_code) (last_over_time(crawl_forge_compliance_blocks_15m{decision_code=~"BLOCKED_HTTP_FORBIDDEN\|BLOCKED_HTTP_451\|BLOCKED_LOGIN_WALL\|BLOCKED_ANTI_BOT_CHALLENGE"}[15m])) >= 5` | `1m` | `Critical` | `RUNBOOK` 3.2절 |
| 2 | `CrawlForgeMarkupDriftQuarantine` | `(last_over_time(crawl_forge_latest_run_attempted_extract_pages[15m]) > 0) and ((last_over_time(crawl_forge_latest_run_quarantined_pages[15m]) >= 5 and (last_over_time(crawl_forge_latest_run_quarantined_pages[15m]) / last_over_time(crawl_forge_latest_run_attempted_extract_pages[15m])) > 0.10) or ((last_over_time(crawl_forge_latest_run_quarantined_pages[15m]) / last_over_time(crawl_forge_latest_run_attempted_extract_pages[15m])) > 0.50))` | `5m` | `High` | `RUNBOOK` 3.3절 |
| 3 | `CrawlForgeRateLimit429Surge` | `last_over_time(crawl_forge_host_rate_429_10m[15m]) >= 10` | `2m` | `High` | `RUNBOOK` 3.1절 |
| 4 | `CrawlForgeRobotsUnreachable5xx` | `last_over_time(crawl_forge_origin_robots_unreachable_duration_seconds[15m]) >= 1800` | `5m` | `Warning` | `RUNBOOK` 3.2절 |
| 5 | `CrawlForgeDlqBacklogGrowing` | `sum by (platform_code) (last_over_time(crawl_forge_dlq_unreplayed_total[15m])) > 50` | `1h` | `Warning` | `RUNBOOK` 3.1절 |
| 6 | `CrawlForgePlaywrightOomOrCrash` | `last_over_time(crawl_forge_worker_oom_or_crash_15m[15m]) >= 3` | `2m` | `High` | `RUNBOOK` 3.4절 |
| 7 | `CrawlForgeBackupStale` | `absent_over_time(crawl_forge_backup_last_success_timestamp_seconds[15m]) or ((time() - last_over_time(crawl_forge_backup_last_success_timestamp_seconds[15m])) > 93600)` | `15m` | `Critical` | `RUNBOOK` 3.5절 |
| 8 | `CrawlForgePartitionHeadroomLow` | `absent_over_time(crawl_forge_partition_future_months_remaining{table_name="product_snapshots"}[15m]) or absent_over_time(crawl_forge_partition_future_months_remaining{table_name="ranking_snapshots"}[15m]) or absent_over_time(crawl_forge_partition_future_months_remaining{table_name="compliance_audit_logs"}[15m]) or (last_over_time(crawl_forge_partition_future_months_remaining[15m]) < 2)` | `1h` | `High` | `RUNBOOK` 3.5절 |

---

## 4. 브랜치 · 커밋 · `Doc-as-Code` 규율

- `main` 브랜치 직접 푸시와 필수 검사 미통과 병합, 규칙셋 우회(`bypass_actors: []`)는 전면 금지한다.
- 모든 기능·수정은 `Backlog.md` 티켓 1장 단위의 단기 `feature/*` 또는 `fix/*` 브랜치에서 `ai-antigravity` 키로 서명(`-S`) 커밋하고, `AGENTS.md` 2.1절 소유 정본 문서를 같은 `PR`에서 동시 갱신한다.
- `PR` 워크플로 6종은 클라우드 쓰기 자격 증명을 일절 주입받지 않으며, `Dependabot` `PR`은 자동 병합 없이 전체 게이트 통과 후 수동 검토한다.
