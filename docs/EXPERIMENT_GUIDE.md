# SQLite 인덱스 성능 실험 가이드

이 문서는 SQLite 인덱스 성능 실험을 직접 실행하고, 나온 결과를 탐구 보고서에 사용할 수 있도록 돕는 안내서입니다. 문서의 값은 예시 결과가 아니라 실행 방법과 해석 방법입니다. 실제 숫자는 자신의 컴퓨터에서 실행한 결과로 채워야 합니다.

## 1. 실험 개요

이 실험은 SQLite에서 인덱스가 조회 시간, 삽입 시간, 저장공간에 미치는 영향을 비교합니다. 같은 데이터와 같은 SQL을 사용하고, 인덱스 전략만 바꾸어 결과를 비교합니다.

비교하는 내용은 다음과 같습니다.

- 단일 인덱스, 복합 인덱스, 과도한 인덱스의 차이
- 데이터 규모가 10,000, 50,000, 100,000행으로 커질 때의 성능 변화
- `EXPLAIN QUERY PLAN`에 표시되는 실행 계획과 실제 측정 시간의 관계
- 조회가 빨라지는 대신 삽입 시간과 DB 크기가 늘어나는 상충관계

## 2. 연구 질문

- 인덱스는 어떤 조회 조건에서 효과가 큰가?
- 데이터가 10,000, 50,000, 100,000행으로 증가하면 효과가 어떻게 달라지는가?
- `SCAN`과 `SEARCH`는 실제 조회 시간과 어떻게 연결되는가?
- 인덱스가 많아질수록 삽입 시간과 DB 크기는 어떻게 달라지는가?

## 3. 핵심 용어

| 용어 | 뜻 |
| --- | --- |
| SQLite | 파일 하나에 데이터를 저장할 수 있는 가벼운 관계형 데이터베이스 |
| 인덱스 | 테이블 전체를 처음부터 끝까지 찾지 않도록 도와주는 별도의 검색 구조 |
| B-tree 계열 구조 | 정렬된 값을 나무 모양으로 저장해 원하는 값을 빠르게 찾도록 돕는 구조 |
| 단일 인덱스 | 한 개 컬럼에 만든 인덱스. 이 프로젝트의 예는 `author_id` 인덱스 |
| 복합 인덱스 | 여러 컬럼을 순서대로 묶어 만든 인덱스. 이 프로젝트의 예는 `(subject, created_at)` |
| 선택도 | 조건이 데이터를 얼마나 강하게 좁히는지를 나타내는 성질 |
| `EXPLAIN QUERY PLAN` | SQLite가 쿼리를 어떻게 실행할지 보여주는 명령 |
| `SCAN` | 많은 행을 훑어보는 방식. 항상 나쁘다는 뜻은 아니지만 큰 테이블에서는 느릴 수 있음 |
| `SEARCH` | 조건에 맞는 범위를 찾아가는 방식. 보통 인덱스 사용과 관련됨 |
| warmup | 측정 전에 몇 번 미리 실행해 캐시와 실행 상태를 안정시키는 과정 |
| Median | 측정값을 정렬했을 때 가운데 값. 이상값의 영향을 평균보다 덜 받음 |
| P95 | 측정값 중 95%가 이 값 이하라는 뜻의 지표. 반복 횟수가 적으면 최대값에 가까울 수 있음 |
| speedup | 기준 전략보다 몇 배 빠른지 나타내는 값 |
| seed | 무작위 데이터 생성을 같은 방식으로 반복하기 위한 시작값 |

주의할 점이 있습니다. 선택도가 높다는 것은 결과 행이 많다는 뜻이 아니라 조건이 데이터를 강하게 좁힌다는 뜻입니다. `SEARCH`가 표시되어도 항상 실제 시간이 줄어드는 것은 아닙니다. 결과 행 수가 많거나 정렬 비용이 남아 있으면 인덱스를 사용해도 차이가 작을 수 있습니다. 또한 반복 횟수가 적은 실험의 P95는 최대값처럼 보일 수 있으므로 조심해서 해석해야 합니다.

## 4. 실험 환경 준비

저장소를 내려받고 프로젝트 폴더로 이동합니다.

```bash
git clone https://github.com/WoogiBoogi1129/sqlite-index-performance-lab.git
cd sqlite-index-performance-lab
```

이 가이드는 Miniconda 또는 Anaconda가 설치되어 있다고 가정합니다. 먼저 conda가 동작하는지 확인합니다.

```bash
conda --version
```

저장소의 `environment.yml`을 사용해 실험용 conda 환경을 만듭니다. 환경 이름은 `sqlite-index-lab`입니다.

```powershell
conda env create -f environment.yml
conda activate sqlite-index-lab
```

이미 같은 이름의 환경이 있다면 새로 만들지 말고 업데이트합니다.

```bash
conda env update -f environment.yml --prune
conda activate sqlite-index-lab
```

Windows PowerShell, macOS, Linux 모두 `conda activate sqlite-index-lab` 명령은 같습니다. 다만 처음 사용하는 셸에서는 `conda init`이 필요할 수 있습니다. PowerShell에서 활성화가 되지 않으면 다음 명령을 한 번 실행한 뒤 터미널을 새로 열어 다시 시도합니다.

```powershell
conda init powershell
```

macOS 또는 Linux 터미널에서 활성화가 되지 않으면 사용하는 셸에 맞게 초기화한 뒤 터미널을 새로 엽니다.

```bash
conda init bash
```

환경을 활성화한 뒤 Python과 SQLite 버전을 확인하고 테스트를 실행합니다.

```bash
python --version
python -c "import sqlite3; print(sqlite3.sqlite_version)"
python -m pytest -q
```

웹 화면을 사용하려면 conda 환경을 활성화한 뒤 다음 명령을 실행하고 `http://127.0.0.1:8000/lab`을 엽니다.

```bash
uvicorn app.main:app --reload
```

API는 `GET /strategies`, `GET /queries`, `POST /benchmark`, `POST /benchmark/compare`, `POST /benchmark/scale`, `POST /explain`을 제공합니다.

## 5. 공정한 비교를 위한 통제 조건

공정한 비교를 하려면 인덱스 전략을 제외한 조건을 최대한 같게 유지해야 합니다.

- 동일한 seed 사용
- 동일한 데이터 구성
- 동일한 SQL
- 동일한 행 수
- 동일한 warmup 횟수
- 동일한 반복 횟수
- 동일한 실행 환경
- 다른 프로그램의 부하를 줄인 상태에서 실행
- 한 번의 실행만으로 일반화하지 않기

이 프로젝트의 기본 seed는 `42`입니다. seed가 같으면 생성되는 가짜 질문 데이터가 같은 순서로 만들어져 전략 간 비교가 쉬워집니다. warmup은 측정 전에 쿼리를 미리 실행해 첫 실행의 흔들림을 줄이는 과정입니다. 반복 측정은 한 번의 우연한 느림이나 빠름에 결과가 휘둘리지 않도록 Median과 P95를 계산하기 위해 필요합니다.

현재 코드는 전략 DB 생성 순서와 측정 순서를 seed 기반으로 섞어 실행합니다. 그래도 출력은 `no_index`, `single_index`, `composite_index`, `over_indexed` 순서로 정리되어 읽기 쉽게 표시됩니다.

## 6. 실험 대상 인덱스 전략

| 전략 | 실제 인덱스 구성 | 비교 목적 |
| --- | --- | --- |
| `no_index` | 보조 인덱스 없음. `INTEGER PRIMARY KEY` rowid는 유지 | 기준선 |
| `single_index` | `CREATE INDEX idx_questions_author ON questions(author_id)` | 선택도가 높은 작성자 단일 조회 |
| `composite_index` | `CREATE INDEX idx_questions_subject_created ON questions(subject, created_at)` | 과목과 날짜를 함께 쓰는 조건, 최근 질문 정렬 |
| `over_indexed` | `author_id`, `status`, `category`, `created_at`, `(subject, created_at)` 인덱스 | 조회 이득과 삽입 시간, 저장공간 비용 비교 |

`over_indexed`는 좋은 설계의 예가 아니라 비교군입니다. 인덱스를 많이 만들면 어떤 조회는 빨라질 수 있지만, 새 행을 넣을 때 갱신해야 할 구조가 늘고 DB 크기도 커질 수 있습니다.

## 7. 실험 대상 쿼리

| 쿼리 이름 | SQL 조건 | 선택도 예상 | 적합하다고 예상되는 인덱스 | 검증 내용 |
| --- | --- | --- | --- | --- |
| `author_lookup` | `WHERE author_id = ?` | 높음 | `single_index`, `over_indexed`의 `idx_questions_author` | 작성자 조회에서 단일 인덱스가 효과적인지 |
| `status_lookup` | `WHERE status = 'answered'` | 낮음 | `over_indexed`의 `idx_questions_status` | 결과 행이 많은 조건에서도 인덱스가 도움이 되는지 |
| `date_range` | `WHERE created_at BETWEEN ? AND ?` | 중간 | `over_indexed`의 `idx_questions_created` | 날짜 범위 조회에서 날짜 인덱스가 쓰이는지 |
| `subject_date_range` | `WHERE subject = ? AND created_at BETWEEN ? AND ?` | 중간에서 높음 | `composite_index`, `over_indexed`의 `idx_questions_subject_created` | 복합 조건에서 복합 인덱스가 효과적인지 |
| `recent_subject_questions` | `WHERE subject = ? ORDER BY created_at DESC, id DESC LIMIT 50` | 중간 | `composite_index`, `over_indexed`의 `idx_questions_subject_created` | 필터링과 정렬을 함께 처리하는지 |

각 쿼리의 실제 매개변수는 생성된 데이터에서 결과가 나오도록 코드가 선택합니다. 예를 들어 `author_lookup`은 행 수가 너무 많지 않은 작성자를 고르고, `subject_date_range`는 과목과 날짜 범위를 함께 고릅니다.

## 8. 빠른 동작 확인

짧게 정상 동작만 확인하려면 다음 명령을 실행합니다.

```bash
python run_all.py --rows 1000 --repeats 1 --warmups 0 --insert-count 100 --cleanup
```

출력에는 `Rows`, `Warmups`, `SQLite`, 쿼리별 표, 전략별 `Median(ms)`, `P95(ms)`, `Insert Median`, `Insert P95`, `Size(MB)`, `Plan`, `Used indexes`가 표시됩니다. 이 단계의 결과는 최종 실험값이 아닙니다. 행 수와 반복 횟수가 작아서 보고서 결론으로 사용하기보다 설치와 실행 확인용으로만 사용하세요.

## 9. 본 실험

데이터 규모별 speedup 표를 만들려면 다음 명령을 사용합니다.

Windows PowerShell:

```powershell
python run_all.py --scale-study `
  --scale-rows 10000 50000 100000 `
  --repeats 10 `
  --warmups 5 `
  --seed 42 `
  --insert-count 10000 `
  --cleanup
```

macOS 또는 Linux:

```bash
python run_all.py --scale-study \
  --scale-rows 10000 50000 100000 \
  --repeats 10 \
  --warmups 5 \
  --seed 42 \
  --insert-count 10000 \
  --cleanup
```

삽입 시간과 DB 크기를 함께 기록하려면 행 수별로 일반 실행을 합니다.

```bash
python run_all.py --rows 10000 --repeats 10 --warmups 5 --seed 42 --insert-count 10000 --cleanup
python run_all.py --rows 50000 --repeats 10 --warmups 5 --seed 42 --insert-count 10000 --cleanup
python run_all.py --rows 100000 --repeats 10 --warmups 5 --seed 42 --insert-count 10000 --cleanup
```

`--cleanup`은 이번 실행에서 만든 `.runtime/` 안의 임시 DB 파일을 지웁니다. 실험 중단이나 오류로 파일이 남으면 `.runtime/` 안의 파일만 확인하고 정리하세요.

참고로 `python run_all.py --full --cleanup`은 500,000행 실험입니다. 시간이 오래 걸릴 수 있으므로 보고서의 기본 10,000, 50,000, 100,000행 비교에는 위 명령을 먼저 사용하세요.

## 10. 결과 읽는 방법

일반 실행 표에서는 다음 항목을 확인합니다.

| 항목 | 확인 위치 |
| --- | --- |
| 행 수 | 출력 시작 부분의 `Rows` |
| 쿼리 이름 | `Query: author_lookup` 같은 제목 |
| 기준 전략 | `no_index` 행 |
| 비교 전략 | `single_index`, `composite_index`, `over_indexed` 행 |
| Median | `Median(ms)` 열 |
| P95 | `P95(ms)` 열 |
| 실행 계획 | `Plan` 열 |
| 삽입 시간 | `Insert Median`, `Insert P95` 열 |
| DB 크기 | `Size(MB)` 열 |

scale-study 실행 표에서는 `Rows`, `Query`, `Strategy`, `Median(ms)`, `P95(ms)`, `Speedup`, `Plan`, `Used indexes`, `Result rows`를 확인합니다.

speedup 계산식은 다음과 같습니다.

```text
speedup =
동일 행 수, 동일 쿼리의 no_index Median
÷
비교 전략 Median
```

- 1보다 크면 비교 전략이 빠릅니다.
- 1과 비슷하면 차이가 작습니다.
- 1보다 작으면 비교 전략이 느립니다.

## 11. `EXPLAIN QUERY PLAN` 분석 절차

1. 같은 쿼리를 `no_index`와 인덱스 전략에서 비교합니다.
2. `Plan` 열에서 `SCAN`, `SEARCH`, `USING INDEX`, `USE TEMP B-TREE` 여부를 확인합니다.
3. `Used indexes` 열에서 실제 사용된 인덱스 이름을 봅니다.
4. 실행 계획 변화와 `Median(ms)` 변화를 함께 비교합니다.
5. `SEARCH`만 보고 성능 향상을 단정하지 않습니다.

분석 문장 틀:

```text
no_index에서는 ○○가 나타났으나, △△ 전략 적용 후 ○○로 변경되었다.
Median은 ○ms에서 ○ms로 변해 ○배의 성능 차이가 나타났다.
다만 결과 행 수가 ○개였기 때문에 선택도와 정렬 비용을 함께 고려해야 한다.
```

`recent_subject_questions`처럼 정렬이 들어간 쿼리는 `USE TEMP B-TREE`가 사라졌는지도 확인합니다. 임시 B-tree가 사라지면 정렬 비용이 줄어들 가능성이 있지만, 실제 시간도 함께 보아야 합니다.

## 12. 데이터 규모별 분석

결과 기록 양식의 데이터 규모별 표에 10,000, 50,000, 100,000행 결과를 옮긴 뒤 다음 질문에 답해 보세요.

- 데이터가 증가할수록 speedup이 커졌는가?
- speedup이 약 2배나 3배 수준으로 일정했는가?
- 인덱스를 사용했는데도 느려진 경우가 있었는가?
- 결과 행 수와 선택도가 어떤 영향을 주었는가?
- 정렬용 임시 B-tree가 사라졌는가?

인덱스 효과는 데이터가 커질수록 더 잘 보일 수 있지만 항상 그런 것은 아닙니다. 결과 행이 너무 많거나 선택도가 낮으면 인덱스로 찾아가도 많은 행을 읽어야 하므로 차이가 작을 수 있습니다.

## 13. 삽입 시간과 저장공간 분석

일반 실행 표에서 전략별 `Insert Median`, `Insert P95`, `Size(MB)`를 기록합니다. DB 크기는 `no_index`와 비교해 증가율을 계산합니다.

```text
DB 크기 증가율 =
(비교 전략 Size(MB) - no_index Size(MB))
÷ no_index Size(MB) × 100
```

인덱스가 많아지면 새 행을 삽입할 때 테이블뿐 아니라 여러 인덱스 구조도 함께 갱신해야 합니다. 그래서 `over_indexed`가 일부 조회에서 유리하더라도 항상 좋은 설계라고 결론 내리면 안 됩니다. 작은 표본의 P95는 일부 느린 배치에 크게 흔들릴 수 있으므로 Median과 함께 제한적으로 해석하세요.

## 14. 결과 파일 처리

현재 CLI는 CSV, JSON, PNG 결과 파일을 자동 저장하지 않습니다. `--show-plots`는 matplotlib 그래프를 화면에 표시할 뿐 이미지 파일로 저장하지 않습니다. 실험 중 생성되는 SQLite DB는 `.runtime/` 아래에 만들어지며, `--cleanup`을 붙이면 이번 실행에서 만든 DB가 정리됩니다.

`.gitignore`는 `.runtime/`, `*.db`, `*.db-wal`, `*.db-shm`, `*.sqlite`, `*.sqlite3`, `results/`, `data/`, `.artifacts/`를 포함합니다. 직접 만든 DB, CSV, JSON, PNG, 그래프 이미지는 저장소에 커밋하지 마세요. 보고서에는 표, 그래프, 스크린샷 형태로 옮겨 넣으면 됩니다.

## 15. 오류 해결

| 문제 | 해결 방법 |
| --- | --- |
| Python 명령을 찾을 수 없음 | `conda activate sqlite-index-lab`이 되어 있는지 확인하고 `python --version` 재실행 |
| conda 명령을 찾을 수 없음 | Miniconda 설치 여부를 확인하고 새 터미널을 연 뒤 `conda --version` 실행 |
| conda 환경이 만들어지지 않음 | 프로젝트 루트에서 `conda env create -f environment.yml`을 실행했는지 확인 |
| 가상환경이 활성화되지 않음 | `conda init powershell` 또는 `conda init bash` 실행 후 터미널을 새로 열고 `conda activate sqlite-index-lab` 재시도 |
| 패키지 import 실패 | 환경 활성화 후 `conda env update -f environment.yml --prune` 실행 |
| pytest 실패 | 실패한 테스트 이름과 메시지를 확인하고, 의존성 설치와 Python 버전을 먼저 확인 |
| DB 파일이 잠김 | 실행 중인 Python, uvicorn, DB 뷰어를 종료한 뒤 `.runtime/` 안의 임시 DB를 정리 |
| 이전 실험 파일 때문에 결과가 섞임 | `--cleanup`을 사용하고, 남은 `.runtime/` 파일이 있으면 실행 중인 프로그램 종료 후 정리 |
| 운영체제별 줄바꿈 명령 문제 | Windows PowerShell은 백틱, macOS/Linux는 역슬래시로 긴 명령을 나눔 |
| 측정값 변동이 지나치게 큼 | 브라우저, 게임, 동영상 인코딩 같은 부하를 줄이고 같은 명령을 다시 실행 |

## 16. 해석 시 주의점

- 컴퓨터 환경에 따라 절대 시간은 달라집니다.
- 같은 환경과 같은 조건 안에서 전략 간 상대 비교가 중요합니다.
- 이 실험은 캐시 영향을 완전히 제거한 cold-cache 실험이 아닙니다.
- warm-cache 중심 실험으로 해석해야 합니다.
- 작은 반복 횟수의 P95는 제한적으로 해석해야 합니다.
- 한 번의 이상값을 인덱스의 일반적 성능으로 단정하지 않습니다.
- SQLite 결과를 모든 DBMS에 그대로 일반화하지 않습니다.
