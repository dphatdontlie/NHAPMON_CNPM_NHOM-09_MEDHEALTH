export function setGlobalStatus(message, kind = 'info') {
  const root = document.getElementById('global-status');
  root.textContent = message;
  root.dataset.kind = kind;
}
