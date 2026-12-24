---
title: crawl-forge 통합 레퍼런스 허브
description: '봇 판독 표준(RFC 9309·Sitemap·X-Robots-Tag·llms.txt·TDMRep), HTTP·URI 규격, 보유 도서·법령, 오픈소스 미러, 실무 장애 사례집 통합 안내'
authors: [coralstay]
reviewers: [compliance-protocol-auditor, postgres-extraction-auditor, infra-sre-devsecops-auditor]
license: Apache-2.0
status: published
created_date: '2026-12-24'
reviewed_date: '2026-12-24'
published_date: '2026-12-24'
updated_date: '2026-12-24'
---

# `crawl-forge` 통합 레퍼런스 허브 (`references/`)

`crawl-forge`의 0~5단계 구현에서 추측이나 구식 관행에 의존하지 않도록 **공식 표준·문서 26건**, **로컬 오픈소스 미러 16종 및 상류 오픈소스 10종**, **`~/githubs/freeride` (`doctree`) 보유 도서·법령 19종**, **실무 장애·레퍼런스 사례 12건**을 단일 정본 매니페스트([manifest.json](manifest.json))로 관리한다.

---

## 1. 디렉터리 구성 (아스키아트)

```text
references/
|-- README.md                     # 통합 안내 및 재현 명령 (Git 추적)
|-- manifest.json                 # 공식 문서·도서·로컬 미러·상류 클론 단일 정본 (Git 추적)
|-- official-docs.md              # 공식 표준·문서 26건 정본 목차 (Git 추적)
|-- opensource.md                 # 로컬 미러 16종 + 상류 오픈소스 10종 목차 (Git 추적)
|-- case-studies.md               # 웹 크롤링·데이터 파이프라인 실무 장애 사례 12건 (Git 추적)
|-- sync_references.py            # Python 3.9+ 표준 라이브러리 동기화·검증 스크립트 (Git 추적)
|-- books/
|   |-- curated-book-list.md      # ~/githubs/freeride 도서·법령 19종 매핑표 (Git 추적)
|   `-- linked/                   # sync_references.py --links로 생성되는 도서 심볼릭 링크 (Git 제외)
|-- docs/                         # sync_references.py --docs로 생성되는 마크다운 스냅샷 (Git 제외)
`-- oss/                          # sync_references.py --links/--clone으로 생성 (Git 제외)
    |-- linked/                   # ~/githubs 로컬 미러 심볼릭 링크 16종 (추가 용량 0 MB)
    `-- cloned/                   # 상류 오픈소스 얕은 클론 10종 (--depth 1)
```

---

## 2. 재현 및 갱신 명령

```bash
# 1) 오프라인 환경: 로컬 doctree 도서(19종) 및 로컬 오픈소스 미러(16종) 심볼릭 링크 재현
python3 references/sync_references.py --links

# 1-a) CI 또는 외부 환경에서 경로 재지정 또는 누락 허용 실행
CRAWL_FORGE_DOCTREE_ROOT=/path/to/freeride python3 references/sync_references.py --links --allow-missing-local

# 2) 공식 표준·문서 26건 마크다운 스냅샷 동기화 (네트워크 필요, HTTPS·공인 IP 홉 검증)
python3 references/sync_references.py --docs

# 3) 상류 오픈소스 10종 얕은 클론 동기화 (네트워크 필요, 훅·file 프로토콜·심볼릭 링크 차단)
python3 references/sync_references.py --clone

# 4) 전체 동기화 (링크 + 공식 문서 + 상류 클론)
python3 references/sync_references.py --all
```
