---
title: crawl-forge 저장소 개요
description: 'RFC 9309·Sitemap·X-Robots-Tag·llms.txt·W3C TDMRep 준수 커머스 데이터 수집·정제·실패 스냅샷 복구 백엔드 설계 정본 저장소'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` (`coralstay/crawl-forge`)

- **저장소 상태**: **코드 구현 전 설계 정본 확정 (`GO` · 애플리케이션 코드 `0`줄, v7 최종판)** — 7회전 3인 독립 신규 무문맥(Cold-Read) 적대적 교차 검증 **3/3 만장일치 `GO`** (`Critical 0`, `High 0`; 1~7차 누적 215건 검증·잔여 Medium/Low 보강까지 반영 완료)
- **저장소 담당 에이전트**: `antigravity`
- **핵심 기술 스택**: `Python 3.14` (`asyncio` · `httpx` · `Pydantic v2` · `FastAPI` · `Playwright`), `PostgreSQL 18` (`C.UTF-8` · `psycopg 3` · `ON CONFLICT UPSERT` · `SKIP LOCKED` · `UNLOGGED` 조율 테이블), `SQLite 3 WAL` (로컬 무설치 단위 보조), `Docker` (`tini`), `Google Cloud Run` (`Service` + `6`종 `Jobs`, Direct VPC Egress) + `Cloud Scheduler` `6`종 (`sa-scheduler`) + `Cloud SQL PostgreSQL 18` (Private IP · `ssl_mode="ENCRYPTED_ONLY"` · `sslmode=verify-ca`, 월 `$15.50~$29.50` / 상한 `$35`) + `Cloud Monitoring` (GMP `last_over_time` PromQL 경보), 선택 자가 호스팅 `Kubernetes` · `Argo Workflows` 참조 프로필, `GitHub Actions`, `Backlog.md`
- **로컬 개발 환경**: Apple Silicon (`arm64`), `macOS`, `Python 3.14` (`uv`), `PostgreSQL 18` (`Podman` / `Docker`)

---

## 1. 문서 및 레퍼런스 정본

| 구분 | 경로 | 내용 |
|---|---|---|
| AI 에이전트 작업·동시 갱신 규약 | [AGENTS.md](AGENTS.md) | AI 코딩 에이전트 참조 우선순위, 컴플라이언스 비우회 원칙, 코드 작성 시 정본 문서 즉시 동시 갱신(`Doc-as-Code`) 소유권 매핑표 및 `PR` 체크리스트 |
| 최종 설계 명세서 (v7 · `GO`) | [docs/DESIGN_SPEC.md](docs/DESIGN_SPEC.md) | 정본 GCP 서버리스 아키텍처(아스키아트), 개체-관계 다이어그램(`ERD`), 봇 판독 문서 5종 게이트(`RFC 9309`·`Sitemap`·`X-Robots-Tag`·`llms.txt`·`TDMRep §6.1/§6.7`), `httpx`+`Playwright` 27-CIDR·IDNA 후 비정규 IPv4·팝업/`Worker`/교차 오리진 OOPIF/WebSocket/WebRTC/QUIC·CDP `3xx`·`header_values` 루프 배리어 방어, 3단계 추출, 19개 물리 테이블·34개 보조 인덱스·6종 역할 권한 매트릭스·`worker`/`drainer` `40000003` 상호 배제 및 OOM 고아 회수·역할별 3분할 오류 코드(`21`/`10`/`15`종), 11종 비밀(Server CA 볼륨 포함)·연결 예산(`<=24/40` 평시, `<=29/40` 카나리)·`$35/월` 항목별 비용 표 |
| 사내 조회·운영 제어 API 계약 | [docs/API_CONTRACT.md](docs/API_CONTRACT.md) | `OpenAPI 3.1` 조회 11종·제어 5종 엔드포인트, 3종 자격 분리(`X-Api-Key`·`X-Health-Probe-Key`·`X-Metrics-Token`), 미들웨어 순서·청크 본문 상한, 계층별 속도 제한, 파티션 프루닝 키셋 페이징, `lock_token` 2단계 `Idempotency-Key`, `camelCase` DTO 스키마 14종, `RFC 9457` 오류 15종 |
| 5계층 테스트 전략 정본 | [docs/TEST_STRATEGY.md](docs/TEST_STRATEGY.md) | 고전파 실물 `PostgreSQL 18` 8워커 병렬 `UPSERT`·`SKIP LOCKED`/`lease_token`/하트비트·`drainer` 고아 회수·부모/자식 파티션 불변 트리거·비슈퍼유저 `_a`/`_b` 검증, 로컬 모의 커머스 서버 **16대 시나리오**, `Playwright` 인증 프록시·팝업/`Worker`/OOPIF/WebSocket/WebRTC·CDP `3xx`·다중 헤더 재검사, AST 피트니스·변이 사멸률 `>= 80%` |
| `CI`/`CD`·관측성·운영 전략 | [docs/CICD_STRATEGY.md](docs/CICD_STRATEGY.md) | `PR` 필수 게이트 6종, 공유 `WIF OIDC` 복합 CEL `attribute.workflow_env`+4종 단일 `principalSet` 스코핑, 40자 Action SHA 고정, `SLSA v1.0` 증명·`Cloud Run` 6종 잡(`tini` `ENTRYPOINT`) 카나리·롤백·리소스별 Terraform `ignore_changes`, 5레이블 GMP `last_over_time`+필수 `0` 방출 `PromQL` 8종 경보, `Backlog.md` 서명 커밋 규율 |
| 운영 절차서 (`Runbook`) | [docs/RUNBOOK.md](docs/RUNBOOK.md) | 4단계 순차 부트스트랩(7종 런타임·스케줄러 SA, Server CA 볼륨, 비슈퍼유저 `_a`/`_b` SQL 롤 분리), 11종 비밀 무중단 회전(VPC 내부 `migrator --rotate-role` + `gcloud sql users set-password` + Server CA 이중 PEM), 감사 API 기반 6대 장애 대응 절차, `pg_export_snapshot()` 동기화 백업 복구 대사 훈련, 비상 롤백 |
| 적대적 교차 검증 리포트 (`GO`) | [docs/CROSS_VERIFICATION_REPORT.md](docs/CROSS_VERIFICATION_REPORT.md) | 3인 전문 에이전트 7회전 적대적 교차 검증 **3/3 만장일치 `GO`** (`Critical 0`, `High 0`) 확정 및 1~7차 누적 215건 해소 원장 |
| 구현 실물 리스크 원장 | [docs/IMPLEMENTATION_RISK_REGISTER.md](docs/IMPLEMENTATION_RISK_REGISTER.md) | 0단계 착수 전 사전 동결 등록한 12개 실물 기술 변수(`R-01`~`R-12`)와 0~5단계 실측 적중·신규 발견(`U-*`) 대조 원장 |
| 라이선스 정본 | [LICENSE](LICENSE) | `Apache-2.0` 라이선스 정본 |
| 기술 스택 추적 허브 | [docs/tech-stack/README.md](docs/tech-stack/README.md) | 설계 기준 10종 기술 스택·공식 문서·오픈소스 고정 참조 추적 지도 |
| 통합 레퍼런스 허브 | [references/README.md](references/README.md) | 공식 표준·문서(26건), 로컬 오픈소스 미러(16종)·상류 오픈소스(10종), `doctree` 도서·법령(19종), 실무 장애 사례(12건) 구성 및 동기화 안내 |
| 공식 표준·문서 목차 | [references/official-docs.md](references/official-docs.md) | `RFC 9309`·`Sitemap`·`X-Robots-Tag`·`llms.txt`·`W3C TDMRep`·`RFC 9110/9111/6585/3986/9457`·`schema.org`·`Python`/`Playwright`/`FastAPI`/`PostgreSQL 18`/`Argo` 26건 정본 주소 |
| 오픈소스 목차 | [references/opensource.md](references/opensource.md) | 로컬 심볼릭 링크 미러 16종 및 상류 크롤링·백엔드 오픈소스 10종 목차 |
| 도서·법령 선별 목록 | [references/books/curated-book-list.md](references/books/curated-book-list.md) | `~/githubs/freeride` (`doctree`) 선별 도서·법령 19종 단계별 매핑 및 심볼릭 링크 안내 |
| 실무 장애·레퍼런스 사례집 | [references/case-studies.md](references/case-studies.md) | `RFC 9309`·예의 크롤링·`Playwright` 메모리 누수·무음 DOM 드리프트·`429` 재시도 폭풍·`PostgreSQL UPSERT` 교착·`SSRF`·`XXE`·법령 경계 12건 대조표 |

---

## 2. 로컬 레퍼런스 심볼릭 링크 재현

```bash
# 로컬 doctree 도서(19종) 및 로컬 오픈소스 미러(16종) 심볼릭 링크 재생성·검증 (Python 3.9+)
python3 references/sync_references.py --links

# 필요 시 공식 표준·문서 마크다운 스냅샷 및 상류 오픈소스 얕은 클론까지 전체 동기화
python3 references/sync_references.py --all
```
