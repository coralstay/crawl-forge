---
title: crawl-forge 구현 단계 실물 리스크 사전 예측 및 실측 대조 원장
description: '0단계 구현 착수 전 문서 감사만으로 확정할 수 없는 12개 런타임·네트워크·브라우저·DB·배치 실물 변수를 사전 동결 등록하고 0~5단계 실측 결과를 대조 기록하는 원장'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 구현 단계 실물 리스크 사전 예측 및 실측 대조 원장

- 상위 설계 정본: [DESIGN_SPEC.md](DESIGN_SPEC.md)
- 연계 정본: [API_CONTRACT.md](API_CONTRACT.md), [TEST_STRATEGY.md](TEST_STRATEGY.md), [CICD_STRATEGY.md](CICD_STRATEGY.md), [RUNBOOK.md](RUNBOOK.md)
- 에이전트 동시 갱신 규약: [AGENTS.md](../AGENTS.md)

---

## 1. 목적 및 불변 기록 규칙

- 본 문서는 0단계 코드 작성 이전에 **문서 감사만으로는 확정할 수 없는 12개 실물 기술 변수(`R-01`~`R-12`)를 동결 등록**해 둔 원장이다.
- **불변 규칙**:
  1. 0단계 착수 이후에는 `사전 예측` 원문을 사후에 수정하지 않는다(사후 편향 차단).
  2. 해당 단계 구현·실측 직후 `실측 결과`, `판정` (`대기` \| `적중` \| `부분적중` \| `미발생`), `근거 커밋 / 정본 갱신` 열을 사실과 수치 중심으로 기록한다.
  3. 예측에 없던 실물 장애가 발생하면 `U-01`부터 하단에 추가 기록한다.

---

## 2. 단계별 대조 요약표

| 단계 | 사전 등록 항목 | 대기 | 적중 | 부분적중 | 미발생 | 예측 외 신규(`U-*`) |
|---|---|---:|---:|---:|---:|---:|
| **0~1단계** (순수 규약 코어 · 파서 · 한국어 SimHash) | `R-01`, `R-02`, `R-03` (3건) | 3 | 0 | 0 | 0 | 0 |
| **2단계** (`PostgreSQL 18` 파티션 · `UPSERT` · `SKIP LOCKED`) | `R-04`, `R-05` (2건) | 2 | 0 | 0 | 0 | 0 |
| **3단계** (`SSRF` IP 고정 TLS SNI · `Playwright` 프록시 · 백오프) | `R-06`, `R-07`, `R-08` (3건) | 3 | 0 | 0 | 0 | 0 |
| **4단계** (`FastAPI` · `OpenAPI 3.1` · AST 변이) | `R-09`, `R-10` (2건) | 2 | 0 | 0 | 0 | 0 |
| **5단계** (`Docker` · `Cloud Run` · 선택 `K8s/Argo` · `CI`) | `R-11`, `R-12` (2건) | 2 | 0 | 0 | 0 | 0 |
| **합계** | **12건** | **12** | **0** | **0** | **0** | **0** |

---

## 3. 사전 등록 실물 리스크 12건 (`R-01`~`R-12`)

| 번호 | 대상 단계 | 리스크 제목 및 사전 예측 (동결) | 검증 방법 및 사전 대응 가설 | 실측 / 판정 |
|---|---|---|---|---|
| `R-01` | 1단계 | **`RFC 9309` `O(N + M)` 선형 와일드카드 매처와 퍼센트 인코딩 조합 엣지**: 비ASCII UTF-8 경로와 `%2A`/`%24` 리터럴 인코딩·중간 `$`가 섞일 때 경계 오판이 발생할 수 있다. | Google `robotstxt` 테스트 코퍼스 및 `Hypothesis` 속성 테스트 대조; 원시 `*`·말미 `$`를 퍼센트 정규화 전에 토큰화하고 비예약 문자만 디코딩. | `대기` |
| `R-02` | 1단계 | **스트리밍 Gzip `sitemap.xml` 다중 멤버 해제 중 `unconsumed_tail` 메모리 스파이크**: `50 MiB` 압축 폭탄 차단 시 `zlib.decompressobj`의 `max_length`·`unused_data` 루프 누락으로 메모리 급증이 생길 수 있다. | `100 MiB` 압축 0-바이트·다중 멤버 gzip 폭탄 + UTF-16 `<!DOCTYPE>` 픽스처 실측; `aiter_raw()` + `max_length=65536` 루프 + `defusedxml`/Expat DTD 금지. | `대기` |
| `R-03` | 1단계 | **짧은 한국어 커머스 리뷰에서 64비트 `SimHash` 충돌률 상승**: 10~20자 단문 리뷰("좋아요 잘 쓸게요")는 토큰 수가 적어 해밍 거리 `<= 3` 기준에서 거짓 중복 오탐이 발생할 수 있다. | 한국어 단문·장문 리뷰 픽스처 200건 정밀도·재현율 실측; 최소 토큰 수(예: 6토큰 미만은 `SHA-256` 지문만 사용) 분기 및 `simhash_64 BIGINT` + 4밴드 LSH 인덱스 검증. | `대기` |
| `R-04` | 2단계 | **`PostgreSQL 18` 월별 `snapshot_bucket` 파티션 경계 적재 및 과거 백필 누락**: 월말·월초 전환 또는 과거 백필 시 해당 월 파티션 미생성으로 `SQLSTATE 23514` 오류가 발생할 수 있다. | 월간 파티션 유지보수(`[현재-1, 현재+6]`) + 경계 월 교차 적재 + `CrawlForgePartitionHeadroomLow` 경보 통합 테스트; 백필 진입 전 대상 월 파티션 선행 보장. | `대기` |
| `R-05` | 2단계 | **`psycopg 3` 비동기 풀과 `SKIP LOCKED` 워커 `SIGKILL` 시 좀비 리스 경합**: 워커 강제 종료 직후 좀비 리퍼와 일반 선점 쿼리의 경합이나 만료 워커의 지연 쓰기가 발생할 수 있다. | 강제 중단 시뮬레이션 통합 테스트; 선점 시 `lease_token` 발급 + `attempt_count` 원자 증가, 모든 갱신에 `lease_token` 펜싱, 분리 좀비 리퍼로 `max_attempts` 초과 시 `DEAD` 격리. | `대기` |
| `R-06` | 3단계 | **`httpcore` 커스텀 비동기 DNS IP 고정 연결 시 HTTPS `TLS SNI` 및 인증서 호스트 검증 충돌**: 검증된 공인 IP 목록으로 소켓을 직접 연결할 때 `server_hostname` 전달 누락 또는 폴백 재조회가 발생할 수 있다. | 로컬 자체 서명 TLS 모의 서버 대상 커스텀 `AsyncNetworkBackend` 통합 테스트; `loop.getaddrinfo` 5초 타임아웃 후 검증 IP 목록만 순회하며 `start_tls(server_hostname=original_host)` 고정. | `대기` |
| `R-07` | 3단계 | **`Playwright` Chromium 로컬 SSRF 포워드 프록시 지연 및 장시간 배치 메모리 누적**: Apple Silicon 로컬 컨테이너와 `ubuntu-24.04` CI·Cloud Run 간 Chromium 프로세스 메모리·소켓 회수 패턴이 다를 수 있다. | 50연속 동적 페이지 렌더링 테스트 중 RSS 메모리·잔류 프로세스 수·프록시 차단 실측; `tini` `PID 1` + `--disable-dev-shm-usage` + `CRAWL_FORGE_BROWSER_RECYCLE_PAGES` 재기동 + `finally` 강제 종료. | `대기` |
| `R-08` | 3단계 | **`PostgreSQL UNLOGGED` 호스트 서킷 상태와 `Retry-After` HTTP-Date 시계 편차**: 대상 서버 시계와 워커 시계가 어긋나면 대기 시간이 음수 또는 과도하게 계산되고 `UNLOGGED` 재기동 시 상태가 초기화될 수 있다. | 과거/미래 1시간 오프셋 `Retry-After` 단위 테스트; `[0, 60]`초 클램핑·`Full Jitter` 폴백 + 영속 컴플라이언스 차단은 로그드 `origin_policies`/`crawl_targets` 동시 기록. | `대기` |
| `R-09` | 4단계 | **FastAPI `RequestSizeLimitMiddleware`의 `Transfer-Encoding: chunked` 우회**: `Content-Length` 헤더만 검사하면 청크 스트리밍 요청이 본문 크기 상한을 우회할 수 있다. | 청크 전송 초대형 본문 슬라이스 테스트; `ProblemDetailsExceptionMiddleware` 안쪽에서 ASGI `receive` 누적 수신 바이트를 실시간 카운트해 상한 초과 즉시 `413 RFC 9457` 반환. | `대기` |
| `R-10` | 4단계 | **AST 변이 감사기 실행 시간 증가 및 등가 변이(Equivalent Mutant) 노이즈**: 모듈이 커지면 순차 변이 실행이 `PR` 시간 예산을 초과할 수 있다. | 주간 전용 워크플로(`benchmark-and-mutation.yml`) 분리 및 핵심 5모듈 한정·병렬 워커 실행으로 5분 이내 제한. | `대기` |
| `R-11` | 5단계 | **선택 자가 호스팅 `Argo Workflows` `CronWorkflow` CRD의 오프라인 `kubeconform` 검증 실패**: 표준 `Kubernetes` 스키마만으로는 `argoproj.io/v1alpha1` 검증 시 알 수 없는 종류 오류가 발생한다. | `deploy/schemas/`에 고정 버전 Argo CRD JSON 스키마를 벤더링하고 CI Gate 4에서 `-schema-location`으로 오프라인 검증. | `대기` |
| `R-12` | 5단계 | **`Python 3.14` 환경에서 `playwright`·`psycopg[binary]` 휠 호환성 지연**: 최신 마이너 버전에서 일부 C 확장 바이너리 휠 미제공 시 소스 컴파일 오류가 날 수 있다. | 0단계 `uv lock --frozen` 및 `ubuntu-24.04`/`darwin-arm64` 빌드 검증; 미지원 휠 발견 시 `requires-python`을 검증된 `3.13`/`3.14` 매트릭스로 즉시 조정. | `대기` |
