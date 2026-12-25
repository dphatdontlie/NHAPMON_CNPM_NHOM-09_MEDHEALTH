export function setGlobalStatus(message, kind = 'info') {
  const root = document.getElementById('global-status');
  root.dataset.kind = kind;
  root.textContent = message;
}

window.addEventListener('medhealth:slot-selected', () => {
  requestAnimationFrame(() => {
    const booking = document.getElementById('booking-root');
    if (!booking.contains(document.activeElement)) document.getElementById('booking-heading').focus();
  });
});
