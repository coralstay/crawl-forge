---
title: crawl-forge 오픈소스 로컬 미러 및 상류 참조 목차
description: '로컬 ~/githubs 심볼릭 링크 미러 16종과 상류 크롤링·백엔드 오픈소스 10종의 역할·경로 정본 목차'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 오픈소스 로컬 미러 및 상류 참조 목차 (26종)

`python3 references/sync_references.py --links`로 로컬 미러 16종을 추가 디스크 용량 `0 MB`로 연결하고, 필요 시 `--clone`으로 상류 오픈소스 10종을 `references/oss/cloned/`에 얕은 복제한다.

---

## 1. 로컬 오픈소스 심볼릭 링크 미러 (`references/oss/linked/`, 16종)

| 이름 | 로컬 정본 경로 | 설계·검증 참조 역할 |
|---|---|---|
| `cpython` | `~/githubs/freeride/.opensource/cpython` | `asyncio`, `urllib.parse`, `html.parser`, `xml.etree.ElementTree`, `robotparser` 한계 대조 |
| `postgres` | `~/githubs/freeride/.opensource/postgres` | `INSERT ... ON CONFLICT` 교착 방지, `SKIP LOCKED`, 월별 `RANGE` 파티셔닝 원전 |
| `sqlite` | `~/githubs/freeride/.opensource/sqlite` | 로컬 무설치 보조 저장소 `WAL` 모드·`UPSERT` 동작 원전 |
| `prometheus` | `~/githubs/freeride/.opensource/prometheus` | 크롤러 지표 노출 형식 및 `PromQL` 경보 규칙 검증 |
| `opentelemetry-specification` | `~/githubs/freeride/.opensource/opentelemetry-specification` | 수집 워커·HTTP 클라이언트 분산 추적 시맨틱 컨벤션 |
| `kubernetes-website` | `~/githubs/freeride/.opensource/kubernetes-website` | `CronJob`, `Deployment`, `NetworkPolicy`, 비루트 `SecurityContext` 원전 |
| `docker-docs` | `~/githubs/freeride/.opensource/docker-docs` | 멀티스테이지 비루트 컨테이너 및 `/dev/shm` 크기 설정 원전 |
| `Backlog.md` | `~/githubs/opensource/in-use/Backlog.md` | 티켓 1장 = 브랜치 1개 작업 추적 규율 |
| `ruff` | `~/githubs/opensource/in-use/ruff` | Python 정적 분석·보안(`S`)·순환 복잡도(`C901`) 게이트 |
| `gitleaks` | `~/githubs/opensource/in-use/gitleaks` | 비밀 키·쿠키·인증 토큰 커밋 유출 차단 |
| `trivy` | `~/githubs/opensource/in-use/trivy` | 컨테이너 이미지·IaC 취약점 감사 및 `CycloneDX SBOM` 생성 |
| `kubeconform` | `~/githubs/opensource/in-use/kubeconform` | `Kubernetes` 매니페스트 오프라인 엄격 스키마 검증 |
| `sqlfluff` | `~/githubs/opensource/in-use/sqlfluff` | `PostgreSQL 18` 마이그레이션 SQL 구문·스타일 검사 |
| `actionlint` | `~/githubs/opensource/in-use/actionlint` | `GitHub Actions` 워크플로 정적 검사 |
| `terraform` | `~/githubs/opensource/in-use/terraform` | 클라우드 인프라 선언 및 오프라인 테스트 |
| `checkov` | `~/githubs/opensource/in-use/checkov` | `Dockerfile`·`Kubernetes`·`Terraform` 보안 정책 정적 검사 |

---

## 2. 상류 크롤링 · 백엔드 오픈소스 참조 (`references/oss/cloned/`, 10종)

| 이름 | 상류 저장소 URL | 설계·원리 대조 역할 |
|---|---|---|
| `robotstxt` (Google) | https://github.com/google/robotstxt.git | Google 공식 `RFC 9309` C++ 참조 구현 및 엣지 테스트 코퍼스 대조 |
| `protego` (Scrapy) | https://github.com/scrapy/protego.git | Python `RFC 9309` 순수 파서 구현 패턴 및 정규식 ReDoS 회피 비교 |
| `httpx` | https://github.com/encode/httpx.git | `AsyncClient`, `Limits`, 리다이렉트 훅(SSRF 홉별 검증), `ASGITransport` |
| `playwright-python` | https://github.com/microsoft/playwright-python.git | `BrowserContext` 격리, `route` 리소스 차단, 프로세스 누수 방지 |
| `fastapi` | https://github.com/fastapi/fastapi.git | `OpenAPI 3.1` 생성, `Depends`, 예외 핸들러, 미들웨어 순서 |
| `pydantic` | https://github.com/pydantic/pydantic.git | 엄격 모델 검증, `TypeAdapter`, 직렬화 성능 |
| `psycopg` | https://github.com/psycopg/psycopg.git | `psycopg 3` 비동기 풀, 파이프라인 모드, `COPY` 대량 적재 |
| `argo-workflows` | https://github.com/argoproj/argo-workflows.git | `CronWorkflow`, `DAG`, `podGC`, 재시도 전략 스키마 원전 |
| `selectolax` | https://github.com/rushter/selectolax.git | 대규모 정적 HTML 고속 파싱(Lexbor/Modest) 벤치마크 비교 대상 |
| `prometheus-client-python` | https://github.com/prometheus/client_python.git | 멀티프로세스 지표 집계 및 노출 규격 |
