(function () {
  document.querySelectorAll('.pw-toggle').forEach((btn) => {
    btn.addEventListener('click', () => {
      const input = document.getElementById(btn.getAttribute('data-target'));
      if (!input) return;
      const isPw = input.type === 'password';
      input.type = isPw ? 'text' : 'password';
      btn.textContent = isPw ? 'Hide' : 'Show';
    });
  });

  const regForm = document.getElementById('registerForm');
  if (regForm) {
    regForm.addEventListener('submit', (e) => {
      const pw = document.getElementById('regPw').value;
      const conf = document.getElementById('regConfirm').value;
      if (pw !== conf) {
        e.preventDefault();
        alert('Passwords do not match.');
      }
    });
  }

  document.querySelectorAll('.demo-fill').forEach((btn) => {
    btn.addEventListener('click', () => {
      const emailEl = document.getElementById('loginEmail');
      const pwEl = document.getElementById('loginPw');
      if (emailEl && pwEl) {
        emailEl.value = btn.dataset.email;
        pwEl.value = btn.dataset.pw;
      }
    });
  });
})();
