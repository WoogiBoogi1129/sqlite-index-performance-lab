const experiments = [
  {
    query_name: "author_lookup",
    label: "작성자 검색",
    title: "작성자 검색: 결과가 적을 때 인덱스가 빛나는가",
    question: "특정 작성자의 질문처럼 결과가 적은 조건에서 단일 인덱스가 조회 시간을 줄이는지 확인합니다.",
    expected: "single_index와 over_indexed는 author_id 인덱스를 사용해 SEARCH가 나올 가능성이 큽니다.",
  },
  {
    query_name: "status_lookup",
    label: "답변 완료 검색",
    title: "답변 완료 검색: 결과가 많을 때도 인덱스가 유리한가",
    question: "answered처럼 많은 행이 matching되는 낮은 선택도 조건에서 인덱스 효과가 제한되는지 확인합니다.",
    expected: "결과 행이 많으면 인덱스를 사용해도 전체 시간을 크게 줄이지 못할 수 있습니다.",
  },
  {
    query_name: "date_range",
    label: "날짜 범위 검색",
    title: "날짜 범위 검색: 범위 조건은 어떤 인덱스를 쓰는가",
    question: "created_at 범위 검색에서 날짜 관련 인덱스가 있는 전략과 없는 전략을 비교합니다.",
    expected: "created_at 또는 복합 인덱스를 어떻게 쓰는지 실행 계획에서 확인합니다.",
  },
  {
    query_name: "subject_date_range",
    label: "과목+날짜 검색",
    title: "과목+날짜 검색: 복합 인덱스가 필요한 순간",
    question: "subject와 created_at을 함께 쓰는 쿼리에서 (subject, created_at) 복합 인덱스의 효과를 봅니다.",
    expected: "composite_index와 over_indexed가 복합 인덱스를 사용해 SEARCH가 나올 가능성이 큽니다.",
  },
  {
    query_name: "recent_subject_questions",
    label: "최근 질문 정렬",
    title: "최근 질문 정렬: 필터링과 정렬을 함께 볼 때",
    question: "특정 과목의 최근 질문 50개를 찾을 때 복합 인덱스가 정렬 비용에도 도움을 주는지 확인합니다.",
    expected: "복합 인덱스가 필터링과 정렬에 함께 영향을 줄 수 있습니다.",
  },
];

let selectedExperiment = experiments[3];

const experimentList = document.querySelector("#experiment-list");
const title = document.querySelector("#experiment-title");
const question = document.querySelector("#experiment-question");
const expected = document.querySelector("#experiment-expected");
const statusLabel = document.querySelector("#run-status");
const runButton = document.querySelector("#run-button");
const rowCount = document.querySelector("#row-count");
const repeats = document.querySelector("#repeats");
const warmups = document.querySelector("#warmups");
const resultCount = document.querySelector("#result-count");
const resultsBody = document.querySelector("#results-body");
const latencyChart = document.querySelector("#latency-chart");
const costChart = document.querySelector("#cost-chart");
const takeaway = document.querySelector("#takeaway");

function formatMs(value) {
  return `${Number(value).toFixed(3)} ms`;
}

function formatMb(value) {
  return `${Number(value).toFixed(2)} MB`;
}

function setExperiment(experiment) {
  selectedExperiment = experiment;
  title.textContent = experiment.title;
  question.textContent = experiment.question;
  expected.textContent = experiment.expected;
  for (const button of experimentList.querySelectorAll("button")) {
    button.classList.toggle("active", button.dataset.query === experiment.query_name);
  }
}

function renderExperimentButtons() {
  experimentList.innerHTML = "";
  for (const experiment of experiments) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "experiment-button";
    button.dataset.query = experiment.query_name;
    button.textContent = experiment.label;
    button.addEventListener("click", () => setExperiment(experiment));
    experimentList.appendChild(button);
  }
  setExperiment(selectedExperiment);
}

function renderTable(results) {
  resultsBody.innerHTML = "";
  for (const row of results) {
    const tr = document.createElement("tr");
    const plan = row.uses_search ? "SEARCH" : row.uses_scan ? "SCAN" : "OTHER";
    tr.innerHTML = `
      <td><strong>${row.strategy}</strong></td>
      <td>${formatMs(row.median_ms)}</td>
      <td>${formatMs(row.p95_ms)}</td>
      <td>${formatMs(row.insert_ms)}</td>
      <td>${formatMb(row.database_mb)}</td>
      <td><span class="plan ${plan === "SCAN" ? "scan" : ""}">${plan}</span></td>
      <td>${row.result_count.toLocaleString("ko-KR")}</td>
    `;
    resultsBody.appendChild(tr);
  }
  resultCount.textContent = `${results.length}개 전략 비교`;
}

function renderChart(container, results, field, formatter, className = "") {
  container.innerHTML = "";
  const max = Math.max(...results.map((row) => Number(row[field])), 0.000001);
  for (const row of results) {
    const line = document.createElement("div");
    line.className = "bar-row";
    const width = Math.max(2, (Number(row[field]) / max) * 100);
    line.innerHTML = `
      <span>${row.strategy}</span>
      <div class="bar-track"><div class="bar-fill ${className}" style="width: ${width}%"></div></div>
      <span>${formatter(row[field])}</span>
    `;
    container.appendChild(line);
  }
}

function renderTakeaway(data) {
  const info = data.interpretation;
  const search = info.search_strategies.length ? info.search_strategies.join(", ") : "없음";
  const scan = info.scan_strategies.length ? info.scan_strategies.join(", ") : "없음";
  takeaway.innerHTML = `
    <p><strong>가장 빠른 중앙값:</strong> ${info.fastest_strategy}</p>
    <p><strong>SEARCH 전략:</strong> ${search}</p>
    <p><strong>SCAN 전략:</strong> ${scan}</p>
    <p><strong>삽입 비용이 가장 큰 전략:</strong> ${info.highest_insert_cost_strategy}</p>
    <p>${info.takeaway}</p>
  `;
}

async function runExperiment() {
  runButton.disabled = true;
  statusLabel.textContent = "실행 중";
  try {
    const response = await fetch("/benchmark/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        row_count: Number(rowCount.value),
        repeats: Number(repeats.value),
        warmups: Number(warmups.value),
        query_name: selectedExperiment.query_name,
      }),
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const data = await response.json();
    renderTable(data.results);
    renderChart(latencyChart, data.results, "median_ms", formatMs);
    renderChart(costChart, data.results, "insert_ms", formatMs, "cost");
    renderTakeaway(data);
    statusLabel.textContent = "완료";
  } catch (error) {
    statusLabel.textContent = "오류";
    takeaway.textContent = `실험 실행에 실패했습니다: ${error.message}`;
  } finally {
    runButton.disabled = false;
  }
}

renderExperimentButtons();
runButton.addEventListener("click", runExperiment);
runExperiment();
