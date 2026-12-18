(function () {
  const textarea = document.getElementById('codeEditor');
  if (!textarea || typeof CodeMirror === 'undefined') return;

  const isDark = () => document.documentElement.getAttribute('data-theme') !== 'light';
  const editor = CodeMirror.fromTextArea(textarea, {
    mode: 'python',
    theme: isDark() ? 'dracula' : 'default',
    lineNumbers: true,
    indentUnit: 4,
    tabSize: 4,
    indentWithTabs: false,
    lineWrapping: true,
  });

  window.addEventListener('sm-theme-change', () => {
    editor.setOption('theme', isDark() ? 'dracula' : 'default');
  });

  const initialPythonCode = editor.getValue();
  const langSelect = document.getElementById('langSelect');
  const filenameEl = document.getElementById('editorFilename');
  const langsMeta = window.LANGUAGES_META || {};

  function getDraftKey(lang) {
    return `sm-draft-problem-${window.PROBLEM_ID}-${lang}`;
  }

  function loadLanguage(lang) {
    const meta = langsMeta[lang] || { filename: 'main.py', cm_mode: 'python', starter: initialPythonCode };
    if (filenameEl) filenameEl.textContent = meta.filename;
    editor.setOption('mode', meta.cm_mode);
    const saved = localStorage.getItem(getDraftKey(lang));
    if (saved !== null) {
      editor.setValue(saved);
    } else {
      editor.setValue(lang === 'python' ? initialPythonCode : meta.starter);
    }
  }

  loadLanguage(langSelect.value);

  langSelect.addEventListener('change', () => {
    loadLanguage(langSelect.value);
  });

  editor.on('change', () => {
    localStorage.setItem(getDraftKey(langSelect.value), editor.getValue());
  });

  document.getElementById('resetCode').addEventListener('click', () => {
    const lang = langSelect.value;
    const meta = langsMeta[lang] || { starter: initialPythonCode };
    localStorage.removeItem(getDraftKey(lang));
    editor.setValue(lang === 'python' ? initialPythonCode : meta.starter);
  });

  // Resizable panels
  const grid = document.getElementById('workspaceGrid');
  const paneLeft = document.getElementById('paneLeft');
  const paneCenter = document.getElementById('paneCenter');
  const paneRight = document.getElementById('paneRight');

  document.querySelectorAll('.resizer').forEach((resizer) => {
    resizer.addEventListener('mousedown', (e) => {
      e.preventDefault();
      const side = resizer.dataset.resize;
      const startX = e.clientX;
      const totalW = grid.getBoundingClientRect().width;
      const leftW = paneLeft.getBoundingClientRect().width;
      const rightW = paneRight.getBoundingClientRect().width;

      function onMove(ev) {
        const dx = ev.clientX - startX;
        if (side === 'left') {
          const newLeft = Math.max(240, Math.min(totalW * 0.5, leftW + dx));
          const leftPct = (newLeft / totalW) * 100;
          const rightPct = (rightW / totalW) * 100;
          paneLeft.style.width = `${leftPct}%`;
          paneCenter.style.width = `${Math.max(25, 100 - leftPct - rightPct)}%`;
        } else {
          const newRight = Math.max(240, Math.min(totalW * 0.5, rightW - dx));
          const rightPct = (newRight / totalW) * 100;
          const leftPct = (leftW / totalW) * 100;
          paneRight.style.width = `${rightPct}%`;
          paneCenter.style.width = `${Math.max(25, 100 - leftPct - rightPct)}%`;
        }
        editor.refresh();
      }

      function onUp() {
        window.removeEventListener('mousemove', onMove);
        window.removeEventListener('mouseup', onUp);
      }

      window.addEventListener('mousemove', onMove);
      window.addEventListener('mouseup', onUp);
    });
  });

  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const verdictBadge = document.getElementById('verdictBadge');
  const runtimeInfo = document.getElementById('runtimeInfo');
  const judgeOutput = document.getElementById('judgeOutput');
  const sampleCasesList = document.getElementById('sampleCasesList');
  const fullResultLink = document.getElementById('fullResultLink');
  const statusBadge = document.getElementById('judgeStatusBadge');

  let latestSubmissionId = null;
  let lastDiagnostic = '';

  window.getEditorCode = () => editor.getValue();
  window.getLastJudgeDiagnostic = () => lastDiagnostic;
  window.getLatestSubmissionId = () => latestSubmissionId;

  function renderVerdict(data) {
    const v = data.verdict || 'Unknown';
    verdictBadge.textContent = v;
    verdictBadge.className = `verdict ${v.toLowerCase().replace(/\s+/g, '-')}`;
    const rt = data.runtime_ms !== undefined && data.runtime_ms !== null ? `${data.runtime_ms} ms` : '—';
    const testsStr = data.tests_total ? `${data.tests_passed}/${data.tests_total} tests passed` : '';
    runtimeInfo.textContent = [testsStr, `Runtime: ${rt}`].filter(Boolean).join(' · ');
    judgeOutput.textContent = data.output || data.message || '';
    lastDiagnostic = `${v}: ${judgeOutput.textContent}`;

    sampleCasesList.innerHTML = '';
    if (Array.isArray(data.cases) && data.cases.length) {
      data.cases.forEach((c) => {
        if (c.hidden) return;
        const div = document.createElement('div');
        div.className = 'sample-box';
        div.innerHTML = `
          <div style="display:flex;justify-content:space-between;margin-bottom:0.35rem;">
            <b>Sample #${c.case}</b>
            <span class="verdict ${c.passed ? 'accepted' : 'wrong-answer'}">${c.passed ? 'Passed' : 'Failed'}</span>
          </div>
          <div class="sample-label">Input</div><pre></pre>
          <div class="sample-label">Expected</div><pre></pre>
          <div class="sample-label">Actual</div><pre></pre>
        `;
        const pres = div.querySelectorAll('pre');
        pres[0].textContent = c.input;
        pres[1].textContent = c.expected;
        pres[2].textContent = c.actual;
        sampleCasesList.appendChild(div);
      });
    }
  }

  async function pollSubmission(id) {
    for (let i = 0; i < 30; i++) {
      await new Promise((r) => setTimeout(r, 1000));
      const res = await fetch(`/api/submissions/${id}`);
      if (!res.ok) break;
      const d = await res.json();
      renderVerdict(d);
      if (d.verdict !== 'Pending') {
        statusBadge.textContent = 'Finished';
        fullResultLink.hidden = false;
        fullResultLink.href = `/submission/${id}`;
        return;
      }
    }
  }

  async function executeCode(endpoint, label) {
    statusBadge.textContent = `${label}...`;
    verdictBadge.textContent = 'Running...';
    verdictBadge.className = 'verdict pending';
    judgeOutput.textContent = 'Executing your code in isolated judge...';
    sampleCasesList.innerHTML = '';
    fullResultLink.hidden = true;

    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
        body: JSON.stringify({
          problem_id: window.PROBLEM_ID,
          language: document.getElementById('langSelect').value,
          code: editor.getValue(),
        }),
      });
      const d = await res.json();
      if (!res.ok) {
        verdictBadge.textContent = 'Error';
        verdictBadge.className = 'verdict wrong-answer';
        judgeOutput.textContent = d.error || 'Submission failed.';
        statusBadge.textContent = 'Error';
        return;
      }
      if (d.submission_id) {
        latestSubmissionId = d.submission_id;
        fullResultLink.hidden = false;
        fullResultLink.href = `/submission/${d.submission_id}`;
      }
      renderVerdict(d);
      statusBadge.textContent = d.status === 'queued' ? 'Queued' : 'Finished';
      if (d.status === 'queued' && d.submission_id) {
        pollSubmission(d.submission_id);
      }
    } catch (err) {
      verdictBadge.textContent = 'Connection Error';
      verdictBadge.className = 'verdict wrong-answer';
      judgeOutput.textContent = 'Could not reach Flask backend.';
      statusBadge.textContent = 'Offline';
    }
  }

  document.getElementById('runSamplesBtn').addEventListener('click', () => {
    executeCode('/api/submissions/run', 'Running samples');
  });
  document.getElementById('submitCodeBtn').addEventListener('click', () => {
    executeCode('/api/submissions/submit', 'Submitting');
  });

  // --- Proctoring: Block Copy/Cut/Paste, Detect Tab Switching, Centered Safe->Danger Modal ---
  const proctorAlert = document.getElementById('proctorAlert');
  const proctorMeterPill = document.getElementById('proctorMeterPill');
  const proctorMeterText = document.getElementById('proctorMeterText');
  const proctorModal = document.getElementById('proctorModal');
  const proctorModalCard = document.getElementById('proctorModalCard');
  const proctorModalBadge = document.getElementById('proctorModalBadge');
  const proctorModalMsg = document.getElementById('proctorModalMsg');
  const proctorReadingLabel = document.getElementById('proctorReadingLabel');
  const proctorRemainingLabel = document.getElementById('proctorRemainingLabel');
  const proctorProgressFill = document.getElementById('proctorProgressFill');
  const closeProctorModalBtn = document.getElementById('closeProctorModalBtn');

  let tabViolations = window.INITIAL_VIOLATIONS || 0;
  let lastViolationTime = 0;

  function getRiskState(count) {
    if (count <= 1) return { cls: 'safe', label: count === 0 ? 'SAFE' : 'LOW RISK', color: '#10b981' };
    if (count <= 3) return { cls: 'warn', label: 'WARNING', color: '#f2ea10' };
    return { cls: 'danger', label: 'DANGER', color: '#ef4444' };
  }

  function updateMeterUI(count) {
    const state = getRiskState(count);
    const pct = Math.min(100, (count / 5) * 100);
    const remaining = Math.max(0, 5 - count);

    if (proctorMeterPill && proctorMeterText) {
      proctorMeterPill.className = `proctor-meter-pill ${state.cls}`;
      proctorMeterText.textContent = `${state.label} · ${count}/5 Violations`;
    }
    if (proctorModalBadge) {
      proctorModalBadge.textContent = `${state.label} READING`;
      proctorModalBadge.style.background = `${state.color}26`;
      proctorModalBadge.style.color = state.color;
    }
    if (proctorModalCard) {
      proctorModalCard.style.borderColor = state.color;
    }
    if (proctorReadingLabel) proctorReadingLabel.textContent = `Violation Reading: ${count} / 5`;
    if (proctorRemainingLabel) proctorRemainingLabel.textContent = `${remaining} chance${remaining === 1 ? '' : 's'} left`;
    if (proctorProgressFill) {
      proctorProgressFill.style.width = `${pct}%`;
      proctorProgressFill.style.background = state.color;
    }
  }

  function showProctorPopup(msg, count) {
    updateMeterUI(count);
    if (proctorAlert) {
      proctorAlert.textContent = `${msg} (${count}/5 violations)`;
      proctorAlert.hidden = false;
    }
    if (proctorModal && proctorModalMsg) {
      proctorModalMsg.textContent = msg;
      proctorModal.hidden = false;
    }
  }

  if (closeProctorModalBtn && proctorModal) {
    closeProctorModalBtn.addEventListener('click', () => {
      proctorModal.hidden = true;
    });
  }

  updateMeterUI(tabViolations);
  if (tabViolations > 0 && proctorAlert) {
    proctorAlert.textContent = `Proctoring Notice: ${tabViolations}/5 violations recorded. At 5 violations this problem will be permanently locked.`;
    proctorAlert.hidden = false;
  }

  async function recordViolation(reason) {
    const now = Date.now();
    if (now - lastViolationTime < 600) return;
    lastViolationTime = now;

    try {
      const res = await fetch(`/api/problems/${window.PROBLEM_ID}/violation`, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
        body: JSON.stringify({ reason }),
      });
      if (!res.ok) return;
      const d = await res.json();
      tabViolations = d.violations;
      if (d.is_locked) {
        showProctorPopup('5/5 violations reached! This problem is now permanently locked for your account.', tabViolations);
        document.getElementById('runSamplesBtn').disabled = true;
        document.getElementById('submitCodeBtn').disabled = true;
        setTimeout(() => window.location.reload(), 1200);
      } else {
        showProctorPopup(reason, tabViolations);
      }
    } catch (err) {
      tabViolations += 1;
      showProctorPopup(reason, tabViolations);
    }
  }

  const workspaceGrid = document.getElementById('workspaceGrid');
  if (workspaceGrid) {
    ['copy', 'cut', 'paste', 'contextmenu'].forEach((evtName) => {
      workspaceGrid.addEventListener(evtName, (e) => {
        e.preventDefault();
        recordViolation('Copy, cut, and paste are not allowed in the coding sandbox.');
      });
    });
  }

  editor.on('beforeChange', (cm, change) => {
    if (change.origin === 'paste') {
      change.cancel();
      recordViolation('Pasting code is not allowed in the coding sandbox.');
    }
  });

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      recordViolation('Tab switching is not allowed in the coding sandbox!');
    }
  });

  window.addEventListener('blur', () => {
    recordViolation('Leaving the coding sandbox window is not allowed!');
  });

  // Live Date & Time Clock in Sandbox
  const clockEl = document.getElementById('sandboxClock');
  if (clockEl) {
    const updateClock = () => {
      const now = new Date();
      clockEl.textContent = now.toLocaleString(undefined, {
        day: '2-digit', month: 'short', year: 'numeric',
        hour: '2-digit', minute: '2-digit', second: '2-digit',
      });
    };
    updateClock();
    setInterval(updateClock, 1000);
  }

  // Sandbox Problem Selection Sidebar
  const problemSidebar = document.getElementById('sandboxProblemSidebar');
  const toggleSidebarBtn = document.getElementById('toggleProblemSidebarBtn');
  const closeSidebarBtn = document.getElementById('closeProblemSidebarBtn');
  const sidebarSearch = document.getElementById('sidebarSearchInput');
  const sidebarDiff = document.getElementById('sidebarDiffFilter');

  if (toggleSidebarBtn && problemSidebar) {
    toggleSidebarBtn.addEventListener('click', () => {
      problemSidebar.hidden = !problemSidebar.hidden;
    });
  }
  if (closeSidebarBtn && problemSidebar) {
    closeSidebarBtn.addEventListener('click', () => {
      problemSidebar.hidden = true;
    });
  }
  const sidebarListEl = document.getElementById('sidebarProblemList');
  const originalSidebarItems = sidebarListEl ? Array.from(sidebarListEl.querySelectorAll('.sidebar-problem-item')) : [];

  function sidebarLevenshtein(a, b) {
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

  function scoreSidebarItem(item, query) {
    if (!query) return 0;
    const title = (item.dataset.title || '').toLowerCase();
    const fullText = item.textContent.toLowerCase();
    if (title.startsWith(query)) return 100;
    if (title.includes(query)) return 80;
    if (fullText.includes(query)) return 65;

    const queryWords = query.split(/\s+/).filter(Boolean);
    const targetWords = fullText.split(/\s+/).filter(Boolean);
    let score = 0;
    for (const qw of queryWords) {
      let best = 0;
      for (const tw of targetWords) {
        if (tw.includes(qw)) {
          best = Math.max(best, 55);
        } else if (qw.length >= 3) {
          const dist = sidebarLevenshtein(qw, tw.slice(0, Math.max(qw.length, tw.length)));
          const maxAllowed = qw.length <= 4 ? 1 : 2;
          if (dist <= maxAllowed) best = Math.max(best, 45 - dist * 10);
        }
      }
      if (best === 0) return -1;
      score += best;
    }
    return score;
  }

  function filterSidebarProblems() {
    if (!sidebarListEl) return;
    const q = (sidebarSearch?.value || '').trim().toLowerCase();
    const diff = sidebarDiff?.value || '';

    const matched = originalSidebarItems
      .filter((item) => !diff || item.dataset.diff === diff)
      .map((item) => ({ item, score: scoreSidebarItem(item, q) }))
      .filter((entry) => entry.score >= 0);

    if (q) {
      matched.sort((a, b) => b.score - a.score);
    }

    sidebarListEl.innerHTML = '';
    if (!matched.length) {
      const empty = document.createElement('p');
      empty.className = 'muted';
      empty.style.fontSize = '0.84rem';
      empty.textContent = 'No matching problems found.';
      sidebarListEl.appendChild(empty);
    } else {
      matched.forEach((entry) => {
        entry.item.style.display = 'flex';
        sidebarListEl.appendChild(entry.item);
      });
    }
  }
  if (sidebarSearch) sidebarSearch.addEventListener('input', filterSidebarProblems);
  if (sidebarDiff) sidebarDiff.addEventListener('change', filterSidebarProblems);

  // Prevent navigating back via browser Back button while in coding sandbox
  history.pushState(null, '', location.href);
  window.addEventListener('popstate', () => {
    history.pushState(null, '', location.href);
    showProctorPopup('Navigating back is disabled inside the proctored coding sandbox.', tabViolations);
  });
})();
