# 실습 가이드

## Windows Miniconda 환경 만들기

Miniconda Prompt 또는 PowerShell에서 저장소 폴더로 이동한 뒤 실행합니다.

```bash
conda env create -f environment.yml
conda activate sqlite-index-lab
```

이미 환경을 만든 뒤 패키지만 다시 설치하려면 다음 명령을 사용합니다.

```bash
python -m pip install -r requirements.txt
```

## 저장소 clone

```bash
git clone https://github.com/WoogiBoogi1129/sqlite-index-performance-lab.git
cd sqlite-index-performance-lab
```

## 웹 실습 화면 열기

```bash
uvicorn app.main:app --reload
```

브라우저에서 `http://127.0.0.1:8000/lab`을 엽니다.

첫 실습은 다음 순서를 추천합니다.

1. `과목+날짜 검색`을 선택하고 `실험 실행`을 누릅니다.
2. `Plan`에서 `SCAN`과 `SEARCH`가 어떤 전략에 나오는지 봅니다.
3. `Median`, `P95`, `Insert`, `DB 크기`를 함께 비교합니다.
4. `작성자 검색`으로 바꾸어 단일 인덱스 효과를 확인합니다.
5. `답변 완료 검색`으로 바꾸어 결과가 많은 조건에서는 인덱스 효과가 제한될 수 있음을 확인합니다.

웹 실습 화면은 결과를 파일로 저장하지 않습니다. 새로 실행할 때마다 임시 DB를 만들고 요청이 끝나면 정리합니다.

## CLI 빠른 실험

```bash
python run_all.py --fast --cleanup
```

10,000행으로 빠르게 실행합니다. 처음 실습할 때 가장 추천하는 명령입니다.

## 기본 실험

```bash
python run_all.py --cleanup
```

100,000행으로 실행합니다. 컴퓨터 성능에 따라 시간이 더 걸릴 수 있습니다.

## full 실험

```bash
python run_all.py --full --cleanup
```

500,000행으로 실행합니다. 시간이 오래 걸릴 수 있으므로 빠른 실험과 기본 실험이 잘 되는지 확인한 뒤 실행하세요.

## 그래프 보기

```bash
python run_all.py --fast --show-plots --cleanup
```

그래프는 화면에만 표시되고 이미지 파일로 저장되지 않습니다. GUI가 없는 환경에서는 그래프 표시가 건너뛰어질 수 있습니다.

## Swagger 실행

```bash
uvicorn app.main:app --reload
```

브라우저에서 `http://127.0.0.1:8000/docs`를 열고 `POST /benchmark` 또는 `POST /explain`을 실행합니다.

## 자주 만나는 오류

`ModuleNotFoundError`가 나오면 현재 폴더가 저장소 루트인지 확인하고, `python -m pip install -r requirements.txt`를 다시 실행합니다.

`matplotlib` 그래프 창이 뜨지 않으면 `--show-plots` 없이 실험을 실행해도 됩니다. 성능 비교 표는 터미널에 그대로 출력됩니다.

실행 중 중단했다면 `.runtime/` 아래에 임시 DB가 남을 수 있습니다. 이 폴더는 Git에 올라가지 않으며, 다음 실행에서 새 임시 DB를 다시 만듭니다.
