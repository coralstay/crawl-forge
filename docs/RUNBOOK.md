---
title: crawl-forge 운영 절차서 (Runbook)
description: '4단계 순차 부트스트랩(Server CA 볼륨·비슈퍼유저 SQL 롤 분리), 11종 비밀 무중단 회전·유출 차단, 감사 API 기반 6대 장애 대응, pg_export_snapshot 동기화 백업 복구 대사 및 비상 롤백 정본'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 운영 절차서 (`Runbook`)

- 상위 설계 정본: [DESIGN_SPEC.md](DESIGN_SPEC.md)
- 연계 API·배포 정본: [API_CONTRACT.md](API_CONTRACT.md), [CICD_STRATEGY.md](CICD_STRATEGY.md)

---

## 1. 최초 4단계 순차 부트스트랩 체크리스트 (의존성 역전 및 슈퍼유저 누수 원천 차단)

상태 저장소·IAM 생성 -> 비밀 주입·초기 서명 이미지 푸시 -> 컴퓨트 생성(스케줄러 일시중지)·스키마/비슈퍼유저 롤 초기화 -> 카나리 승격·경보 활성화·스케줄러 가동 순서로 엄격 분리한다.

1. **1단계 — 기반 · 네트워크 · 상태 저장소 · 서비스 계정 선행 프로비저닝 (`infra/phase1-foundation`, 컴퓨트 미생성)**:
   - 로컬에서 `Terraform` 다중 플랫폼 잠금 파일(`linux_amd64`, `darwin_arm64`)을 고정하고 원격 상태 버킷에 `uniform_bucket_level_access`·`public_access_prevention=enforced`·객체 버전 관리를 활성화한다.
   - `GitHub Environments`에 `production`과 `production-rollback` 수동 승인 환경을 생성하고 `main` 필수 상태 검사 6종을 등록한다.
   - `phase1` `Terraform apply`로 다음 자원을 생성한다:
     - **4종 CI `WIF` 서비스 계정**(`ci-builder`, `ci-deployer`, `ci-rollback`, `ci-drift-reader`) + 공유 OIDC 프로바이더(`attribute.workflow_env` 복합 CEL 매핑) 및 4종 단일 속성 `principalSet` 바인딩.
     - **7종 최소 권한 런타임·스케줄러 서비스 계정 생성 및 버킷·비밀·프로젝트 IAM 바인딩** (Direct VPC Egress로 Private IP 직접 접속하므로 6개 실행 SA에 불필요한 `roles/cloudsql.client` 미부여; 6개 실행 SA 모두 `CRAWL_FORGE_CLOUDSQL_SERVER_CA` `secretAccessor` 포함; Cloud Run Job 단위 `roles/run.invoker` 바인딩은 잡이 생성되는 3단계 `infra/phase2-compute`에서 적용): `sa-api` (`repro-bundles` `objectViewer`, `golden-fixtures` `objectAdmin`, scoped `secretAccessor`), `sa-worker` (`worker` 및 `drainer` 잡 공유 실행, `repro-bundles` `objectCreator`, scoped `secretAccessor`), `sa-migrator` (`golden-fixtures` `objectViewer`, `CRAWL_FORGE_CLOUDSQL_SERVER_CA` 및 6종 DB DSN 전체 scoped `secretAccessor` — 5종 런타임 DSN은 컨테이너 env 미마운트, `--sync-role-passwords`/`--rotate-role` 실행 시에만 Secret Manager API 온디맨드 조회), `sa-housekeeper` (scoped `secretAccessor`), `sa-backup` (`backups` `objectCreator`, scoped `secretAccessor`), `sa-metrics` (`roles/monitoring.metricWriter`, scoped `secretAccessor`), **`sa-scheduler`** (계정 생성만 1단계 수행, 6종 잡 `roles/run.invoker` 바인딩은 3단계 적용).
     - `Artifact Registry`, 기반 관리 버킷 2종(`tfstate`, `release-metadata` — 버전관리·`public_access_prevention=enforced`, 런타임 SA 접근 금지) 및 런타임 `Cloud Storage` 버킷 3종(`repro-bundles` 30일·`soft_delete=0`, `golden-fixtures` 영속, `backups` 버전관리·보존잠금), VPC·Private Service Access, `Cloud SQL PostgreSQL 18` 인스턴스 (`db-f1-micro`, Private IP `ipv4_enabled=false`, **`ssl_mode="ENCRYPTED_ONLY"`** + Checkov `CKV_GCP_6` 근거 주석 억제, `max_connections="40"`, `work_mem="2048"` [KB, 2 MiB]; Terraform `google_sql_database`는 `libc` 로케일만 지원하므로 운영 `C.UTF-8` 내장 로케일 DB 생성은 3단계 `crawl-forge-migrator` SQL로 수행), 빈 `Secret Manager` 컨테이너 **11종**.
     - **`google_sql_user`는 오직 `crawlforge_migrator` 1개만 생성**한다(Terraform 1.11+ `password_wo` / `password_wo_version` 또는 초기 부트스트랩 직후 회전 + `lifecycle { ignore_changes = [password] }` 적용해 `terraform.tfstate` 평문 비밀번호 잔류 방지). 런타임 `_a`/`_b` 계정은 `cloudsqlsuperuser` 자동 부여를 막기 위해 절대 `google_sql_user`로 생성하지 않는다.
2. **2단계 — 11종 실제 비밀 버전 주입 및 초기 서명 이미지 푸시**:
   - 1단계 Terraform 출력(`google_sql_database_instance.main.server_ca_cert[0].cert`)으로 **`CRAWL_FORGE_CLOUDSQL_SERVER_CA`** `:1` 버전을 먼저 등록한다. 이어서 Private IP 주소와 **`sslmode=verify-ca&sslrootcert=/secrets/cloudsql/server-ca.pem`**을 포함한 6종 DB DSN(`CRAWL_FORGE_DB_MIGRATOR_DSN`, `CRAWL_FORGE_DB_WORKER_DSN`, `CRAWL_FORGE_DB_API_RO_DSN`, `CRAWL_FORGE_DB_API_CONTROL_DSN`, `CRAWL_FORGE_DB_HOUSEKEEPER_DSN`, `CRAWL_FORGE_DB_BACKUP_DSN`)과 4종 키(`CRAWL_FORGE_API_KEY`, `CRAWL_FORGE_API_KEY_PREV="__DISABLED__"`, `CRAWL_FORGE_PROBE_KEY`, `CRAWL_FORGE_METRICS_TOKEN`)의 `:1` 버전을 `--data-file=-` 표준입력으로 등록한다.
   - `deploy.yml` Job 1 (`build-and-attest`)을 실행해 최초 서명·증명 완료 불변 `@sha256` 이미지 2종(`crawl-forge-api`, `crawl-forge-worker` — `ENTRYPOINT ["tini", "--", "crawl-forge"]`)을 `Artifact Registry`에 푸시한다.
3. **3단계 — 컴퓨트·잡 IAM 생성(스케줄러 `paused = true`) 및 DB·스키마·비슈퍼유저 롤 초기화 (`infra/phase2-compute` + `crawl-forge-migrator`)**:
   - `infra/phase2-compute` `Terraform apply`로 2단계 `@sha256` 초기 다이제스트, `:1` 비밀 버전(`crawl-forge-migrator`는 `CRAWL_FORGE_DB_MIGRATOR_DSN:1`과 `CRAWL_FORGE_GCP_PROJECT_ID`만 바인딩하고 5종 런타임 DSN은 env 미마운트), **`CRAWL_FORGE_CLOUDSQL_SERVER_CA:1` 읽기 전용 비밀 볼륨 마운트(`/secrets/cloudsql/server-ca.pem`)**, Direct VPC Egress(`PRIVATE_RANGES_ONLY`), `crawl-forge-api` 서비스 상한 `scaling.max_instance_count=3` / 리비전 상한 `template.scaling.max_instance_count=2`, 리소스별 `lifecycle { ignore_changes }` (`google_cloud_run_v2_service`: `[template[0].containers[0].image, template[0].labels, labels, effective_labels, terraform_labels, traffic, client, client_version]`; `google_cloud_run_v2_job`: `[template[0].template[0].containers[0].image, client, client_version]`), 6종 잡 `args` 전용 바인딩(`command` 미재정의로 `tini` PID 1 유지)을 적용해 `Cloud Run Service` (`crawl-forge-api`), **6종 `Cloud Run Jobs`** (`worker`, `drainer`, `migrator`, `housekeeper`, `backup`, `metrics-pusher`), **잡 단위 `google_cloud_run_v2_job_iam_member` (`sa-api` -> `crawl-forge-drainer` `roles/run.invoker`, `sa-scheduler` -> 6종 잡 전체 `roles/run.invoker`, 컨테이너 오버라이드 `0`건)** 및 **6종 `Cloud Scheduler`**(`sa-scheduler` 호출, **초기 `paused = true`**)를 생성한다.
   - `gcloud run jobs execute crawl-forge-migrator --args="migrate,--init-database,--sync-role-passwords"`를 최초 실행해 ① `postgres` 유지보수 DB에서 멱등적으로 `CREATE DATABASE crawlforge OWNER crawlforge_migrator TEMPLATE template0 ENCODING 'UTF8' LOCALE_PROVIDER = builtin BUILTIN_LOCALE = 'C.UTF-8'` 실행, ② 19개 물리 테이블·34개 보조 인덱스·3종 월별 파티션(`[현재월-1, 현재월+6]` + `compliance_audit_logs_YYYY_MM` 자식별 `UPDATE/DELETE/TRUNCATE` 문장 트리거 개별 부착), ③ **5종 비로그인 그룹 역할**(`worker_role`, `api_ro_role`, `api_control_role`, `housekeeper_role`, `backup_role`; 6번째 `crawlforge_migrator`는 1단계 `google_sql_user` 로그인 역할)과 **5개 활성 `_a` SQL 로그인 롤(`LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT`) + 5개 대기 `_b` SQL 비로그인 롤(`NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT`)** 생성, ④ Secret Manager API (`AccessSecretVersion`, 기본 `:1`)로 Direct VPC 내부에서 5개 런타임 DSN 비밀번호를 `_a` 롤에 동기화, ⑤ `SELECT r.rolname FROM pg_roles r WHERE r.rolname ~ '^crawlforge_.*_[ab]$' AND (r.rolsuper OR EXISTS (SELECT 1 FROM pg_roles cs WHERE cs.rolname = 'cloudsqlsuperuser' AND pg_has_role(r.oid, cs.oid, 'MEMBER')))` 결과 **`0`행 단언**, ⑥ `DESIGN_SPEC` 6.3절 테이블·시퀀스 권한 매트릭스를 원자적 적용한다.
4. **4단계 — 카나리 승격, 초기 백업 시드, 경보 정책 활성화 및 스케줄러 가동**:
   - `deploy.yml` Job 2 (`deploy`, `production` 수동 승인)를 실행해 최초 배포 가드(`stable=100` 직접 승격, `releases/worker-prev-stable.json` 초기화) 하에 `crawl-forge-api` 카나리 검증(`/health/live`, `/health/ready` `X-Health-Probe-Key`) 및 승격을 확인한다(외부 스크래퍼 사용 시 운영자가 별도로 `X-Metrics-Token`으로 `/metrics` `200 OK`를 확인한다).
   - 0일차 `CrawlForgeBackupStale` (Alert #7) 오탐을 막기 위해 **`gcloud run jobs execute crawl-forge-backup`**를 1회 수동 실행해 `backup_runs (status='SUCCESS')` 1건 기록을 확인한 뒤, `crawl-forge-metrics-pusher` 1회 수동 실행으로 9종 `prometheus.googleapis.com/<metric_name>/gauge` 지표 도달을 확인하고 Cloud Monitoring Managed Prometheus 8종 `PromQL` 경보 정책 활성화 및 6종 `Cloud Scheduler` 트리거의 `paused` 해제를 완료한다.

---

## 2. 11종 비밀 무중단 회전 및 유출 비상 차단

*(정기 회전 주기 90~180일. 모든 런타임 마운트 비밀은 `:latest` 대신 **고정 숫자 비밀 버전**을 `Terraform` 변수로 전달한다. **`google_cloud_run_v2_service`에 `lifecycle { ignore_changes = [traffic, ...] }`가 설정되어 있으므로, `crawl-forge-api`의 비밀 숫자 버전을 `terraform apply`로 갱신하면 `0%` 트래픽 신규 리비전 `<new-rev>`가 생성된다. 기존 `stable`/`prev-stable` 태그를 삭제하는 `--set-tags`는 절대 사용하지 말고, 반드시 비파괴 2단계 명령 ① `gcloud run services update-traffic crawl-forge-api --update-tags=canary=<new-rev>` -> 헬스 검증 -> ② `gcloud run services update-traffic crawl-forge-api --update-tags=prev-stable=<old-rev>,stable=<new-rev> --remove-tags=canary --to-tags=stable=100` 순서로 승격을 완료해야 라이브 트래픽과 롤백 태그가 원자 전환된다.** 구 버전은 전환 완료 확인 후 `disable` -> 7일 유예 후 `destroy`한다. 유출 의심 시 유예 단계를 생략하고 즉시 신규 반영·`prev-stable` 재정렬 후 구 버전을 `destroy`한다.)*

### 2.1 `CRAWL_FORGE_API_KEY` 무중단 2단계 회전 (`CRAWL_FORGE_API_KEY_PREV` 활용)
1. 현재 활성 키를 `CRAWL_FORGE_API_KEY_PREV` 새 숫자 버전으로 등록하고 `terraform apply` + `crawl-forge-api` 카나리 태그 검증·`stable=100` 승격으로 양쪽 키 수용을 확인한다.
2. 신규 32바이트 이상 무작위 키를 `CRAWL_FORGE_API_KEY` 새 숫자 버전으로 등록·`terraform apply`·카나리 승격한 뒤 사내 클라이언트를 신규 키로 교체한다.
3. 로그에서 구 키 슬롯(`prev`) 사용이 `0`건임을 확인한 뒤 `CRAWL_FORGE_API_KEY_PREV`를 **`__DISABLED__`** 새 버전으로 복귀·승격한다.

### 2.2 `CRAWL_FORGE_PROBE_KEY` 및 `CRAWL_FORGE_METRICS_TOKEN` 회전
1. `CRAWL_FORGE_PROBE_KEY`: 신규 숫자 버전(`:N`)을 등록한 뒤 ① 먼저 `terraform apply` + `gcloud run services update-traffic`로 `crawl-forge-api`를 `:N`으로 카나리 검증(운영자가 `:N` 헤더로 `/health/ready` `200 OK` 확인) 및 `stable=100` 승격하고, ② 승격 완료 직후 `deploy.yml`의 프로브 비밀 참조 버전을 `:N`으로 갱신한다(단일 배포 동시 전환 시 `401` 교착 방지; 마스터 `CRAWL_FORGE_API_KEY`와 완전 분리).
2. `CRAWL_FORGE_METRICS_TOKEN`: 신규 숫자 버전을 등록하고 `terraform apply` + `crawl-forge-api` 카나리 승격 직후 외부/자가 호스팅 Prometheus 스크래퍼의 `X-Metrics-Token` 시크릿을 갱신해 `/metrics` `200 OK`를 확인한다(GCP `crawl-forge-metrics-pusher`는 `CRAWL_FORGE_DB_API_RO_DSN`으로 DB를 직접 조회하므로 토큰 회전 영향 `0`).

### 2.3 `PostgreSQL 18` 비슈퍼유저 이중 롤(`_a`/`_b`) 및 `crawlforge_migrator` 회전 (Private IP VPC 내부 실행)
1. **런타임·배치 5종 (`worker`, `api_ro`, `api_control`, `housekeeper`, `backup`)**:
   - `Cloud SQL`이 Private IP 전용이므로 운영자 로컬에서 직접 SQL을 치지 않고, 먼저 대기 슬롯(예: `_b`)의 신규 DSN 비밀 숫자 버전(`:N`)을 `Secret Manager`에 등록(`--data-file=-`)한다.
   - 권한 있는 운영자(`roles/run.admin`)가 Direct VPC Egress 내부에서 **`gcloud run jobs execute crawl-forge-migrator --args="migrate,--rotate-role,--role=<role>,--activate-slot=b,--secret-version=<N>"`**를 실행한다(`crawl-forge-migrator`는 5종 런타임 DSN을 env에 마운트하지 않고 Secret Manager API `AccessSecretVersion`으로 지정 버전 `:N`을 온디맨드 조회해 `ALTER ROLE crawlforge_<role>_b LOGIN PASSWORD ...`를 원자 적용한다).
   - 대상 `Cloud Run Service` (`terraform apply` 후 `gcloud run services update-traffic` 카나리 검증·`stable=100` 승격) 또는 `Cloud Run Job` (`terraform apply`)의 비밀 바인딩 버전을 `:N`으로 전환한다(리소스별 `lifecycle { ignore_changes }`로 라이브 이미지는 불변 유지).
   - **롤백 안전 유예**: 긴급 유출이 아닌 정기 회전에서는 `prev-stable` 리비전이 여전히 `_a` 비밀 버전을 참조할 수 있으므로, 7일 유예 기간 동안(또는 `prev-stable`이 `_b` 기반 리비전으로 교체될 때까지) `_a` 로그인을 유지한 뒤 **`gcloud run jobs execute crawl-forge-migrator --args="migrate,--deactivate-slot,--role=<role>,--slot=a"`**로 Direct VPC 내부에서 `pg_stat_activity` 활성 세션 `0`건 확인 및 `ALTER ROLE ... NOLOGIN`을 실행하고 구 비밀 버전을 비활성화한다.
2. **`CRAWL_FORGE_DB_MIGRATOR_DSN` (`crawlforge_migrator`)**:
   - 진행 중인 마이그레이션·월간 파티션 잡이 `0`건임을 확인한 뒤 `Cloud Scheduler` 월간 파티션 트리거를 일시 중지한다.
   - GCP 컨트롤 플레인 명령 **`gcloud sql users set-password crawlforge_migrator --instance=<instance> --prompt-for-password`**로 비밀번호를 교체하고 새 `Secret Manager` 숫자 버전을 등록한 뒤 `crawl-forge-migrator` 바인딩 갱신·드라이런 연결 성공을 확인하고 스케줄을 재개한다.

### 2.4 `CRAWL_FORGE_CLOUDSQL_SERVER_CA` 무중단 이중 PEM 회전
1. Cloud SQL Server CA 만료 90일 전 `gcloud sql ssl server-ca-certs create --instance=<instance>`로 차기 CA 인증서를 선행 발급한다.
2. 현재 활성 CA PEM과 차기 CA PEM을 함께 묶은 이중 CA 번들을 `CRAWL_FORGE_CLOUDSQL_SERVER_CA` 새 숫자 버전(`:N`)으로 등록하고, `terraform apply` + `crawl-forge-api` 카나리 승격으로 `api`와 6종 `Jobs`의 `/secrets/cloudsql/server-ca.pem` 볼륨을 `:N`으로 전환한다.
3. `gcloud sql ssl server-ca-certs rotate --instance=<instance>`로 Cloud SQL 서버 인증서를 차기 CA로 전환하고 연결 이상 `0`건을 확인한 뒤, 만료된 구 CA를 제거한 `:N+1` 버전으로 정리한다.

---

## 3. 6대 운영 장애 대응 절차 (`Playbooks`, 전 절차 감사 API 기반)

운영자는 장애 대응 시 운영 데이터베이스에 직접 ad-hoc SQL을 실행하지 않고, `API_CONTRACT.md`에 정의된 조회·멱등·감사 제어 엔드포인트를 사용한다. 응답 필드명은 `API_CONTRACT.md` 3.3절의 `camelCase`를 따른다.

### 3.1 `HTTP 429` 급증 및 호스트 서킷 브레이커 개방 (`CrawlForgeRateLimit429Surge` · `CrawlForgeDlqBacklogGrowing`)
1. `GET /v1/runs`, `GET /v1/targets`, `/metrics` (`crawl_forge_host_rate_429_10m`)에서 대상 플랫폼의 `429` 누적 건수를 확인한다.
2. `PATCH /v1/targets/{platformCode}` (`Idempotency-Key` 포함)로 `politenessDelayMs`를 2배 이상 상향하고 `maxConcurrency`를 `1`로 축소한다(`compliance_audit_logs`에 `TARGET_CONFIG_UPDATED` 자동 기록).
3. 호스트 쿨다운(`300`초) 종료 후 소규모 확인 실행에서 `429` `0`건을 확인하고, `GET /v1/dlq?platformCode=<p>&unreplayedOnly=true`로 조회한 일시 실패 항목의 `dlqId`만 `POST /v1/dlq/{dlqId}/replay` (신규 `DLQ_REPLAY` 실행 생성)로 재처리한다.

### 3.2 `HTTP 403/451` · 로그인벽 · CAPTCHA · `robots.txt 429/5xx` · `TDMRep` 차단 (`CrawlForgeComplianceBlockSpike` · `CrawlForgeRobotsUnreachable5xx`)
1. **절대 원칙: 어떠한 기술적 우회(프록시 변경, 헤더 위조, CAPTCHA 풀이)도 시도하지 않는다.**
2. `GET /v1/targets?autoPausedOnly=true` 및 `GET /v1/compliance/audits?platformCode=<p>`에서 `decisionCode`, `policySource`, `autoPausedReason`, `complianceBlockedUntilUtc`를 확인한다.
   - `DISALLOWED_ROBOTS_5XX` / `DISALLOWED_ROBOTS_429`: 대상 서버 일시 장애이므로 `RFC 9309 §2.3.1.4`에 따라 자동 보수적 보류 상태를 유지하고 1시간 뒤 `/robots.txt` 정상 복구 여부만 재점검한다.
   - `DISALLOWED_ROBOTS_TXT` / `DISALLOWED_TDM_RESERVATION` / `DISALLOWED_TDM_UNREACHABLE` / `DISALLOWED_X_ROBOTS_TAG` / `BLOCKED_HTTP_FORBIDDEN` / `BLOCKED_HTTP_451` / `BLOCKED_LOGIN_WALL` / `BLOCKED_ANTI_BOT_CHALLENGE`: 자동 일시중지 상태를 확인하고, 미중지 상태라면 즉시 `PATCH /v1/targets/{platformCode}` (`{ "enabled": false, "reason": "..." }`)로 스케줄을 비활성화한 뒤 사업·법무 담당자에게 통보한다. 추후 공식 해제 확인 시에만 `clearAutoPause: true`, `enabled: true`로 재개한다(`host_runtime_states` 차단 카운터·윈도 동시 초기화).

### 3.3 마크업 드리프트 (`v1 -> v2`) 격리 · 선언형 패치 승격 · `bypass_http_cache` 백필 (`CrawlForgeMarkupDriftQuarantine`)
1. `GET /v1/failures/quarantined?platformCode=<p>&unresolvedOnly=true`에서 `DEGRADED_DRIFT` 실행의 격리 레코드와 `bundleId`를 조회한다.
2. `GET /v1/failures/repro-bundles/{bundleId}`로 허용 헤더·PII 정제된 실패 번들을 내려받아 변경된 HTML 구조와 `violationCodes`를 확인한다.
3. 변경된 CSS 매핑을 반영한 후보 `SelectorProfileRulesDto`와 신규 `candidateProfileVersion`을 작성한다(개발자 또는 오프라인 에이전트 활용).
4. `POST /v1/profiles/{platformCode}/verify-repair` (`promoteOnPass: false` 선검증 -> `true` 승격, 필요 시 `addBundleToGoldenFixtures: true`)를 호출해 실패 번들 복구 100% + `golden_fixtures` 전체 회귀 0건을 확인한 뒤 원자적 승격한다.
5. `POST /v1/runs/backfill` (`bypassHttpCache: true`, `resolveQuarantinedRunId` 지정)을 호출해 `304 Not Modified` 방해 없이 해당 `snapshotBucket`을 멱등 재수집(단일 비행 권고 잠금 보호, `source_job_id` 조인으로 순위 `keyword` 보존)하고 `GET /v1/failures/quarantined`의 `resolvedAtUtc` 기록(`quarantined_records.resolved_at_utc`) 및 정본 중복 `0`건을 확인한다.

### 3.4 `Playwright` 워커 OOM / Chromium 크래시 (`CrawlForgePlaywrightOomOrCrash`)
1. `Cloud Run Jobs` 실행 로그와 `crawl_forge_worker_oom_or_crash_15m` 지표에서 `OOMKilled`·타임아웃·좀비 리퍼 전환 여부를 확인한다.
2. 3단계 에스컬레이션 비율이 비정상 상승했는지 점검한다(1·2단계 선택자가 깨져 모든 페이지가 3단계로 몰린 경우 3.3절 절차로 우선 복구).
3. 코드 배포 없이 **`Cloud Run Job` `crawl-forge-worker`와 `crawl-forge-drainer` 양쪽 모두**의 환경 변수 `CRAWL_FORGE_BROWSER_RECYCLE_PAGES`를 기본 `200`에서 `50`으로 하향하고 `CRAWL_FORGE_PLAYWRIGHT_TIMEOUT_MS`와 메모리 한도를 점검한다. 독성 URL은 `attempt_count` 선점 원자 증가 규칙에 따라 `max_attempts` 도달 시 자동 `DEAD` 격리되고 `host_runtime_states.active_leases_jsonb`도 45초 내 자동 치유되므로 영구 교착이 차단된다.

### 3.5 `PostgreSQL 18` 동기화 스냅샷 일일 백업, 파티션 여유 점검 및 분기 복구 대사 훈련 (`CrawlForgeBackupStale` · `CrawlForgePartitionHeadroomLow`)
1. **일일 자동 백업 (`crawl-forge-backup`, `crawlforge_backup_role`, 마이그레이션·파티션 창과 비중첩 시각 실행)**:
   - ① `backup_runs (status='RUNNING')` 행을 삽입·커밋한다.
   - ② **세션 1** (`crawlforge_backup_a`/`_b`): `BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY; SELECT pg_export_snapshot();`을 실행해 `<snapshot_id>`를 확보하고, 17개 표준(logged) 테이블 및 전 파티션별 정확한 `COUNT(*)`와 숫자 기본 키 보유 테이블의 `MAX(<pk_col>)` (`id`/`job_id`/`dlq_id`/`backup_id`, 비숫자 PK는 `null`)을 `manifest.json`에 기록한 채 **세션 1을 열린 상태로 유지**한다.
   - ③ **세션 2** (동일 계정): `pg_dump --snapshot=<snapshot_id> --no-unlogged-table-data --no-comments --format=custom --compress=zstd --lock-wait-timeout=60000`을 실행한다(`backup_role`의 전 시퀀스 `USAGE, SELECT` 권한으로 `42501` 오류 `0`건, `--no-comments`로 `COMMENT ON SCHEMA public` 복원 오류 차단).
   - ④ `pg_dump`가 종료 코드 `0`으로 끝난 직후 세션 1을 커밋·종료하고, 덤프와 `manifest.json`을 보존 잠금된 전용 백업 버킷(`CRAWL_FORGE_BACKUP_BUCKET_URI`)에 업로드한 뒤 `backup_runs`를 `SUCCESS` (`dump_sha256`, `manifest_sha256`, `size_bytes`)로 갱신한다.
2. **파티션 여유 부족 대응 (`CrawlForgePartitionHeadroomLow`)**:
   - `Cloud Run Job` `crawl-forge-migrator`를 즉시 수동 실행해 `[현재월-1, 현재월+6]` 파티션과 자식 트리거를 생성하고 3개 테이블 모두 `crawl_forge_partition_future_months_remaining >= 6` 회복을 확인한다.
3. **분기 1회 복구 대사 훈련**:
   - 빈 임시 `PostgreSQL 18` (`C.UTF-8`) 인스턴스에 6종 역할군을 사전 생성하고 `CREATE DATABASE crawlforge_drill OWNER crawlforge_migrator TEMPLATE template0 ENCODING 'UTF8' LOCALE_PROVIDER = builtin BUILTIN_LOCALE = 'C.UTF-8'` 및 `ALTER SCHEMA public OWNER TO crawlforge_migrator`를 적용한 뒤 **`pg_restore -U crawlforge_migrator --exit-on-error --no-owner --no-privileges`**로 복원하고 권한 마이그레이션 스크립트를 재적용한다.
   - 아래 4대 대사 검증을 모두 통과해야 훈련 합격으로 기록한다:
     - ① **동기화 백업 매니페스트 100% 일치**: 복원 DB의 17개 표준 테이블·전 파티션별 `COUNT(*)`와 `MAX(<pk_col>)`이 `manifest.json`과 100% 일치(`UNLOGGED` 2개 테이블은 `--no-unlogged-table-data`로 빈 상태 정상 확인).
     - ② **가격·통화 불변식**: `product_snapshots` 중 `sale_price_minor <= 0 OR list_price_minor <= 0 OR sale_price_minor > list_price_minor OR currency_code NOT IN ('KRW','JPY','USD')` 건수 `= 0`.
     - ③ **활성 프로필 단일성**: `selector_profiles`에서 `is_active = TRUE`인 플랫폼당 행 수 `<= 1`.
     - ④ **부모 + 자식 파티션 불변 감사 트리거 실증**: 임시 트랜잭션에서 부모 `compliance_audit_logs` **및** 직접 자식 파티션 `compliance_audit_logs_YYYY_MM` 양쪽에 대해 `UPDATE`, `DELETE`, `TRUNCATE` 실행이 모두 `SQLSTATE 42501`로 거부됨을 확인.

### 3.6 비상 롤백 (`rollback.yml`, 목표: 승인 후 트래픽 전환 명령 `<= 20초` · 종단 간 `<= 3분`)
1. 장애 감지 시 `GitHub Actions` `rollback.yml` (`production-rollback` 수동 승인, `ci-rollback` WIF 신원)을 실행한다.
2. **실행 중 결함 워커·드레이너 즉시 중단**: 진행 중인 `Cloud Run Job` `crawl-forge-worker` 및 `crawl-forge-drainer` 실행을 `gcloud run jobs executions cancel`로 즉시 취소해 결함 이미지의 추가 외부 요청·오염 적재를 차단한다.
3. **`crawl-forge-api` 트래픽 복귀**: 직전 검증 리비전(`prev-stable`)으로 트래픽을 100% 원자 전환하고 `stable` 태그를 정렬한다(명령 실행 `<= 20초`).
4. **`Cloud Run Jobs` 6종 이미지 및 프로필 복귀**: `release-metadata` 버킷의 `releases/worker-prev-stable.json`에서 직전 `prevWorkerDigest` (`crawl-forge-worker@sha256:...`)를 조회하고 `gh attestation verify --signer-workflow`로 서명 증명을 재검증한 뒤 **`worker`, `drainer`, `migrator`, `housekeeper`, `backup`, `metrics-pusher` 6종 잡 이미지 전체**를 해당 직전 `@sha256` 다이제스트로 되돌린다. 스키마는 전방 호환(Expand-Contract)을 유지하며, 장애 원인이 신규 `SelectorProfile` 버전이면 `GET /v1/profiles/{platformCode}`로 직전 버전을 확인한 뒤 전용 제어 엔드포인트 **`POST /v1/profiles/{platformCode}/rollback`**으로 즉시 원자 재활성화한다.
