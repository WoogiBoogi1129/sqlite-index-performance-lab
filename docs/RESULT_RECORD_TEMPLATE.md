# 결과 기록 양식

이 문서는 실험을 실행한 뒤 자신의 결과를 적는 빈 양식입니다. 숫자는 예시가 아니라 직접 실행한 결과로 채우세요.

## 1. 실행 정보

| 항목 | 기록 |
| --- | --- |
| 이름 |  |
| 실행 일시 |  |
| 운영체제 |  |
| CPU |  |
| Python 버전 |  |
| SQLite 버전 |  |
| Git commit SHA |  |
| 실행 명령 |  |
| seed |  |
| warmup 횟수 |  |
| 조회 반복 횟수 |  |
| 삽입 행 수 |  |

## 2. 데이터 규모별 speedup 표

동일 행 수, 동일 쿼리에서 `no_index Median ÷ 비교 전략 Median`으로 계산합니다.

| 행 수 | 작성자 단일 조회 `author_lookup` | 과목+날짜 복합 조회 `subject_date_range` | 최근 질문 복합 조회 `recent_subject_questions` | 상태 조회 `status_lookup` |
| --- | --- | --- | --- | --- |
| 10,000 |  |  |  |  |
| 50,000 |  |  |  |  |
| 100,000 |  |  |  |  |

## 3. 100,000행 세부 비교표

| 쿼리 | 기준 전략 | 비교 전략 | no_index Median | 비교 전략 Median | speedup | 실행 계획 변화 | 해석 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `author_lookup` | `no_index` |  |  |  |  |  |  |
| `subject_date_range` | `no_index` |  |  |  |  |  |  |
| `recent_subject_questions` | `no_index` |  |  |  |  |  |  |
| `status_lookup` | `no_index` |  |  |  |  |  |  |

## 4. 삽입 및 저장공간 표

| 전략 | Insert Median | Insert P95 | DB 크기 | no_index 대비 증가율 |
| --- | --- | --- | --- | --- |
| `no_index` |  |  |  |  |
| `single_index` |  |  |  |  |
| `composite_index` |  |  |  |  |
| `over_indexed` |  |  |  |  |

## 5. 관찰 기록

| 항목 | 기록 |
| --- | --- |
| 예상과 일치한 결과 |  |
| 예상과 달랐던 결과 |  |
| 이상값 |  |
| 원인 가설 |  |
| 재실험 여부 |  |

## 6. 보고서 문장 작성란

### 결과



### 해석



### 한계



### 결론


