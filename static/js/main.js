// LabTrack — main.js

document.addEventListener('DOMContentLoaded', function () {

  // ── Auto-dismiss flash messages ────────────────────────────
  document.querySelectorAll('.flash').forEach(function (el, i) {
    setTimeout(function () {
      el.style.transition = 'opacity 0.4s';
      el.style.opacity = '0';
      setTimeout(function () { el.remove(); }, 400);
    }, 4000 + i * 400);
  });

  // ── Modal open / close ──────────────────────────────────────
  window.openModal = function (id) {
    var el = document.getElementById(id);
    if (el) el.classList.add('open');
  };

  window.closeModal = function (id) {
    var el = document.getElementById(id);
    if (el) el.classList.remove('open');
  };

  // Close modal when clicking backdrop
  document.querySelectorAll('.modal-overlay').forEach(function (overlay) {
    overlay.addEventListener('click', function (e) {
      if (e.target === overlay) overlay.classList.remove('open');
    });
  });

  // Close modal on Escape key
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      document.querySelectorAll('.modal-overlay.open').forEach(function (m) {
        m.classList.remove('open');
      });
    }
  });

  // ── Live clock (if element exists) ─────────────────────────
  var clockEl = document.getElementById('live-clock');
  var dateEl  = document.getElementById('live-date');
  if (clockEl) {
    function updateClock() {
      var now = new Date();
      clockEl.textContent = now.toLocaleTimeString('en-US', { hour12: false });
      if (dateEl) {
        dateEl.textContent = now.toLocaleDateString('en-US', {
          weekday: 'long', year: 'numeric', month: 'long', day: 'numeric'
        });
      }
    }
    setInterval(updateClock, 1000);
    updateClock();
  }

  // ── Elapsed time counter ────────────────────────────────────
  var elapsedEl = document.getElementById('elapsed-time');
  if (elapsedEl && elapsedEl.dataset.checkin) {
    var checkinTime = new Date(elapsedEl.dataset.checkin);
    function updateElapsed() {
      var diff = Math.floor((Date.now() - checkinTime.getTime()) / 1000);
      var h = Math.floor(diff / 3600).toString().padStart(2, '0');
      var m = Math.floor((diff % 3600) / 60).toString().padStart(2, '0');
      var s = (diff % 60).toString().padStart(2, '0');
      elapsedEl.textContent = 'Elapsed: ' + h + ':' + m + ':' + s;
    }
    setInterval(updateElapsed, 1000);
    updateElapsed();
  }

  // ── Theme mode toggle (settings page) ──────────────────────
  document.querySelectorAll('.mode-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      document.querySelectorAll('.mode-btn').forEach(function (b) {
        b.classList.remove('active');
      });
      btn.classList.add('active');
      var input = document.getElementById('theme_mode_input');
      if (input) input.value = btn.dataset.mode;
      // Preview theme
      applyTheme(btn.dataset.mode);
    });
  });

  function applyTheme(mode) {
    if (mode === 'light') {
      document.body.classList.add('light');
    } else {
      document.body.classList.remove('light');
    }
  }

  // ── Accent color live preview ───────────────────────────────
  var accentInput = document.getElementById('accent-color-input');
  if (accentInput) {
    accentInput.addEventListener('input', function () {
      document.documentElement.style.setProperty('--accent', accentInput.value);
    });
  }

  // ── Edit trainee modal fill ─────────────────────────────────
  window.openEditModal = function (trainee) {
    document.getElementById('edit_name').value       = trainee.trainee_name  || '';
    document.getElementById('edit_lab').value        = trainee.laboratory    || '';
    document.getElementById('edit_supervisor').value = trainee.supervisor    || '';
    document.getElementById('edit_status').value     = trainee.status        || 'Active';
    document.getElementById('editForm').action       = '/admin/trainees/edit/' + trainee.id;
    openModal('editModal');
  };

});

