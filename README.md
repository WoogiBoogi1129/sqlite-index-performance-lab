# SQLite Index Performance Lab

SQLite 데이터베이스의 단일 인덱스와 복합 인덱스가 조회 시간, 삽입 시간, 저장 공간, 실행 계획에 어떤 차이를 만드는지 직접 실험하는 고등학생 창체 실습형 탐구 프로젝트입니다.

## 탐구 주제

온라인 학습 질문 게시판을 가정하고 `questions` 테이블에 가상 질문 데이터를 넣습니다. 같은 데이터와 같은 SQL 쿼리를 사용하되, 보조 인덱스 구성을 바꾸면서 성능과 실행 계획을 비교합니다.

핵심 질문은 다음과 같습니다.

1. 데이터가 많아질수록 인덱스의 조회 성능 향상 효과가 커지는가?
2. 결과가 적은 높은 선택도 조건과 결과가 많은 낮은 선택도 조건에서 인덱스 효과는 어떻게 달라지는가?
3. 단일 인덱스와 복합 인덱스는 어떤 SQL 쿼리에서 효과적인가?
4. 인덱스를 많이 만들면 삽입 시간과 저장 공간 비용은 얼마나 증가하는가?
5. `EXPLAIN QUERY PLAN`의 `SCAN`과 `SEARCH`는 실제 성능 차이와 어떻게 연결되는가?

가설은 “인덱스는 데이터 규모가 크고 검색 결과 비율이 낮을 때 조회 성능을 크게 향상시키지만, 낮은 선택도 조건에서는 효과가 작을 수 있다. 또한 인덱스가 많아질수록 삽입 시간과 저장 공간 비용이 증가할 것이다.”입니다.

## 인덱스 쉽게 이해하기

인덱스는 책 뒤의 색인과 비슷합니다. 책에서 “B-tree”라는 단어를 찾을 때 처음부터 모든 페이지를 넘기면 오래 걸립니다. 색인을 보면 해당 단어가 있는 페이지로 바로 이동할 수 있습니다. 데이터베이스 인덱스도 비슷하게, 조건에 맞는 행을 더 빨리 찾도록 돕는 별도 자료 구조입니다.

SQLite의 일반적인 인덱스는 B-tree 구조를 사용합니다. B-tree는 정렬된 값을 나무처럼 나누어 저장해서, 전체를 훑는 대신 비교를 줄여 원하는 위치로 찾아갈 수 있게 합니다. 하지만 색인을 만들고 유지하는 데 종이와 시간이 필요한 것처럼, 데이터베이스 인덱스도 저장 공간과 삽입 비용을 증가시킬 수 있습니다.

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

`INTEGER PRIMARY KEY`는 SQLite의 `rowid`와 연결됩니다. 따라서 `no_index`는 기본키까지 없는 상태가 아니라, 추가 보조 인덱스가 없는 상태를 뜻합니다. 어떤 전략을 쓰더라도 SQL 쿼리는 같은 행 집합을 반환해야 합니다.

## 인덱스 전략

`no_index`: 보조 인덱스 없음

`single_index`: `author_id`에 단일 인덱스 생성

`composite_index`: `(subject, created_at)` 복합 인덱스 생성

`over_indexed`: `author_id`, `status`, `category`, `created_at`, `(subject, created_at)`에 여러 인덱스 생성. 좋은 설계라는 뜻이 아니라 조회, 삽입, 저장 공간의 trade-off를 관찰하기 위한 비교군입니다.

## 쿼리

`author_lookup`: 특정 작성자의 질문 검색. 결과가 적은 높은 선택도 조건입니다.

`status_lookup`: `answered` 상태 검색. 결과가 많은 낮은 선택도 조건입니다.

`date_range`: 날짜 범위 검색입니다.

`subject_date_range`: 과목과 날짜 범위를 함께 검색합니다. 복합 인덱스 효과를 보기 위한 핵심 쿼리입니다.

`recent_subject_questions`: 과목별 최근 질문 50개를 정렬해서 봅니다.

모든 쿼리는 결과를 끝까지 `fetchall()`로 읽습니다. `execute()`만 재고 결과를 읽지 않는 방식은 실제 조회 비용을 제대로 비교하지 못합니다.

## 설치

```bash
conda env create -f environment.yml
conda activate sqlite-index-lab
```

또는 이미 Python 3.11 환경이 있다면 다음 명령을 사용합니다.

```bash
python -m pip install -r requirements.txt
```

## 실행

```bash
python run_all.py --fast
python run_all.py
python run_all.py --full
python run_all.py --fast --show-plots
python run_all.py --fast --cleanup
```

`--fast`는 10,000행과 10회 반복을 사용합니다. 기본 실행은 100,000행, `--full`은 500,000행입니다. `--cleanup`을 붙이면 현재 실행에서 만든 `.runtime/` 아래 임시 DB만 삭제합니다.

## FastAPI 실행

```bash
uvicorn app.main:app --reload
```

브라우저에서 `/docs`를 열면 Swagger 화면에서 다음 API를 실행할 수 있습니다.

- `GET /health`
- `GET /strategies`
- `GET /queries`
- `POST /benchmark`
- `POST /explain`

API 요청이 만든 임시 DB는 요청이 끝난 뒤 정리됩니다. 결과는 파일로 저장하지 않습니다.

## 결과 읽는 방법

터미널 표의 `Median(ms)`는 반복 측정값의 중앙값, `P95(ms)`는 대부분의 실행이 그 이하에 들어오는 상위 지연 시간 기준입니다. `Insert(ms)`는 같은 신규 데이터를 삽입하는 데 걸린 시간이고, `Size(MB)`는 인덱스가 적용된 DB 크기입니다.

`Plan`이 `SCAN`이면 SQLite가 테이블 또는 인덱스 범위를 훑는 방식입니다. `SEARCH`이면 조건에 맞는 위치를 인덱스 등을 통해 찾아가는 방식입니다. 보통 높은 선택도 조건에서는 `SEARCH`가 유리할 가능성이 크지만, 결과가 매우 많으면 인덱스를 사용해도 이득이 작을 수 있습니다.

이 실험은 warm-cache 실험입니다. 각 쿼리를 실제 측정 전에 예열해서, 디스크에서 처음 읽는 비용보다 반복 조회 상황을 더 많이 반영합니다. CPU, 디스크, OS 캐시, SQLite 버전에 따라 절대 시간은 컴퓨터마다 달라질 수 있습니다.

## 직접 바꿔볼 조건

- `--rows`로 데이터 행 수 바꾸기
- `--repeats`와 `--warmups`로 반복 횟수 바꾸기
- `src/queries.py`에 새 쿼리를 추가해 선택도 비교하기
- `src/index_strategies.py`에 다른 복합 인덱스를 추가하기

## 결과 파일을 포함하지 않는 이유

이 저장소는 재현 가능한 코드와 문서만 제공합니다. 생성된 SQLite DB, CSV, JSON, PNG 결과물은 컴퓨터 환경과 실행 시점에 따라 달라질 수 있고, 공개 저장소에 불필요한 산출물을 남길 수 있습니다. 따라서 벤치마크 결과는 터미널, 그래프 창, API 응답에서만 확인합니다.
