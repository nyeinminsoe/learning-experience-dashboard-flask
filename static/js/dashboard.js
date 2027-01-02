const PALETTE = {
  ink: '#1D2226',
  spruce: '#234E42',
  rust: '#A84A28',
  slate: '#5A656E',
  border: '#D5CEBF',
  sand: '#C9B99B'
};

let catChart, weekChart, quadChart, ratingChart;

function buildQuery() {
      const params = new URLSearchParams({
        week_min: document.getElementById('weekMin').value,
        week_max: document.getElementById('weekMax').value,
        exclude_marathon: document.getElementById('excludeMarathon').checked ? 'true' : 'false'
      });
      const cat = document.getElementById('catSelect').value;
      if (cat && cat !== 'All') params.set('category', cat);
      const q = document.getElementById('searchInput').value.trim();
      if (q) params.set('q', q);
      return params.toString();
    }

async function fetchJson(url) {
      const res = await fetch(url, { cache: 'no-store' });
      if (!res.ok) throw new Error(`${url} -> HTTP ${res.status}`);
      return res.json();
    }

    async function initMeta() {
      const meta = await fetchJson('/api/meta');
      document.getElementById('dateRange').textContent =
        `${meta.date_min} to ${meta.date_max} · Weeks ${meta.week_min}–${meta.week_max}`;
      const sel = document.getElementById('catSelect');
      sel.innerHTML = '<option value="All">All categories</option>';
      const uniqueCats = [...new Set(meta.categories)].filter(c => c && c !== 'All');
      uniqueCats.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c; opt.textContent = c;
        sel.appendChild(opt);
      });
      document.getElementById('weekMin').value = meta.week_min;
      document.getElementById('weekMax').value = meta.week_max;
    }

function destroyCharts() {
  [catChart, weekChart, quadChart, ratingChart].forEach(c => c && c.destroy());
}

async function refreshAll() {
  const qs = buildQuery();
  try {
    const [summary, cats, weekly, tasks] = await Promise.all([
      fetchJson(`/api/summary?${qs}`),
      fetchJson(`/api/categories?${qs}`),
      fetchJson(`/api/weekly?${qs}`),
      fetchJson(`/api/tasks?${qs}`),
    ]);

    document.getElementById('kpiHours').textContent = `${summary.total_hours} hr`;
    document.getElementById('kpiTimed').textContent = `${summary.timed_count} timed entries`;
    document.getElementById('kpiTasks').textContent = summary.task_count;
    document.getElementById('kpiMedian').textContent = `median ${summary.median_hours} hr · mean ${summary.avg_hours} hr`;
    document.getElementById('kpiEnjoy').textContent = summary.avg_enjoyment;
    document.getElementById('kpiStress').textContent = summary.avg_stress;
    document.getElementById('kpiSat').textContent = summary.avg_satisfaction;

    destroyCharts();

    catChart = new Chart(document.getElementById('catChart'), {
      type: 'bar',
      data: {
        labels: cats.map(d => d.task_cat),
        datasets: [{
          label: 'Total Hours',
          data: cats.map(d => d.total_hrs),
          backgroundColor: PALETTE.spruce,
          borderRadius: 3
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { grid: { color: PALETTE.border } }, y: { grid: { display: false } } }
      }
    });

    weekChart = new Chart(document.getElementById('weekChart'), {
      type: 'bar',
      data: {
        labels: weekly.map(d => `W${d.week}`),
        datasets: [
          {
            type: 'bar',
            label: 'Hours',
            data: weekly.map(d => d.total_hrs),
            backgroundColor: 'rgba(35, 78, 66, 0.28)',
            borderColor: PALETTE.spruce,
            borderWidth: 1,
            yAxisID: 'y'
          },
          {
            type: 'line',
            label: 'Satisfaction',
            data: weekly.map(d => d.avg_sat),
            borderColor: PALETTE.spruce,
            backgroundColor: PALETTE.spruce,
            tension: 0.25,
            yAxisID: 'y1'
          },
          {
            type: 'line',
            label: 'Stress',
            data: weekly.map(d => d.avg_stress),
            borderColor: PALETTE.rust,
            backgroundColor: PALETTE.rust,
            tension: 0.25,
            yAxisID: 'y1'
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: { position: 'left', title: { display: true, text: 'Hours' }, grid: { color: PALETTE.border } },
          y1: { position: 'right', min: 0, max: 10, title: { display: true, text: 'Score (0–10)' }, grid: { display: false } }
        }
      }
    });

    quadChart = new Chart(document.getElementById('quadChart'), {
      type: 'bubble',
      data: {
        datasets: cats.map((d, i) => ({
          label: d.task_cat,
          data: [{ x: d.avg_stress, y: d.avg_enjoy, r: Math.max(6, Math.sqrt(d.total_hrs) * 2.6) }],
          backgroundColor: i % 2 === 0 ? 'rgba(35, 78, 66, 0.65)' : 'rgba(168, 74, 40, 0.60)',
          borderColor: PALETTE.ink,
          borderWidth: 1
        }))
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { min: 2, max: 7, title: { display: true, text: 'Avg Stress Level' }, grid: { color: PALETTE.border } },
          y: { min: 4, max: 8.5, title: { display: true, text: 'Avg Enjoyment Level' }, grid: { color: PALETTE.border } }
        }
      }
    });

    ratingChart = new Chart(document.getElementById('ratingChart'), {
      type: 'bar',
      data: {
        labels: cats.map(d => d.task_cat),
        datasets: [
          { label: 'Enjoyment', data: cats.map(d => d.avg_enjoy), backgroundColor: PALETTE.slate },
          { label: 'Stress', data: cats.map(d => d.avg_stress), backgroundColor: PALETTE.rust },
          { label: 'Satisfaction', data: cats.map(d => d.avg_sat), backgroundColor: PALETTE.spruce }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: { min: 0, max: 10, grid: { color: PALETTE.border } },
          x: { ticks: { autoSkip: false, maxRotation: 30, minRotation: 15 }, grid: { display: false } }
        }
      }
    });

    const tbody = document.getElementById('taskBody');
    tbody.innerHTML = tasks.map(t => `
      <tr>
        <td>${t.id}</td>
        <td>${t.date_str}</td>
        <td>${t.week}</td>
        <td><span class="badge">${t.task_cat}</span></td>
        <td>${t.tasks}</td>
        <td>${t.se_hrs !== null ? t.se_hrs : '—'}</td>
        <td>${t.personal_enjoyment}</td>
        <td>${t.stress_level}</td>
        <td>${t.satisfaction_level}</td>
      </tr>
    `).join('');
  } catch (err) {
    console.error('refreshAll failed:', err);
  }
}

['catSelect', 'weekMin', 'weekMax', 'excludeMarathon'].forEach(id => {
  document.getElementById(id).addEventListener('change', refreshAll);
});
document.getElementById('searchInput').addEventListener('input', refreshAll);

initMeta().then(refreshAll).catch(err => console.error('Dashboard init failed:', err));
