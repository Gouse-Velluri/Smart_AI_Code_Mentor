(function () {
  const html = document.documentElement;
  const savedTheme = localStorage.getItem('sm-theme') || 'dark';
  html.setAttribute('data-theme', savedTheme);

  const themeBtn = document.getElementById('themeToggle');
  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      html.setAttribute('data-theme', next);
      localStorage.setItem('sm-theme', next);
      window.dispatchEvent(new CustomEvent('sm-theme-change', { detail: next }));
    });
  }

  const navToggle = document.getElementById('navToggle');
  const navLinks = document.getElementById('navLinks');
  if (navToggle && navLinks) {
    navToggle.addEventListener('click', () => {
      navLinks.classList.toggle('open');
    });
  }

  // Scroll-reactive heavy navbar elevation
  const navShell = document.getElementById('navShell');
  if (navShell) {
    window.addEventListener('scroll', () => {
      navShell.classList.toggle('scrolled', window.scrollY > 12);
    }, { passive: true });
  }

  // Subtle parallax effect for landing page hero elements
  const parallaxEls = document.querySelectorAll('[data-parallax]');
  if (parallaxEls.length) {
    window.addEventListener('scroll', () => {
      const y = window.scrollY;
      parallaxEls.forEach((el) => {
        const speed = parseFloat(el.getAttribute('data-parallax')) || 0.04;
        el.style.transform = `translateY(${y * speed}px)`;
      });
    }, { passive: true });
  }

  // Landing page interactive hint level preview tabs
  const hintTabBtns = document.querySelectorAll('.hint-tab-btn');
  if (hintTabBtns.length) {
    hintTabBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        hintTabBtns.forEach((b) => b.classList.remove('active'));
        document.querySelectorAll('.hint-pane').forEach((p) => p.classList.remove('active'));
        btn.classList.add('active');
        const target = document.getElementById(`hint-pane-${btn.dataset.hintTab}`);
        if (target) target.classList.add('active');
      });
    });
  }

  // Bell Icon Notification Center (Both Admin & Student Dashboards)
  const bellBtn = document.getElementById('notifBellBtn');
  const notifDropdown = document.getElementById('notifDropdown');
  const notifCloseBtn = document.getElementById('notifCloseBtn');
  const notifBadge = document.getElementById('notifBadge');
  const notifList = document.getElementById('notifList');
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || '';

  let latestNotifSig = '';

  function formatLocalDateTime(iso, fallback) {
    if (!iso) return fallback || '';
    const dt = new Date(iso);
    if (Number.isNaN(dt.getTime())) return fallback || '';
    return dt.toLocaleString(undefined, {
      day: '2-digit', month: 'short', year: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });
  }

  async function loadNotifications() {
    if (!bellBtn || !notifList) return;
    try {
      const res = await fetch('/api/notifications', { credentials: 'same-origin' });
      if (!res.ok) return;
      const d = await res.json();
      const seenKey = `sm-notif-seen-${d.role}`;
      latestNotifSig = d.items.map((x) => `${x.id}-${x.created_at_iso}`).join('|');
      const alreadySeen = localStorage.getItem(seenKey) === latestNotifSig;

      if (notifBadge) {
        const showCount = d.count > 0 && !alreadySeen && notifDropdown.hidden;
        notifBadge.textContent = d.count;
        notifBadge.hidden = !showCount;
      }

      if (!d.items.length) {
        notifList.innerHTML = '<p class="muted" style="font-size:0.84rem;">No notifications right now.</p>';
        return;
      }

      notifList.innerHTML = '';
      if (d.role === 'admin') {
        d.items.forEach((item) => {
          const dtText = formatLocalDateTime(item.created_at_iso, item.created_at);
          const card = document.createElement('div');
          card.className = 'notif-item';
          card.innerHTML = `
            <div style="display:flex;justify-content:space-between;gap:0.5rem;">
              <b>${item.student_name}</b>
              <span class="verdict wrong-answer">Locked (${item.violations}/5)</span>
            </div>
            <div class="muted" style="font-size:0.78rem;margin:0.2rem 0;">#${item.problem_id} ${item.problem_title} · ${dtText}</div>
            <div style="margin:0.35rem 0;padding:0.45rem;background:var(--bg-card);border-radius:6px;">${item.last_message}</div>
            <div style="display:flex;gap:0.4rem;margin-top:0.5rem;">
              <input class="notif-reply-input" placeholder="Direct reply to student..." style="padding:0.35rem 0.55rem;font-size:0.8rem;">
              <button class="btn sm notif-send-btn" type="button">Send</button>
            </div>
            <div style="display:flex;gap:0.4rem;margin-top:0.45rem;">
              <button class="btn ghost sm notif-ai-btn" type="button">AI Draft</button>
              <form method="post" action="/admin/unlock/${item.progress_id}" style="margin:0;">
                <input type="hidden" name="csrf_token" value="${csrfToken}">
                <button class="btn sm" type="submit">Unlock</button>
              </form>
            </div>
          `;
          const replyIn = card.querySelector('.notif-reply-input');
          card.querySelector('.notif-send-btn').addEventListener('click', async () => {
            const msg = replyIn.value.trim();
            if (!msg) return;
            replyIn.value = '';
            await fetch(`/api/lock-chat/${item.progress_id}`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
              body: JSON.stringify({ message: msg }),
            });
            loadNotifications();
          });
          card.querySelector('.notif-ai-btn').addEventListener('click', async () => {
            const r = await fetch(`/api/admin/lock-chat/${item.progress_id}/ai-reply`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
            });
            const ad = await r.json();
            if (ad.reply) replyIn.value = ad.reply;
          });
          notifList.appendChild(card);
        });
      } else {
        d.items.forEach((item) => {
          const dtText = formatLocalDateTime(item.created_at_iso, item.created_at);
          const card = document.createElement('div');
          card.className = 'notif-item';
          card.innerHTML = `
            <div style="display:flex;justify-content:space-between;gap:0.5rem;">
              <b>Admin · #${item.problem_id} ${item.problem_title}</b>
              <small class="muted">${dtText}</small>
            </div>
            <div style="margin:0.35rem 0;">${item.message}</div>
            <a href="/problem/${item.problem_id}" class="btn ghost sm" style="margin-top:0.25rem;">
              ${item.is_locked ? 'Open Lock Chat' : 'Open Problem'}
            </a>
          `;
          notifList.appendChild(card);
        });
      }
    } catch (e) {}
  }

  if (bellBtn && notifDropdown) {
    bellBtn.addEventListener('click', async () => {
      notifDropdown.hidden = !notifDropdown.hidden;
      if (!notifDropdown.hidden) {
        await loadNotifications();
        if (notifBadge) notifBadge.hidden = true;
        localStorage.setItem('sm-notif-seen-admin', latestNotifSig);
        localStorage.setItem('sm-notif-seen-student', latestNotifSig);
        fetch('/api/notifications/mark-read', {
          method: 'POST',
          headers: { 'X-CSRFToken': csrfToken },
        }).catch(() => {});
      }
    });
    if (notifCloseBtn) {
      notifCloseBtn.addEventListener('click', () => {
        notifDropdown.hidden = true;
      });
    }
    const notifClearBtn = document.getElementById('notifClearBtn');
    if (notifClearBtn) {
      notifClearBtn.addEventListener('click', async () => {
        await fetch('/api/notifications/clear', {
          method: 'POST',
          headers: { 'X-CSRFToken': csrfToken },
        });
        if (notifBadge) notifBadge.hidden = true;
        if (notifList) {
          notifList.innerHTML = '<p class="muted" style="font-size:0.84rem;">No notifications right now.</p>';
        }
        localStorage.setItem('sm-notif-seen-student', '');
      });
    }
    loadNotifications();
    setInterval(loadNotifications, 5000);
  }
})();
