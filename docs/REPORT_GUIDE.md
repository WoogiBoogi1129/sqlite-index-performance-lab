# 연구 보고서 작성 가이드

이 문서는 완성 보고서가 아니라, 직접 실행한 결과를 기록하기 위한 틀입니다. 결과 수치는 `python run_all.py ...` 또는 웹/API 실행 결과에서 직접 옮겨 적습니다.

## 1. 실험 조건

- 실행 날짜:
- 운영체제:
- CPU 또는 컴퓨터 환경:
- Python 버전:
- SQLite 버전:
- seed:
- 데이터 행 수:
- warmup 횟수:
- 조회 반복 횟수:
- 삽입 배치 수:
- 배치당 삽입 행 수:
- 실행 명령:

## 2. 인덱스 구성

| 전략 | 인덱스 구성 | 예상 효과 |
| --- | --- | --- |
| `no_index` | 보조 인덱스 없음 | 기준 전략 |
| `single_index` | `idx_questions_author(author_id)` | 작성자 검색처럼 높은 선택도 조건에 유리할 수 있음 |
| `composite_index` | `idx_questions_subject_created(subject, created_at)` | 과목+날짜 범위, 최근 과목 질문 쿼리에 유리할 수 있음 |
| `over_indexed` | 여러 단일/복합 인덱스 | 일부 조회는 빨라질 수 있으나 삽입과 저장공간 비용 증가 예상 |

## 3. 규모별 결과 표

| 행 수 | 쿼리 | 전략 | Median | P95 | Speedup | 실행 계획 | 사용 인덱스 | 결과 행 수 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |  |  |

Speedup은 같은 행 수·같은 쿼리의 `no_index` 중앙값을 기준으로 계산합니다.

```text
speedup = no_index_median_ms / strategy_median_ms
```

## 4. 삽입 비용 표

| 전략 | 삽입 총시간 | 평균 | 중앙값 | P95 | 최소 | 최대 | 배치 수 | DB 크기 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `no_index` |  |  |  |  |  |  |  |  |
| `single_index` |  |  |  |  |  |  |  |  |
| `composite_index` |  |  |  |  |  |  |  |  |
| `over_indexed` |  |  |  |  |  |  |  |  |

## 5. 실행 계획 기록

CLI와 웹의 `Plan`에는 다음과 같은 요약이 표시됩니다.

```text
SCAN
SEARCH using idx_questions_author
SEARCH using idx_questions_subject_created
SEARCH using idx_questions_created
SCAN with temp B-tree
```

원본 실행 계획은 웹 표의 펼침 영역 또는 API 응답의 `query_plan_raw`에서 확인합니다.

## 6. 보고서 해석 질문

- 데이터가 증가할수록 속도 향상 배수는 어떻게 변했는가?
- 높은 선택도 조건과 낮은 선택도 조건은 어떻게 달랐는가?
- 복합 인덱스가 효과적인 쿼리는 무엇이었는가?
- `SEARCH`가 나왔지만 실제 시간이 줄지 않은 사례가 있었는가?
- 인덱스 개수 증가가 삽입 시간과 저장공간에 어떤 영향을 주었는가?
- 예상과 다른 결과가 나온 원인은 무엇이라고 판단하는가?

## 7. 한계

- 이 실험은 warm-cache 중심 실험이다.
- CPU, OS, SQLite 버전에 따라 절대 시간이 달라질 수 있다.
- 가상 데이터는 실제 서비스 데이터와 분포가 다르다.
- 짧은 벤치마크는 운영체제 스케줄링과 캐시의 영향을 받을 수 있다.
- `PRAGMA page_count × page_size`는 SQLite의 논리적 페이지 크기이며 WAL·SHM을 포함한 실제 디스크 사용량과 다를 수 있다.
- 결과는 한 번의 절대값보다 동일 환경에서의 상대 비교를 중심으로 해석해야 한다.

## 8. 공식 참고자료

- https://sqlite.org/queryplanner.html
- https://www.sqlite.org/eqp.html
- https://sqlite.org/optoverview.html
