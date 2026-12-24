---
title: crawl-forge 기술 스택 — 03. 클라우드 서버리스 · 관측성 · 공급망 거버넌스 (설계 정본)
description: 'Google Cloud Run·Cloud SQL·Cloud Scheduler, Cloud Monitoring PromQL 경보, Docker(tini)·Kubernetes/Argo 참조 프로필, WIF OIDC·SLSA v1.0·Ruff 규율'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-24'
updated_date: '2026-12-24'
---
<!--
[왜] 03. 클라우드 서버리스 · 관측성 · 공급망 거버넌스 (설계 정본) 영역의 기술 근거·코드·공식 문서 참조를 고정한다.
[동작] docs/tech-stack/catalog.json에서 영역별 기술 카드를 렌더링한다.
[확인] python3 scripts/generate_tech_stack_docs.py --check 실행으로 1:1 일치를 검증한다.
[한계] 외부 문서 URL 도달 가능성은 오프라인 --check 범위 밖이다.
-->

# 03. 클라우드 서버리스 · 관측성 · 공급망 거버넌스 (설계 정본)

> 상위 허브: [crawl-forge 기술 스택 추적 허브](README.md) · 단일 정본: [`catalog.json`](catalog.json)

Google Cloud Run·Cloud SQL·Cloud Scheduler, Cloud Monitoring PromQL 경보, Docker(tini)·Kubernetes/Argo 참조 프로필, WIF OIDC·SLSA v1.0·Ruff 규율

---

## Google Cloud Run · Cloud SQL · Cloud Scheduler (`Cloud Run Service + 6 Jobs · Cloud SQL Private IP`)

- **분류**: 서버리스 인프라 (설계 기준)
- **역할**: Direct VPC Egress + Cloud SQL Private IP(sslmode=verify-ca)와 6종 스케줄러 잡 기반 월 $35 상한 서버리스 설계
- **공식 문서 루트**: [https://cloud.google.com/run/docs](https://cloud.google.com/run/docs)
- **소스 공개 경계**: `standard` (공식 표준·규격 또는 플랫폼 내장 — 공식 문서 참조)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/DESIGN_SPEC.md`](../../docs/DESIGN_SPEC.md) | GCP 서버리스 아키텍처·연결 예산(<=24/40)·월 $35 비용 한도 표 |
| [`docs/RUNBOOK.md`](../../docs/RUNBOOK.md) | 7종 서비스 계정·11종 비밀 무중단 회전 및 4단계 부트스트랩 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| Google Cloud Run Jobs & Direct VPC | [링크](https://cloud.google.com/run/docs/create-jobs) | 배치 워커·드리이너·마이그레이터를 유휴 비용 없는 Jobs로 분리 |

---

## Google Cloud Managed Service for Prometheus (PromQL) (`GMP · last_over_time · 8종 경보`)

- **분류**: 관측성 · 이상탐지 경보
- **역할**: 5레이블 카디널리티 상한과 last_over_time·필수 0 방출 PromQL 8종 경보 규칙 설계
- **공식 문서 루트**: [https://prometheus.io/docs/prometheus/latest/querying/basics/](https://prometheus.io/docs/prometheus/latest/querying/basics/)
- **오픈소스 · 표준 저장소**: [https://github.com/prometheus/prometheus](https://github.com/prometheus/prometheus) (`v3.2.1`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/CICD_STRATEGY.md`](../../docs/CICD_STRATEGY.md) | GMP last_over_time PromQL 8종 경보 및 관측성 전략 |
| [`docs/RUNBOOK.md`](../../docs/RUNBOOK.md) | 감사 API 및 지표 기반 6대 장애 대응 절차 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| Prometheus Querying (PromQL) | [링크](https://prometheus.io/docs/prometheus/latest/querying/basics/) | 서버리스 스케일-투-제로 환경에서 결측치 오경보를 줄이는 last_over_time 질의 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| prometheus/prometheus v3.2.1 태그 | [참조](https://github.com/prometheus/prometheus/releases/tag/v3.2.1) | PromQL 기준 릴리스 |

---

## Docker (tini) · Kubernetes · Argo Workflows (Reference Profile) (`tini ENTRYPOINT · Self-Hosted K8s/Argo Profile`)

- **분류**: 컨테이너 · 선택 오케스트레이션
- **역할**: 좀비 Chromium 프로세스 회수를 위한 tini ENTRYPOINT와 대규모 확장 시 선택 자가 호스팅 Kubernetes/Argo 참조 프로필 정의
- **공식 문서 루트**: [https://argo-workflows.readthedocs.io/en/stable/](https://argo-workflows.readthedocs.io/en/stable/)
- **오픈소스 · 표준 저장소**: [https://github.com/argoproj/argo-workflows](https://github.com/argoproj/argo-workflows) (`v3.6.2`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/CICD_STRATEGY.md`](../../docs/CICD_STRATEGY.md) | tini ENTRYPOINT 컨테이너 규격 및 카나리·롤백 전략 |
| [`docs/DESIGN_SPEC.md`](../../docs/DESIGN_SPEC.md) | 선택 자가 호스팅 Kubernetes·Argo Workflows 확장 경계 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| Argo Workflows Documentation | [링크](https://argo-workflows.readthedocs.io/en/stable/) | DAG 기반 대규모 분산 크롤링 파이프라인 확장 참조 아키텍처 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| argoproj/argo-workflows v3.6.2 태그 | [참조](https://github.com/argoproj/argo-workflows/releases/tag/v3.6.2) | 자가 호스팅 워크플로 참조 릴리스 |

---

## GitHub Actions · WIF OIDC · SLSA v1.0 · Ruff (`40-char SHA · SLSA v1.0 · Ruff`)

- **분류**: 공급망 보안 · 정적 규율
- **역할**: PR 필수 게이트 6종, 공유 WIF OIDC 복합 CEL 스코핑, SLSA v1.0 증명, Doc-as-Code 동시 갱신 규약 정의
- **공식 문서 루트**: [https://slsa.dev/spec/v1.0/](https://slsa.dev/spec/v1.0/)
- **오픈소스 · 표준 저장소**: [https://github.com/astral-sh/ruff](https://github.com/astral-sh/ruff) (`0.14.10`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/CICD_STRATEGY.md`](../../docs/CICD_STRATEGY.md) | PR 게이트 6종·WIF OIDC CEL·SLSA v1.0 공급망 설계 |
| [`ruff.toml`](../../ruff.toml) | 저장소 Ruff 린트 규칙 설정 |
| [`AGENTS.md`](../../AGENTS.md) | Doc-as-Code 동시 갱신 및 비우회 준수 규약 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| SLSA v1.0 Provenance | [링크](https://slsa.dev/spec/v1.0/) | 무키 OIDC 서명 기반 컨테이너 빌드 출처 증명 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| astral-sh/ruff 0.14.10 태그 | [참조](https://github.com/astral-sh/ruff/releases/tag/0.14.10) | Python 린터 기준 릴리스 |
