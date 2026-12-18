(function () {
  const csrf = document.querySelector('meta[name="csrf-token"]').content;

  function appendChat(box, role, text) {
    const div = document.createElement('div');
    div.className = `chat-msg ${role}`;
    div.textContent = text;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
    return div;
  }

  async function callMentor(endpoint, payload, box) {
    const loading = appendChat(box, 'ai', 'Grok AI is thinking...');
    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
        body: JSON.stringify(payload),
      });
      const d = await res.json();
      loading.textContent = d.answer || d.error || 'No response received.';
    } catch (err) {
      loading.textContent = 'Mentor service unavailable. Check server connection.';
    }
  }

  // 1. Workspace AI Mentor Panel
  const wsBox = document.getElementById('mentorChatBox');
  if (wsBox) {
    const getContext = () => ({
      problem: `${window.PROBLEM_TITLE || ''} — ${window.PROBLEM_TEXT || ''}`,
      code: window.getEditorCode ? window.getEditorCode() : '',
      diagnostic: window.getLastJudgeDiagnostic ? window.getLastJudgeDiagnostic() : '',
      submission_id: window.getLatestSubmissionId ? window.getLatestSubmissionId() : null,
      level: Number(document.getElementById('hintLevel').value || 1),
    });

    document.getElementById('getHintBtn').addEventListener('click', () => {
      const ctx = getContext();
      appendChat(wsBox, 'user', `Requesting Level ${ctx.level} Hint`);
      callMentor('/api/mentor/hint', ctx, wsBox);
    });

    document.getElementById('reviewCodeBtn').addEventListener('click', () => {
      const ctx = getContext();
      appendChat(wsBox, 'user', 'Review my code');
      callMentor('/api/mentor/review-code', ctx, wsBox);
    });

    document.getElementById('askMentorBtn').addEventListener('click', () => {
      const input = document.getElementById('mentorQuestion');
      const q = input.value.trim();
      if (!q) return;
      input.value = '';
      appendChat(wsBox, 'user', q);
      const ctx = getContext();
      ctx.question = q;
      callMentor('/api/mentor', ctx, wsBox);
    });

    document.getElementById('clearChatBtn').addEventListener('click', () => {
      wsBox.innerHTML = '<div class="chat-msg ai">Chat cleared. Ask for a hint or error explanation anytime!</div>';
    });

    const explainErrBtn = document.getElementById('explainErrorBtn');
    if (explainErrBtn) {
      explainErrBtn.addEventListener('click', () => {
        const ctx = getContext();
        appendChat(wsBox, 'user', 'Explain my error');
        callMentor('/api/mentor/explain-error', ctx, wsBox);
      });
    }
  }

  // 2. Standalone /mentor page
  const stBox = document.getElementById('standaloneChatBox');
  if (stBox) {
    const getStandalonePayload = () => ({
      code: document.getElementById('standaloneCode').value,
      question: document.getElementById('standaloneQuestion').value.trim(),
      level: Number(document.getElementById('standaloneHintLevel').value || 1),
    });

    document.getElementById('standaloneSendBtn').addEventListener('click', () => {
      const payload = getStandalonePayload();
      if (!payload.question && !payload.code.trim()) return;
      document.getElementById('standaloneQuestion').value = '';
      appendChat(stBox, 'user', payload.question || 'Help me with this code');
      callMentor('/api/mentor', payload, stBox);
    });

    document.getElementById('standaloneConceptBtn').addEventListener('click', () => {
      const payload = getStandalonePayload();
      const topic = payload.question || 'Python loops, lists, and functions';
      appendChat(stBox, 'user', `Explain concept: ${topic}`);
      callMentor('/api/mentor/explain-concept', { concept: topic }, stBox);
    });

    document.getElementById('standaloneExplainErrBtn').addEventListener('click', () => {
      const payload = getStandalonePayload();
      appendChat(stBox, 'user', 'Explain error in my code');
      callMentor('/api/mentor/explain-error', { code: payload.code, diagnostic: payload.question }, stBox);
    });

    document.getElementById('standaloneReviewBtn').addEventListener('click', () => {
      const payload = getStandalonePayload();
      appendChat(stBox, 'user', 'Review my code');
      callMentor('/api/mentor/review-code', { code: payload.code }, stBox);
    });

    document.getElementById('standaloneOptimizeBtn').addEventListener('click', () => {
      const payload = getStandalonePayload();
      appendChat(stBox, 'user', 'Suggest optimization');
      callMentor('/api/mentor/optimize', { code: payload.code }, stBox);
    });

    document.getElementById('standaloneClearBtn').addEventListener('click', () => {
      stBox.innerHTML = '<div class="chat-msg ai">Conversation cleared. Ask a coding doubt or paste a snippet!</div>';
    });
  }
})();
