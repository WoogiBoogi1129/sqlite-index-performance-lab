# SQLite Index Performance Lab

SQLite 인덱스가 조회 시간, 삽입 시간, 저장공간, 실행 계획에 어떤 차이를 만드는지 직접 실험하는 탐구용 프로젝트입니다. 처음 접하는 학생도 같은 조건에서 `no_index`, `single_index`, `composite_index`, `over_indexed` 전략을 비교하고 자신의 결과를 보고서에 옮길 수 있도록 구성되어 있습니다.

## 탐구 질문

- 인덱스는 어떤 조회 조건에서 효과가 큰가?
- 데이터가 10,000, 50,000, 100,000행으로 늘어나면 speedup은 어떻게 달라지는가?
- `EXPLAIN QUERY PLAN`의 `SCAN`, `SEARCH`는 실제 조회 시간과 어떻게 연결되는가?
- 인덱스가 많아지면 삽입 시간과 DB 크기는 어떻게 달라지는가?

## 인덱스 전략

| 전략 | 목적 |
| --- | --- |
| `no_index` | 보조 인덱스가 없는 기준선 |
| `single_index` | `author_id` 단일 조건 조회 비교 |
| `composite_index` | `subject`와 `created_at`을 함께 쓰는 조회와 정렬 비교 |
| `over_indexed` | 여러 인덱스를 만든 경우의 조회 이득, 삽입 비용, 공간 비용 비교 |

## 빠른 설치

```bash
git clone https://github.com/WoogiBoogi1129/sqlite-index-performance-lab.git
cd sqlite-index-performance-lab
python -m pip install -r requirements.txt
```

## 가장 간단한 실행

```bash
python run_all.py --fast --cleanup
```

더 짧은 동작 확인은 다음처럼 실행할 수 있습니다.

```bash
python run_all.py --rows 1000 --repeats 1 --warmups 0 --insert-count 100 --cleanup
```

웹 화면으로 실행하려면 다음 명령 뒤 브라우저에서 `http://127.0.0.1:8000/lab`을 엽니다.

```bash
uvicorn app.main:app --reload
```

## 문서

- [전체 실험 가이드](docs/EXPERIMENT_GUIDE.md)
- [결과 기록 양식](docs/RESULT_RECORD_TEMPLATE.md)
- [보고서 연결 안내](docs/REPORT_MAPPING.md)

## 결과 파일 주의

실험 중 만들어지는 SQLite DB 파일은 로컬 실험 자료입니다. CSV, JSON, PNG 결과 파일은 현재 CLI가 자동 저장하지 않으며, `--show-plots`도 그래프를 화면에 표시할 뿐 파일로 저장하지 않습니다. 직접 만든 DB, CSV, JSON, PNG, 그래프, 스크린샷은 저장소에 커밋하지 말고 보고서에는 표, 그림, 캡처 형태로 옮겨 사용하세요.
