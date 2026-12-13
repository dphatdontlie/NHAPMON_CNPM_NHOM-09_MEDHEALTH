export async function initAuth() {
  document.getElementById('auth-root').textContent = 'Chưa triển khai. Thái sẽ thêm form, API, phiên và CSRF.';
}

export function getCurrentUser() {
  return null;
}

export async function apiFetch(_path, _options = {}) {
  const error = new Error('apiFetch chưa được triển khai; không gửi yêu cầu nghiệp vụ.');
  error.status = 501;
  error.code = 'NOT_IMPLEMENTED';
  error.fields = {};
  throw error;
}
