# SQLite Index Performance Lab

SQLite 데이터베이스에서 단일 인덱스, 복합 인덱스, 과도한 인덱스 구성이 조회 시간, 삽입 시간, 저장공간, 실행 계획에 어떤 차이를 만드는지 비교하는 실습형 탐구 프로젝트입니다.

탐구 주제는 “SQLite 데이터베이스의 단일·복합 인덱스 구성에 따른 조회 및 삽입 성능 비교와 실행 계획 분석”입니다.

## 설치와 웹 실행

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

브라우저에서 다음 주소를 엽니다.

```text
http://127.0.0.1:8000/lab
```

## CLI 실행

빠른 실험:

```bash
python run_all.py --fast --cleanup
```

행 수를 직접 지정한 실험:

```bash
python run_all.py --rows 1000 --repeats 2 --warmups 1 --insert-count 1000 --cleanup
```

데이터 규모별 비교:

```bash
python run_all.py --scale-study --cleanup
python run_all.py --scale-study --scale-rows 10000 50000 100000 --cleanup
```

`--cleanup`을 붙이면 현재 실행에서 만든 `.runtime/` 임시 DB를 삭제합니다. CSV, JSON, PNG 결과 파일은 자동 생성하지 않습니다.

## 측정 방식

조회 시간은 warmup 실행 뒤 반복 측정한 `Median`, `P95`, `Mean`, `Min`, `Max`로 요약합니다.

삽입 시간은 기본 10,000개 행을 2,000개씩 5개 배치로 나누어 측정합니다. 각 배치는 하나의 트랜잭션으로 삽입하며, 결과에는 `Insert Median`, `Insert P95`, 총시간, 평균, 최소, 최대, 배치 수, 실제 삽입 행 수가 포함됩니다. 기존 호환 필드인 `insert_ms`는 `insert_median_ms`와 같은 값입니다.

전략 측정 순서는 seed 기반으로 무작위화하지만, CLI/API/웹 출력은 항상 다음 표준 순서를 유지합니다.

```text
no_index
single_index
composite_index
over_indexed
```

## 인덱스 전략

| 전략 | 구성 |
| --- | --- |
| `no_index` | 보조 인덱스 없음. `INTEGER PRIMARY KEY` rowid는 유지 |
| `single_index` | `author_id` 단일 인덱스 |
| `composite_index` | `(subject, created_at)` 복합 인덱스 |
| `over_indexed` | `author_id`, `status`, `category`, `created_at`, `(subject, created_at)` 인덱스 |

## 실행 계획 확인

CLI와 웹 결과표의 `Plan`에는 단순한 `SCAN`/`SEARCH`뿐 아니라 실제 사용된 인덱스 이름이 함께 표시됩니다.

예:

```text
SCAN
SEARCH using idx_questions_author
SEARCH using idx_questions_subject_created
SCAN with temp B-tree
```

API 응답에는 `query_plan_raw`, `query_plan_summary`, `used_indexes`, `uses_temp_btree`, `uses_covering_index`가 유지됩니다.

## API

```text
GET  /
GET  /lab
GET  /health
GET  /strategies
GET  /queries
POST /benchmark
POST /benchmark/compare
POST /benchmark/scale
POST /explain
```

`POST /benchmark/scale`은 선택한 쿼리에 대해 10,000·50,000·100,000행 같은 여러 규모를 비교하고, 같은 행 수·같은 쿼리의 `no_index` 중앙값 대비 speedup을 계산합니다.

## 참고 문서

- https://sqlite.org/queryplanner.html
- https://www.sqlite.org/eqp.html
- https://sqlite.org/optoverview.html
