(function () {
  const csrf = document.querySelector('meta[name="csrf-token"]').content;

  // 1. Admin Analytics Charts
  async function loadAdminCharts() {
    if (typeof Chart === 'undefined') return;
    try {
      const res = await fetch('/api/admin/analytics');
      if (!res.ok) return;
      const data = await res.json();

      const verdictCanvas = document.getElementById('adminVerdictChart');
      if (verdictCanvas) {
        const labels = data.verdicts.labels.length ? data.verdicts.labels : ['No submissions yet'];
        const counts = data.verdicts.counts.length ? data.verdicts.counts : [1];
        new Chart(verdictCanvas, {
          type: 'doughnut',
          data: {
            labels,
            datasets: [{
              data: counts,
              backgroundColor: ['#10b981', '#ef4444', '#f2ea10', '#62a7ea', '#8b5cf6'],
              borderWidth: 0,
            }],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { position: 'right', labels: { color: '#94a3b8' } } },
          },
        });
      }

      const diffCanvas = document.getElementById('adminDifficultyChart');
      if (diffCanvas) {
        new Chart(diffCanvas, {
          type: 'bar',
          data: {
            labels: data.difficulties.labels,
            datasets: [{
              label: 'Published Problems',
              data: data.difficulties.counts,
              backgroundColor: ['#62a7ea', '#f2ea10', '#ef4444'],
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

      const lockedCanvas = document.getElementById('adminLockedBarChart');
      if (lockedCanvas && data.locked_by_problem) {
        const hasLocked = data.locked_by_problem.labels.length > 0;
        const lLabels = hasLocked ? data.locked_by_problem.labels : ['No Locked Problems'];
        const lCounts = hasLocked ? data.locked_by_problem.counts : [0];
        // Golden-angle HSL generator guarantees a unique, non-repeating color per problem
        const uniqueColors = hasLocked
          ? lLabels.map((_, idx) => `hsl(${Math.round((idx * 137.508) % 360)}, 78%, 56%)`)
          : ['#10b981'];

        new Chart(lockedCanvas, {
          type: 'bar',
          data: {
            labels: lLabels,
            datasets: [{
              label: 'Locked Students',
              data: lCounts,
              backgroundColor: uniqueColors,
              borderColor: '#0C1B48',
              borderWidth: 1.5,
              barPercentage: 1.0,
              categoryPercentage: 0.96,
              borderRadius: 4,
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
    } catch (err) {
      console.error('Admin chart error:', err);
    }
  }

  loadAdminCharts();

  // 2. Grok AI Problem Generator
  const genBtn = document.getElementById('aiGenerateBtn');
  const statusEl = document.getElementById('aiGenerateStatus');
  if (genBtn) {
    genBtn.addEventListener('click', async () => {
      const topic = document.getElementById('aiTopic').value.trim();
      const difficulty = document.getElementById('aiDifficulty').value;
      const idea = document.getElementById('aiIdea').value.trim();
      if (!idea) {
        statusEl.textContent = 'Please enter a problem idea first.';
        return;
      }

      genBtn.disabled = true;
      statusEl.textContent = 'Generating problem draft with AI...';

      try {
        const res = await fetch('/api/admin/ai-generate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
          body: JSON.stringify({ topic, difficulty, idea }),
        });
        const d = await res.json();
        if (!res.ok) {
          statusEl.textContent = d.error || 'Failed to generate draft.';
          genBtn.disabled = false;
          return;
        }
        statusEl.textContent = `Draft #${d.draft_id} ("${d.title}") created! Reloading to review...`;
        setTimeout(() => window.location.reload(), 700);
      } catch (err) {
        statusEl.textContent = 'Network error while contacting AI generator.';
        genBtn.disabled = false;
      }
    });
  }

  // 3. Admin Real-Time Lock/Unlock Chat Modal + Grok AI Reply
  const chatModal = document.getElementById('adminLockChatModal');
  const chatTitle = document.getElementById('adminChatTitle');
  const chatBox = document.getElementById('adminLockChatBox');
  const chatInput = document.getElementById('adminLockChatInput');
  const chatSendBtn = document.getElementById('adminLockChatSendBtn');
  const aiDraftBtn = document.getElementById('adminAiDraftReplyBtn');
  const closeChatBtn = document.getElementById('closeAdminChatBtn');
  let activeProgressId = null;
  let adminPollTimer = null;

  async function refreshAdminChat() {
    if (!activeProgressId) return;
    try {
      const res = await fetch(`/api/lock-chat/${activeProgressId}`);
      if (!res.ok) return;
      const d = await res.json();
      chatBox.innerHTML = '';
      if (!d.messages.length) {
        chatBox.innerHTML = '<div class="chat-msg ai">No messages from this student yet.</div>';
      } else {
        d.messages.forEach((m) => {
          const div = document.createElement('div');
          div.className = `chat-msg ${m.sender_role === 'admin' ? 'user' : 'ai'}`;
          div.textContent = `[${m.created_at}] ${m.sender_name}: ${m.message}`;
          chatBox.appendChild(div);
        });
        chatBox.scrollTop = chatBox.scrollHeight;
      }
    } catch (e) {}
  }

  document.querySelectorAll('.open-lock-chat-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      activeProgressId = btn.dataset.progressId;
      chatTitle.textContent = `${btn.dataset.student} · ${btn.dataset.problem}`;
      chatModal.hidden = false;
      refreshAdminChat();
      if (adminPollTimer) clearInterval(adminPollTimer);
      adminPollTimer = setInterval(refreshAdminChat, 3000);
    });
  });

  if (closeChatBtn) {
    closeChatBtn.addEventListener('click', () => {
      chatModal.hidden = true;
      activeProgressId = null;
      if (adminPollTimer) clearInterval(adminPollTimer);
    });
  }

  if (chatSendBtn) {
    chatSendBtn.addEventListener('click', async () => {
      const text = chatInput.value.trim();
      if (!text || !activeProgressId) return;
      chatInput.value = '';
      await fetch(`/api/lock-chat/${activeProgressId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
        body: JSON.stringify({ message: text }),
      });
      refreshAdminChat();
    });
  }

  if (aiDraftBtn) {
    aiDraftBtn.addEventListener('click', async () => {
      if (!activeProgressId) return;
      aiDraftBtn.disabled = true;
      aiDraftBtn.textContent = 'Drafting with AI...';
      try {
        const res = await fetch(`/api/admin/lock-chat/${activeProgressId}/ai-reply`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
        });
        const d = await res.json();
        if (d.reply) chatInput.value = d.reply;
      } finally {
        aiDraftBtn.disabled = false;
        aiDraftBtn.textContent = '✦ Draft Reply with Grok AI';
      }
    });
  }
})();
