(function () {
  if (typeof Chart === 'undefined') return;

  function renderCharts() {
    const data = window.DASHBOARD_CHART_DATA;
    if (!data) return;

    const actCanvas = document.getElementById('activityChart');
    if (actCanvas && data.activity) {
      new Chart(actCanvas, {
        type: 'bar',
        data: {
          labels: data.activity.labels,
          datasets: [{
            label: 'Submissions',
            data: data.activity.counts,
            backgroundColor: 'rgba(98, 167, 234, 0.78)',
            borderColor: '#62a7ea',
            borderWidth: 1,
            borderRadius: 6,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { beginAtZero: true, ticks: { stepSize: 1, color: '#94a3b8' }, grid: { color: 'rgba(148,163,184,0.12)' } },
            x: { ticks: { color: '#94a3b8' }, grid: { display: false } },
          },
          plugins: { legend: { display: false } },
        },
      });
    }

    const topCanvas = document.getElementById('topicChart');
    if (topCanvas && data.topics) {
      const labels = data.topics.labels.length ? data.topics.labels : ['No solved topics yet'];
      const counts = data.topics.counts.length ? data.topics.counts : [0];
      new Chart(topCanvas, {
        type: 'bar',
        data: {
          labels,
          datasets: [{
            label: 'Solved Problems',
            data: counts,
            backgroundColor: '#f2ea10',
            borderRadius: 6,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { beginAtZero: true, ticks: { stepSize: 1, color: '#b6c8ee' }, grid: { color: 'rgba(148,163,184,0.12)' } },
            x: { ticks: { color: '#b6c8ee' }, grid: { display: false } },
          },
          plugins: { legend: { display: false } },
        },
      });
    }
  }

  renderCharts();
})();
