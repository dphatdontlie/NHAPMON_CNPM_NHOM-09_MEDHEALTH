import { apiFetch } from './auth.js';
import { labels } from './operations.js';
import { announce, button, field, node } from './workspace-ui.js';

export function reportPanel(root) {
  const form = node('form');
  const results = node('div');
  form.append(field('Từ ngày', 'from', 'date'), field('Đến ngày', 'to', 'date'),
    field('Cơ sở khám', 'facility'), button('Xem báo cáo', null, 'submit'));
  let version = 0;
  root.append(form, results);

  async function load() {
    const request = ++version;
    results.replaceChildren(announce('Đang tải báo cáo…'));
    const params = new URLSearchParams([...new FormData(form)].filter(([, value]) => value));
    try {
      const data = await apiFetch('/reports/appointments?' + params);
      if (request !== version) return;
      const table = node('table');
      const heading = node('tr');
      for (const title of ['Ngày khám', 'Trạng thái', 'Số lịch']) {
        const column = node('th', title);
        column.scope = 'col';
        heading.append(column);
      }
      table.createTHead().append(heading);
      const body = table.createTBody();
      for (const row of data.items) {
        const line = node('tr');
        line.append(node('td', row.date), node('td', labels[row.status]), node('td', row.total));
        body.append(line);
      }
      results.replaceChildren(node('h3', 'Số lịch từ ' + data.from + ' đến ' + data.to),
        data.items.length ? table : node('p', 'Không có lịch trong khoảng đã chọn.'));
    } catch (error) {
      if (request === version) results.replaceChildren(announce(error.message));
    }
  }

  form.addEventListener('submit', (event) => { event.preventDefault(); void load(); });
  void load();
}
