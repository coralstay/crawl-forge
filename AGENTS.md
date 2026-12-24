---
title: crawl-forge AI 코딩 에이전트 작업 및 문서 동시 갱신 규약
description: '추후 0~5단계 코드 작성 시 크롤링 컴플라이언스·데이터베이스·API·테스트·배포·운영 정본 문서를 같은 커밋·PR에서 즉시 반영하기 위한 에이전트 전용 지침'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` AI 에이전트 작업 및 문서 즉시 갱신 규약 (`AGENTS.md`)

이 파일은 `coralstay/crawl-forge` 저장소에서 작업하는 모든 AI 코딩 에이전트가 세션 시작 시 가장 먼저 읽고 준수해야 하는 단일 지침이다.

---

## 1. 기본 작업 원칙 및 참조 우선순위

1. **저장소 소유권 및 서명**: 이 저장소의 담당 에이전트는 `antigravity`이며, 모든 커밋은 `ai-antigravity` 키로 서명한다.
2. **디렉터리 이동 직후 1회 점검**: 저장소를 다른 로컬 경로로 복제·이동한 직후에는 아래 명령으로 도서 및 로컬 오픈소스 미러 심볼릭 링크를 재검증한다(CI·외부 환경은 `--allow-missing-local` 지원):
   ```bash
   python3 references/sync_references.py --links
   ```
3. **참고 자료 우선순위**: 웹 검색이나 모델 기억에 의존하기 전에 반드시 아래 순서로 로컬 정본을 먼저 읽는다.
   1. `docs/*.md` 정본 7종 ([DESIGN_SPEC.md](docs/DESIGN_SPEC.md), [API_CONTRACT.md](docs/API_CONTRACT.md), [TEST_STRATEGY.md](docs/TEST_STRATEGY.md), [CICD_STRATEGY.md](docs/CICD_STRATEGY.md), [RUNBOOK.md](docs/RUNBOOK.md), [CROSS_VERIFICATION_REPORT.md](docs/CROSS_VERIFICATION_REPORT.md), [IMPLEMENTATION_RISK_REGISTER.md](docs/IMPLEMENTATION_RISK_REGISTER.md))
   2. `references/` 통합 허브 ([references/README.md](references/README.md) — 공식 표준·문서 26건, 로컬 오픈소스 미러 16종, 상류 오픈소스 10종, `doctree` 도서·법령 19종, 실무 장애 사례 12건)
4. **절대 금지 사항 (컴플라이언스 및 보안 경계)**:
   - 실제 상용 커머스 사이트 대상 무단 수집·부하 테스트·CAPTCHA 자동 풀이·WAF/접근통제 우회·프록시 회전·TLS 지문 스푸핑 코드는 절대 작성하지 않는다. 모든 자동화 검증은 로컬 모의 커머스 서버(`crawl_forge.mock_commerce`, `CRAWL_FORGE_ENV=testing` + `CRAWL_FORGE_ALLOWED_TEST_HOSTS` 루프백 한정)에서만 수행한다.
   - `*.bak` 격리 파일은 어떤 도구로도 읽거나 검색·인용하지 않는다.
   - 모든 다이어그램은 순수 아스키아트(`+`, `-`, `|`, `v`, `>`, `<`, `|--`, `` `-- ``)만 사용한다(유니코드 박스 문자 및 Mermaid 금지).
   - 문서와 보고 본문에서 느낌표(`!`)와 과장된 수식어를 사용하지 않는다.

---

## 2. 코드 구현 시 정본 문서 즉시 동시 갱신 규약 (`Doc-as-Code`)

> **원칙**: 코드·스키마·계약·인프라·운영 절차가 바뀌면 **같은 티켓, 같은 브랜치, 같은 커밋/`PR`에서 아래 소유 정본 문서를 즉시 함께 갱신**한다. 문서를 나중 티켓으로 미루지 않는다.

### 2.1 변경 유형별 정본 문서 소유권 매핑

| 코드 · 설정 변경 유형 | 즉시 동시 갱신 대상 정본 문서 |
|---|---|
| 봇 규약(`RFC 9309`·`Sitemap`·`X-Robots-Tag`·`llms.txt`·`TDMRep`), `httpx`/`Playwright` 27-CIDR·IDNA 후 비정규 IPv4·팝업/`Worker`/교차 오리진 OOPIF/WebSocket/WebRTC/QUIC·CDP `3xx` 방어, 3단계 추출, 8종 불변식, 실패 번들 허용 헤더·선택자 비의존 PII 정제, `PostgreSQL 18` 19개 테이블·34개 보조 인덱스·6종 역할 권한 매트릭스·`drainer` 단일 비행 고아 회수·역할별 3분할 오류 코드(`21`/`10`/`15`종), 11종 비밀(Server CA 포함)·연결 예산·`$35/월` 비용 가드레일 | [docs/DESIGN_SPEC.md](docs/DESIGN_SPEC.md) |
| `FastAPI` 조회 11종·제어 5종 엔드포인트, 요청/응답 `camelCase` `DTO` 14종, 3종 자격 분리(`X-Api-Key`·`X-Health-Probe-Key`·`X-Metrics-Token`), 키셋 커서, `lock_token` 2단계 `Idempotency-Key`, 미들웨어 순서, 청크 본문 상한, 계층별 속도 제한, `RFC 9457` 오류 매핑 15종 | [docs/API_CONTRACT.md](docs/API_CONTRACT.md) |
| 5계층 테스트 전략, 로컬 모의 커머스 16대 시나리오, `Playwright` 인증 프록시·팝업/`Worker`/OOPIF/WebSocket/WebRTC·CDP `3xx`·PII·커버리지·AST 피트니스·AST 변이 기준 | [docs/TEST_STRATEGY.md](docs/TEST_STRATEGY.md) |
| `GitHub Actions` 6종 `PR` 게이트, 공유 `WIF OIDC` 복합 CEL `attribute.workflow_env`+4종 단일 `principalSet`, `deploy.yml`/`rollback.yml`/`drift-check.yml`, `Cloud Run` 6종 잡(`tini` `ENTRYPOINT`) 배포·리소스별 Terraform `ignore_changes`, 선택 `deploy/k8s-reference/` 검증, 5레이블 GMP `last_over_time`+`0` 방출 `PromQL` 8종 경보 | [docs/CICD_STRATEGY.md](docs/CICD_STRATEGY.md) |
| 4단계 순차 부트스트랩(7종 런타임·스케줄러 SA, Server CA 볼륨, 비슈퍼유저 `_a`/`_b` SQL 롤 분리), 11종 비밀 회전(VPC 내부 `migrator --rotate-role` + `gcloud sql users set-password` + Server CA 이중 PEM), 감사 API 기반 6대 장애 대응 절차, `pg_export_snapshot()` 동기화 백업 복구 대사 훈련, 비상 롤백 | [docs/RUNBOOK.md](docs/RUNBOOK.md) |
| 0~5단계 구현 중 사전 예측 실물 변수(`R-01`~`R-12`) 실측 판정 및 예상 외 장애(`U-*`) 발견 | [docs/IMPLEMENTATION_RISK_REGISTER.md](docs/IMPLEMENTATION_RISK_REGISTER.md) |
| 신규 Python 패키지·컨테이너 이미지·표준 문서·도구 도입 또는 참조 버전 변경 | [references/manifest.json](references/manifest.json), [references/official-docs.md](references/official-docs.md), [references/opensource.md](references/opensource.md) |
| 최상위 진입 구조·문서 목록 추가/삭제 | [README.md](README.md), [AGENTS.md](AGENTS.md) |

### 2.2 구현 `PR` 제출 전 에이전트 필수 체크리스트
1. **동시 갱신**: 스키마, 시그니처, API 계약, 환경 변수, 운영 명령 변경 시 같은 `Backlog.md` 티켓의 같은 `feature/*` 브랜치 커밋에서 위 소유 정본을 즉시 갱신한다.
2. **레퍼런스 동기화**: 새 라이브러리·표준을 추가하면 `references/manifest.json` 및 목차 마크다운을 함께 갱신하고 `python3 references/sync_references.py --links`로 심볼릭 링크를 검증한다.
3. **주석·언어 경계 준수**: 새로 작성하는 모든 소스·테스트 파일(`.py`, `.sql`, `.tf`)은 `source-header lint --strict` 형식(파일 머리 `YAML` 헤더 + `[왜] [동작] [확인] [한계]` 4절)을 따르며, 원격 부트스트랩 진입점 외 모든 실행 스크립트는 `Python 3.9+` 표준 라이브러리로 작성한다.
4. **티켓·커밋 규율**: `Backlog.md` 작은 단위당 티켓 1장 = 단기 `feature/*` 브랜치 -> `Conventional Commits 1.0.0` + `ai-antigravity` 서명 커밋 -> `PR` 6종 필수 게이트 통과 -> `Squash and merge`.
5. **문서 무결성 확인**: 문서를 수정한 커밋에서는 `source-header lint --strict` 통과(`status` 허용값 `draft` · `review`[`reviewers` 필수] · `published`[`reviewers`·`reviewed_date`·`published_date` 필수]), 상대 링크 유효성, 중복 `##` 절 번호 `0건`, 하드코딩 로컬 절대 경로 `0건`, 순수 아스키아트 외 다이어그램·격리 백업 참조 `0건`, 본문 느낌표 `0건`을 확인한다.
