# 코드 흐름 가이드

이 프로젝트의 실행 흐름은 다음 순서로 이어집니다.

가상 데이터 생성 → SQLite 저장 → 인덱스 생성 → `ANALYZE` → 쿼리 예열 → 반복 측정 → 통계 계산 → `EXPLAIN QUERY PLAN` → 터미널/API 출력

## 1. 가상 데이터 생성

`src/generate_data.py`의 `iter_questions()`가 같은 seed와 행 수에서 같은 데이터를 만듭니다. 500,000행에서도 메모리를 과하게 쓰지 않도록 generator와 batch 방식을 사용합니다.

## 2. SQLite 저장

`src/database.py`의 `create_database()`가 `.runtime/` 아래에 임시 DB를 만들고 `questions` 테이블을 생성합니다. 데이터 적재는 `executemany()`와 트랜잭션으로 처리하며 한 행마다 commit하지 않습니다.

## 3. 인덱스 생성

`src/index_strategies.py`의 `apply_strategy()`가 기존 사용자 정의 인덱스를 제거한 뒤 선택한 전략의 인덱스를 만듭니다. 이후 SQLite가 통계 정보를 활용할 수 있도록 `ANALYZE`를 실행합니다.

## 4. 쿼리 매개변수 선택

`src/queries.py`의 `select_query_parameters()`는 생성된 데이터에서 직접 값을 골라 벤치마크 쿼리 결과가 0건이 되지 않게 합니다.

## 5. 쿼리 예열과 반복 측정

`src/benchmark.py`의 `_time_query()`는 먼저 warmup을 실행한 뒤 `time.perf_counter_ns()`로 반복 측정합니다. 각 실행은 `fetchall()`로 결과를 끝까지 읽고 결과 행 개수를 기록합니다.

## 6. 통계 계산

`src/statistics.py`의 `summarize()`가 `mean`, `median`, `p95`, `min`, `max`를 계산합니다. 반복 횟수가 적어도 p95 계산이 실패하지 않습니다.

## 7. 삽입 비용과 저장 공간

`src/benchmark.py`의 `measure_insert_cost()`는 같은 신규 데이터를 하나의 트랜잭션으로 삽입하고 전체 행 수를 검증합니다. `src/database.py`의 `database_size_bytes()`는 `PRAGMA page_count`와 `PRAGMA page_size`로 DB 크기를 계산합니다.

## 8. 실행 계획 분석

`src/explain.py`의 `explain_query_plan()`이 SQLite 실행 계획 원문에서 `SCAN`, `SEARCH`, `USING INDEX`, `USING COVERING INDEX`, `USE TEMP B-TREE`를 분석합니다.

## 9. 출력

`run_all.py`는 결과를 터미널 표로 출력합니다. `app/main.py`는 같은 벤치마크 기능을 FastAPI 엔드포인트로 제공합니다. 두 경로 모두 CSV, JSON, PNG, SQLite DB를 저장소 결과물로 남기지 않습니다.
