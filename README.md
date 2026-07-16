# SQLite Index Performance Lab

SQLite 인덱스가 조회 시간, 삽입 시간, 저장 공간, 실행 계획에 어떤 차이를 만드는지 웹페이지와 CLI에서 직접 비교하는 실습형 탐구 프로젝트입니다.

## 먼저 웹 실습부터 실행하기

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

브라우저에서 다음 주소를 엽니다.

```text
http://127.0.0.1:8000/lab
```

`/`는 기존 API 설명을 유지하고, `/lab`은 학생 실습용 화면입니다. `/docs`에서는 Swagger API 문서를 계속 확인할 수 있습니다.

## 웹에서 하는 실험

`/lab` 화면에서는 실험 질문을 고르고 데이터 행 수, 반복 횟수, 예열 횟수를 바꾼 뒤 네 가지 인덱스 전략을 한 번에 비교합니다.

1. 작성자 검색: 결과가 적은 조건에서 단일 인덱스가 효과적인지 확인합니다.
2. 답변 완료 검색: 결과가 많은 조건에서 인덱스 효과가 제한되는지 확인합니다.
3. 날짜 범위 검색: 범위 조건에서 어떤 전략이 실행 계획을 바꾸는지 확인합니다.
4. 과목+날짜 검색: 복합 인덱스가 필요한 대표 상황을 확인합니다.
5. 최근 질문 정렬: 필터링과 정렬을 함께 할 때 복합 인덱스가 어떤 영향을 주는지 확인합니다.

웹 결과표는 `Median`, `P95`, `Insert`, `DB 크기`, `Plan`, `결과 행`을 보여줍니다. 결과는 브라우저 응답으로만 보여주며 CSV, JSON, PNG, SQLite DB 파일로 저장하지 않습니다.

## 탐구 질문

1. 데이터가 많아질수록 인덱스의 조회 성능 향상 효과가 커지는가?
2. 검색 결과가 적은 높은 선택도 조건과 결과가 많은 낮은 선택도 조건에서 인덱스 효과는 어떻게 달라지는가?
3. 단일 인덱스와 복합 인덱스는 어떤 SQL 쿼리에서 효과적인가?
4. 인덱스를 많이 만들면 삽입 시간과 저장 공간 비용은 얼마나 증가하는가?
5. `EXPLAIN QUERY PLAN`의 `SCAN`과 `SEARCH`는 실제 성능 차이와 어떻게 연결되는가?

가설은 “인덱스는 데이터 규모가 크고 검색 결과 비율이 낮을 때 조회 성능을 크게 향상시키지만, 낮은 선택도 조건에서는 효과가 작을 수 있다. 또한 인덱스가 많아질수록 삽입 시간과 저장 공간 비용이 증가할 것이다.”입니다.

## 인덱스 쉽게 이해하기

인덱스는 책 뒤의 색인과 비슷합니다. 책에서 어떤 단어를 찾을 때 처음부터 모든 페이지를 넘기면 오래 걸립니다. 색인을 보면 해당 단어가 있는 페이지로 바로 이동할 수 있습니다.

SQLite 인덱스는 보통 B-tree 구조를 사용합니다. B-tree는 정렬된 값을 단계적으로 나누어 저장해서 전체를 훑는 대신 조건에 맞는 위치로 더 빨리 이동하게 합니다. 하지만 인덱스도 별도 자료 구조이므로 저장 공간이 늘고, 새 행을 삽입할 때 인덱스도 함께 갱신해야 합니다.

## 테이블 구조

```sql
CREATE TABLE questions (
    id INTEGER PRIMARY KEY,
    author_id INTEGER NOT NULL,
    subject TEXT NOT NULL,
    category TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL,
    view_count INTEGER NOT NULL,
    content_length INTEGER NOT NULL
);
```

`INTEGER PRIMARY KEY`는 SQLite의 `rowid`와 연결됩니다. 따라서 `no_index`는 기본키까지 없는 상태가 아니라, 추가 보조 인덱스가 없는 상태입니다. 어떤 인덱스 전략을 쓰더라도 같은 SQL 쿼리는 같은 행 집합을 반환해야 합니다.

## 인덱스 전략

`no_index`: 보조 인덱스 없음

`single_index`: `author_id`에 단일 인덱스 생성

`composite_index`: `(subject, created_at)` 복합 인덱스 생성

`over_indexed`: `author_id`, `status`, `category`, `created_at`, `(subject, created_at)`에 여러 인덱스 생성. 좋은 설계라는 뜻이 아니라 조회, 삽입, 저장 공간의 trade-off를 관찰하기 위한 비교군입니다.

## CLI 실행

```bash
python run_all.py --fast
python run_all.py
python run_all.py --full
python run_all.py --fast --show-plots
python run_all.py --fast --cleanup
```

`--fast`는 10,000행과 10회 반복을 사용합니다. 기본 실행은 100,000행, `--full`은 500,000행입니다. `--cleanup`을 붙이면 현재 실행에서 만든 `.runtime/` 아래 임시 DB만 삭제합니다.

## API

```text
GET  /
GET  /lab
GET  /health
GET  /strategies
GET  /queries
POST /benchmark
POST /benchmark/compare
POST /explain
```

`POST /benchmark/compare`는 한 쿼리에 대해 네 가지 전략을 한 번에 비교합니다. `/lab` 화면도 이 API를 사용합니다.

## 결과 읽는 방법

`Median(ms)`는 반복 측정값의 중앙값, `P95(ms)`는 대부분의 실행이 그 이하에 들어오는 상위 지연 시간 기준입니다. `Insert(ms)`는 같은 신규 데이터를 삽입하는 데 걸린 시간이고, `Size(MB)`는 인덱스가 적용된 DB 크기입니다.

`SCAN`은 SQLite가 테이블 또는 인덱스 범위를 훑는 방식입니다. `SEARCH`는 조건에 맞는 위치를 인덱스 등을 통해 찾아가는 방식입니다. 보통 높은 선택도 조건에서는 `SEARCH`가 유리할 가능성이 크지만, 결과가 매우 많으면 인덱스를 사용해도 이득이 작을 수 있습니다.

이 실험은 warm-cache 실험입니다. 각 쿼리를 실제 측정 전에 예열해서 반복 조회 상황을 더 많이 반영합니다. CPU, 디스크, OS 캐시, SQLite 버전에 따라 절대 시간은 컴퓨터마다 달라질 수 있습니다.

## 결과 파일을 포함하지 않는 이유

이 저장소는 재현 가능한 코드와 문서만 제공합니다. 생성된 SQLite DB, CSV, JSON, PNG 결과물은 컴퓨터 환경과 실행 시점에 따라 달라질 수 있고, 공개 저장소에 불필요한 산출물을 남길 수 있습니다. 따라서 벤치마크 결과는 터미널, 그래프 창, API 응답, `/lab` 웹 화면에서만 확인합니다.
