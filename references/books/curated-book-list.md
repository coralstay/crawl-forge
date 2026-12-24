---
title: crawl-forge 보유 도서 및 법령 선별 목록
description: '~/githubs/freeride (doctree) 소장 도서·대한민국 법령 중 웹 크롤링 규약·분산 저장·API·보안·테스트에 직결되는 19종 선별 매핑'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 보유 도서 및 법령 선별 목록 (19종)

`~/githubs/freeride` (`doctree`) 소장 자료 중 `crawl-forge`의 0~5단계 설계·구현·검증에 직결되는 도서 15권과 법령 4종을 선별했다. `python3 references/sync_references.py --links` 실행 시 `references/books/linked/` 아래에 심볼릭 링크가 생성된다.

---

## 1. 기술 도서 (15권)

| 번호 | 트랙 | 도서 디렉터리 (`~/githubs/freeride/...`) | 핵심 반영 영역 및 적용 단계 |
|---|---|---|---|
| B-01 | `networking` | `networking/contents/HTTP-완벽-가이드` | `User-Agent`, `ETag`/`304`, `Retry-After`, 리다이렉트·연결 풀 (1~2단계) |
| B-02 | `handcrafted-python` | `handcrafted-python/contents/An-Introduction-to-Information-Retrieval` | Ch. 19~20 URL Frontier, 예의 정책, URL 정규화, `SimHash` 중복 탐지 (1~2단계) |
| B-03 | `handcrafted-python` | `handcrafted-python/contents/flunt-python` | `asyncio` 동시성 제어, `Protocol` 포트 분리, 불변 `dataclass` (1~2단계) |
| B-04 | `handcrafted-python` | `handcrafted-python/contents/LLM을-활용한-실전-AI-애플리케이션-개발` | 구조화 계약 출력, 평상시 결정론 + 예외 시점 제한적 에이전트 결합 (3단계) |
| B-05 | `software-architecture` | `software-architecture/contents/데이터-중심-어플리케이션-설계` | 멱등 쓰기, 실패 격리 대기열(Dead Letter Queue), 스키마 진화 (1~3단계) |
| B-06 | `software-architecture` | `software-architecture/contents/모던-API-아키텍처-설계-전략` | `OpenAPI 3.1`, `RFC 9457`, 키셋 페이지네이션, 속도 제한 (3단계) |
| B-07 | `software-architecture` | `software-architecture/contents/웹-개발자를-위한-대규모-서비스를-지탱하는-기술` | 캐시 적중률, 대량 수집 시 디스크·인덱스 국소성 설계 (4단계) |
| B-08 | `databases` | `databases/contents/SQL-안티패턴` | 복합 유니크 제약, 스키마 무결성, 반정규화 남용 방지 (1단계) |
| B-09 | `databases` | `databases/contents/친절한-SQL-튜닝` | 시계열 조회 복합 인덱스 순서, 키셋 페이징, 정렬 제거 (1·4단계) |
| B-10 | `coding-style-refactoring-principles` | `coding-style-refactoring-principles/contents/만들면서-배우는-클린아키텍처` | `Functional Core, Imperative Shell` 계층 방향 강제 (0~1단계) |
| B-11 | `coding-style-refactoring-principles` | `coding-style-refactoring-principles/contents/유닛-테스팅-단위-테스트` | 고전파 실물 `PostgreSQL` 통합 중심 5계층 테스트 전략 (0~4단계) |
| B-12 | `coding-style-refactoring-principles` | `coding-style-refactoring-principles/contents/도메인-주도-개발-시작하기` | 값 객체 불변식, 도메인 검증 경계 분리 (1단계) |
| B-13 | `cloud-devops` | `cloud-devops/contents/Building-Secuire-And-Reliable-System` | SSRF 방어, 최소 권한, 장애 복구·격리 설계 (2·5단계) |
| B-14 | `cloud-devops` | `cloud-devops/contents/프로메테우스-오픈소스-모니터링-시스템` | 수집 성공률·`429`·격리 건수 지표 및 `PromQL` 경보 (4~5단계) |
| B-15 | `cloud-devops` | `cloud-devops/contents/The-Kubernetes-book-2023-Edition` | 비루트 `CronJob`, `NetworkPolicy`, 자원 요청·한도 설계 (5단계) |

---

## 2. 대한민국 법령 컴플라이언스 참조 (4종)

> 본 목록은 기술적 안전장치(사전 배제 준수, 접근 제한 비우회, 개인정보 배제)를 설계하기 위한 공학적 참조 경계이며 법률 자문이 아니다. 실제 상용 대상 수집 전에는 반드시 해당 사이트 이용약관 검토와 법률 자문을 선행해야 한다.

| 번호 | 법령 디렉터리 (`~/githubs/freeride/law/contents/...`) | 크롤러 설계상 기술적 경계 |
|---|---|---|
| L-01 | `law/contents/저작권법` | 저작물 원문·이미지 무단 복제 및 데이터베이스 제작자 권리 침해 금지; 사실 메타데이터 중심 및 `W3C TDMRep` 유보 준수 |
| L-02 | `law/contents/상법` | 상거래 가격·상품 공시 데이터 처리 시 거래 질서·계약 약관 준수 경계 |
| L-03 | `law/contents/형법` | 업무방해(과도한 요청으로 인한 대상 서버 장애 유발) 예방을 위한 호스트별 예의 지연·동시성 상한·`HTTP 429` 감속 강제 |
| L-04 | `law/contents/민법` | 이용약관·불법행위 책임 경계 인식 및 모든 자동화 검증의 로컬 모의 커머스 서버 격리 원칙 |

*(참고: 정보통신망법·개인정보 보호법·약관규제법·부정경쟁방지법 데이터 부정사용 조항은 국가법령정보센터 최신 조문 기준으로 `DESIGN_SPEC.md` 1.4절 및 3.6절 적용 경계에 별도 명시한다.)*
