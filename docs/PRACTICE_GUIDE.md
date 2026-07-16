# 실습 가이드

## 1. 환경 만들기

```bash
conda env create -f environment.yml
conda activate sqlite-index-lab
```

또는 이미 Python 환경이 있다면 다음 명령을 사용합니다.

```bash
python -m pip install -r requirements.txt
```

재현용 고정 버전이 필요할 때는 다음을 사용할 수 있습니다.

```bash
python -m pip install -r requirements-lock.txt
```

## 2. 웹 실습 화면 실행

```bash
uvicorn app.main:app --reload
```

브라우저에서 `http://127.0.0.1:8000/lab`을 엽니다.

추천 순서:

1. `과목+날짜 검색`을 선택하고 `전략 비교 실행`을 누릅니다.
2. `Plan`에서 `SCAN`, `SEARCH using ...`, `with temp B-tree`를 확인합니다.
3. `Median`, `P95`, `Insert Median`, `Insert P95`, `DB 크기`를 함께 비교합니다.
4. `작성자 검색`으로 바꾸어 단일 인덱스 효과를 확인합니다.
5. `상태 검색`으로 바꾸어 결과가 많은 조건에서 인덱스 효과가 제한되는지 확인합니다.
6. 시간이 충분하면 `규모별 비교 실행`으로 10,000·50,000·100,000행 결과를 비교합니다.

## 3. CLI 빠른 실험

```bash
python run_all.py --fast --cleanup
```

행 수와 반복 횟수를 줄인 smoke test:

```bash
python run_all.py --rows 1000 --repeats 2 --warmups 1 --insert-count 1000 --cleanup
```

## 4. 규모별 비교

기본 규모:

```bash
python run_all.py --scale-study --cleanup
```

직접 지정:

```bash
python run_all.py --scale-study --scale-rows 10000 50000 100000 --cleanup
```

규모별 표에는 행 수, 쿼리, 전략, Median, P95, `no_index` 대비 speedup, 실행 계획 요약, 사용 인덱스, 결과 행 수가 표시됩니다.

## 5. 결과 읽기

`Median`은 반복 조회 시간의 중앙값이고, `P95`는 대부분의 실행이 그 이하에 들어오는 상위 지점입니다. `Insert Median`과 `Insert P95`는 신규 10,000행을 기본 2,000행씩 5개 배치로 삽입한 반복 측정 통계입니다.

`SEARCH using idx_questions_author`처럼 인덱스 이름이 표시되면 SQLite가 해당 인덱스를 실제 실행 계획에 사용한 것입니다. 다만 `SEARCH`가 항상 가장 빠르다는 뜻은 아닙니다. 결과 행 수가 많거나 정렬·테이블 접근 비용이 크면 실제 시간 차이가 작을 수 있습니다.

## 6. 정리

`--cleanup`을 사용하면 현재 실행에서 만든 `.runtime/` 임시 DB가 삭제됩니다. 이 저장소는 DB, WAL, SHM, CSV, JSON, PNG 결과 파일을 커밋하지 않습니다.
