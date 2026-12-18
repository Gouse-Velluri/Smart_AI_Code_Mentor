(function () {
  const form = document.getElementById('problemFilterForm');
  if (!form) return;

  form.querySelectorAll('select').forEach((sel) => {
    sel.addEventListener('change', () => form.submit());
  });

  const searchInput = form.querySelector('input[name="q"]');
  const tbody = document.querySelector('.data-table tbody');
  if (!searchInput || !tbody) return;

  const originalRows = Array.from(tbody.querySelectorAll('tr')).filter((tr) => tr.querySelector('a'));
  if (!originalRows.length) return;

  function levenshtein(a, b) {
    const m = a.length;
    const n = b.length;
    const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
    for (let i = 0; i <= m; i++) dp[i][0] = i;
    for (let j = 0; j <= n; j++) dp[0][j] = j;
    for (let i = 1; i <= m; i++) {
      for (let j = 1; j <= n; j++) {
        const cost = a[i - 1] === b[j - 1] ? 0 : 1;
        dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost);
      }
    }
    return dp[m][n];
  }

  function scoreMatch(row, query) {
    if (!query) return 0;
    const title = (row.cells[1]?.textContent || '').trim().toLowerCase();
    const topic = (row.cells[2]?.textContent || '').trim().toLowerCase();
    const text = `${title} ${topic}`;

    if (title.startsWith(query)) return 100;
    if (title.includes(query)) return 80;
    if (topic.includes(query)) return 65;

    // Multi-word or typo-tolerant matching
    const queryWords = query.split(/\s+/).filter(Boolean);
    const targetWords = text.split(/\s+/).filter(Boolean);
    let totalScore = 0;
    for (const qw of queryWords) {
      let bestWordScore = 0;
      for (const tw of targetWords) {
        if (tw.includes(qw)) {
          bestWordScore = Math.max(bestWordScore, 55);
        } else if (qw.length >= 3) {
          const dist = levenshtein(qw, tw.slice(0, Math.max(qw.length, tw.length)));
          const maxAllowed = qw.length <= 4 ? 1 : 2;
          if (dist <= maxAllowed) {
            bestWordScore = Math.max(bestWordScore, 45 - dist * 10);
          }
        }
      }
      if (bestWordScore === 0) return -1;
      totalScore += bestWordScore;
    }
    return totalScore;
  }

  const emptyRow = document.createElement('tr');
  emptyRow.innerHTML = '<td colspan="6" class="muted" style="text-align:center;padding:2rem;">No matching problems found.</td>';

  searchInput.addEventListener('input', () => {
    const q = searchInput.value.trim().toLowerCase();
    tbody.innerHTML = '';

    if (!q) {
      originalRows.forEach((r) => tbody.appendChild(r));
      return;
    }

    const scored = originalRows
      .map((r) => ({ row: r, score: scoreMatch(r, q) }))
      .filter((item) => item.score >= 0)
      .sort((a, b) => b.score - a.score);

    if (!scored.length) {
      tbody.appendChild(emptyRow);
    } else {
      scored.forEach((item) => tbody.appendChild(item.row));
    }
  });
})();
