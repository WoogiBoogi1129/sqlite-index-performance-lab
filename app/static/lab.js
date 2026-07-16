const experiments = [
  {
    query_name: "author_lookup",
    label: "작성자 검색",
    title: "결과가 적은 작성자 검색에서 인덱스가 빛나는가",
    question: "특정 작성자의 질문처럼 결과가 적은 조건에서 단일 인덱스가 조회 시간을 줄이는지 확인합니다.",
    expected: "single_index와 over_indexed는 idx_questions_author를 사용한 SEARCH가 나올 가능성이 큽니다.",
  },
  {
    query_name: "status_lookup",
    label: "상태 검색",
    title: "결과가 많은 상태 검색에서도 인덱스가 유리한가",
    question: "answered처럼 많은 행이 matching되는 낮은 선택도 조건에서 인덱스 효과가 제한되는지 확인합니다.",
    expected: "결과 행이 많으면 인덱스를 사용해도 실제 조회 시간 차이가 작을 수 있습니다.",
  },
  {
    query_name: "date_range",
    label: "날짜 범위 검색",
    title: "날짜 범위 조건은 어떤 인덱스를 타는가",
    question: "created_at 범위 검색에서 날짜 관련 인덱스가 있는 전략과 없는 전략을 비교합니다.",
    expected: "over_indexed는 idx_questions_created를 사용할 수 있고, 복합 인덱스는 상황에 따라 다르게 쓰일 수 있습니다.",
  },
  {
    query_name: "subject_date_range",
    label: "과목+날짜 검색",
    title: "과목+날짜 검색에서 복합 인덱스가 필요한 순간",
    question: "subject와 created_at을 함께 쓰는 쿼리에서 (subject, created_at) 복합 인덱스의 효과를 봅니다.",
    expected: "composite_index와 over_indexed가 idx_questions_subject_created를 사용한 SEARCH를 보일 가능성이 큽니다.",
  },
  {
    query_name: "recent_subject_questions",
    label: "최근 질문 정렬",
    title: "최근 질문 정렬: 필터링과 정렬을 함께 보는 쿼리",
    question: "특정 과목의 최근 질문 50개를 찾을 때 복합 인덱스가 정렬 비용에도 영향을 주는지 확인합니다.",
    expected: "복합 인덱스가 subject 필터와 created_at 정렬을 함께 도울 수 있습니다.",
  },
];

let selectedExperiment = experiments[3];

const experimentList = document.querySelector("#experiment-list");
const title = document.querySelector("#experiment-title");
const question = document.querySelector("#experiment-question");
const expected = document.querySelector("#experiment-expected");
const statusLabel = document.querySelector("#run-status");
const runButton = document.querySelector("#run-button");
const scaleButton = document.querySelector("#scale-button");
const rowCount = document.querySelector("#row-count");
const repeats = document.querySelector("#repeats");
const warmups = document.querySelector("#warmups");
const resultCount = document.querySelector("#result-count");
const resultsBody = document.querySelector("#results-body");
const scaleCount = document.querySelector("#scale-count");
const scaleBody = document.querySelector("#scale-body");
const latencyChart = document.querySelector("#latency-chart");
const costChart = document.querySelector("#cost-chart");
const takeaway = document.querySelector("#takeaway");

function formatMs(value) {
  return `${Number(value).toFixed(3)} ms`;
}

function formatMb(value) {
  return `${Number(value).toFixed(2)} MB`;
}

function formatSpeedup(value) {
  return value === null || value === undefined ? "n/a" : `${Number(value).toFixed(2)}x`;
}

function planClass(summary) {
  return String(summary).startsWith("SCAN") ? "scan" : "";
}

function usedIndexes(row) {
  return row.used_indexes && row.used_indexes.length ? row.used_indexes.join(", ") : "-";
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
    const rawPlan = row.query_plan_raw.join("\n");
    tr.innerHTML = `
      <td><strong>${row.strategy}</strong></td>
      <td>${formatMs(row.median_ms)}</td>
      <td>${formatMs(row.p95_ms)}</td>
      <td>${formatMs(row.insert_median_ms)}</td>
      <td>${formatMs(row.insert_p95_ms)}</td>
      <td>${formatMb(row.database_mb)}</td>
      <td>
        <details title="${rawPlan}">
          <summary><span class="plan ${planClass(row.query_plan_summary)}">${row.query_plan_summary}</span></summary>
          <pre>${rawPlan}</pre>
        </details>
      </td>
      <td>${usedIndexes(row)}</td>
      <td>${row.result_count.toLocaleString("ko-KR")}</td>
    `;
    resultsBody.appendChild(tr);
  }
  resultCount.textContent = `${results.length}개 전략 비교`;
}

function renderScaleTable(results) {
  scaleBody.innerHTML = "";
  for (const row of results) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${row.row_count.toLocaleString("ko-KR")}</td>
      <td>${row.query_name}</td>
      <td><strong>${row.strategy}</strong></td>
      <td>${formatMs(row.median_ms)}</td>
      <td>${formatMs(row.p95_ms)}</td>
      <td>${formatSpeedup(row.speedup)}</td>
      <td><span class="plan ${planClass(row.query_plan_summary)}">${row.query_plan_summary}</span></td>
      <td>${usedIndexes(row)}</td>
      <td>${row.result_count.toLocaleString("ko-KR")}</td>
    `;
    scaleBody.appendChild(tr);
  }
  scaleCount.textContent = `${results.length}개 결과`;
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
    <p><strong>가장 빠른 전략:</strong> ${info.fastest_strategy}</p>
    <p><strong>SEARCH 전략:</strong> ${search}</p>
    <p><strong>SCAN 전략:</strong> ${scan}</p>
    <p><strong>삽입 중앙값이 가장 큰 전략:</strong> ${info.highest_insert_cost_strategy}</p>
    <p>${info.takeaway}</p>
  `;
}

async function runExperiment() {
  runButton.disabled = true;
  statusLabel.textContent = "전략 비교 실행 중";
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
    renderChart(costChart, data.results, "insert_median_ms", formatMs, "cost");
    renderTakeaway(data);
    statusLabel.textContent = "완료";
  } catch (error) {
    statusLabel.textContent = "오류";
    takeaway.textContent = `실험 실행에 실패했습니다: ${error.message}`;
  } finally {
    runButton.disabled = false;
  }
}

async function runScaleStudy() {
  scaleButton.disabled = true;
  statusLabel.textContent = "규모별 비교 실행 중";
  scaleCount.textContent = "실행 중";
  try {
    const response = await fetch("/benchmark/scale", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        row_counts: [10000, 50000, 100000],
        repeats: Math.min(Number(repeats.value), 10),
        warmups: Math.min(Number(warmups.value), 5),
        query_name: selectedExperiment.query_name,
      }),
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const data = await response.json();
    renderScaleTable(data.results);
    statusLabel.textContent = "완료";
  } catch (error) {
    statusLabel.textContent = "오류";
    scaleCount.textContent = "실패";
    takeaway.textContent = `규모별 비교에 실패했습니다: ${error.message}`;
  } finally {
    scaleButton.disabled = false;
  }
}

renderExperimentButtons();
runButton.addEventListener("click", runExperiment);
scaleButton.addEventListener("click", runScaleStudy);
runExperiment();
