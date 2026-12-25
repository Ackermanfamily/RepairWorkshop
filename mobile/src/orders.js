
const STATUSES = ['Принят', 'Диагностика', 'Согласование', 'В ремонте', 'Готов', 'Выдан', 'Отменён'];
const CATEGORIES = ['Ноутбуки', 'Смартфоны', 'Компьютеры', 'Планшеты', 'Другое'];
const SORT_MODES = [
  { id: 'original', label: 'Исходный порядок' },
  { id: 'nameAsc', label: 'Название: А–Я' },
  { id: 'nameDesc', label: 'Название: Я–А' },
  { id: 'priceAsc', label: 'Стоимость: по возрастанию' },
  { id: 'priceDesc', label: 'Стоимость: по убыванию' }
];
const COMPLETION_FILTERS = [
  { id: 'all', label: 'Все' },
  { id: 'completed', label: 'Завершены' },
  { id: 'incomplete', label: 'Не завершены' }
];
const STORAGE_KEY = '@repair_workshop/orders_v1';
const isCompleted = status => status === 'Готов' || status === 'Выдан';


function inferCategory(device) {
  const name = String(device).toLocaleLowerCase('ru');
  if (name.includes('ноутбук') || name.includes('laptop')) return 'Ноутбуки';
  if (name.includes('смартфон') || name.includes('телефон') || name.includes('iphone')) return 'Смартфоны';
  if (name.includes('планшет') || name.includes('ipad')) return 'Планшеты';
  if (name.includes('компьютер') || name.includes('системный блок') || name.includes('пк')) return 'Компьютеры';
  return 'Другое';
}

function required(value, label, max) {
  if (typeof value !== 'string' || !value.trim()) throw new Error('Заполните поле «' + label + '».');
  if (value.trim().length > max) throw new Error('Слишком длинное поле «' + label + '».');
  return value.trim();
}

function validate(data) {
  const clientName = required(data.clientName, 'Клиент', 120);
  const device = required(data.device, 'Устройство', 120);
  if (!CATEGORIES.includes(data.category)) throw new Error('Выберите категорию устройства.');
  const fault = required(data.fault, 'Неисправность', 500);
  const value = String(data.price).trim();
  if (!/^\d+$/.test(value) || Number(value) > 100000000) {
    throw new Error('Стоимость — целое число от 0 до 100 000 000 рублей.');
  }
  if (!STATUSES.includes(data.status)) throw new Error('Выберите статус.');
  return { clientName, device, category: data.category, fault, price: Number(value),
    status: data.status, completed: isCompleted(data.status) };
}

function parseOrders(raw) {
  const records = JSON.parse(raw);
  if (!Array.isArray(records)) throw new Error('Ожидается массив заказов.');
  const ids = new Set();
  return records.map(item => {
    if (!item || !Number.isSafeInteger(item.id) || item.id < 1 || ids.has(item.id)) {
      throw new Error('Неверный или повторяющийся номер заказа.');
    }
    ids.add(item.id);

    const category = item.category === undefined ? inferCategory(item.device) : item.category;
    const data = validate({ ...item, category });
    if (item.completed !== data.completed) throw new Error('Неверный признак готовности заказа.');
    return { id: item.id, ...data };
  });
}


function createOrderStore(storage, demoOrders) {
  let queue = Promise.resolve();
  function serial(task) {
    const next = queue.then(task);
    queue = next.catch(() => {});
    return next;
  }

  async function readOrders() {
    const raw = await storage.getItem(STORAGE_KEY);
    if (raw !== null) {
      const records = parseOrders(raw);

      if (JSON.parse(raw).some(item => item.category === undefined))
        await writeOrders(records);
      return records;
    }

    const initial = parseOrders(JSON.stringify(demoOrders));
    return writeOrders(initial);
  }

  async function writeOrders(records) {

    await storage.setItem(STORAGE_KEY, JSON.stringify(records));
    return records;
  }

  function saveOrder(form, id = null) {
    return serial(async () => {
      const data = validate(form);
      const records = await readOrders();
      if (id === null) {
        const nextId = records.reduce((max, order) => Math.max(max, order.id), 0) + 1;
        return writeOrders([...records, { id: nextId, ...data }]);
      }
      if (!records.some(order => order.id === id)) throw new Error('Заказ не найден.');
      const updated = records.map(order =>
        order.id === id ? { id, ...data } : order);
      return writeOrders(updated);
    });
  }

  function deleteOrder(id) {
    return serial(async () => {
      const records = await readOrders();
      const updated = records.filter(order => order.id !== id);
      if (updated.length === records.length) throw new Error('Заказ не найден.');
      return writeOrders(updated);
    });
  }

  return {
    load: () => serial(readOrders),
    save: saveOrder,
    remove: deleteOrder,
    raw: () => serial(() => storage.getItem(STORAGE_KEY))
  };
}

function categoryOptions(records) {
  return [...new Set(records.map(order => order.category))];
}

function filterOrders(records, query = '', category = 'all', completion = 'all', sort = 'original') {
  const q = query.trim().toLocaleLowerCase('ru');

  const visible = records.filter(order =>
    (category === 'all' || order.category === category) &&
    (completion === 'all' || order.completed === (completion === 'completed')) &&
    [order.id, order.clientName, order.device, order.fault, order.status, order.category]
      .some(value => String(value).toLocaleLowerCase('ru').includes(q))
  );
  switch (sort) {
    case 'nameAsc': return visible.sort((a,b) => a.device.localeCompare(b.device, 'ru'));
    case 'nameDesc': return visible.sort((a,b) => b.device.localeCompare(a.device, 'ru'));
    case 'priceAsc': return visible.sort((a,b) => a.price - b.price);
    case 'priceDesc': return visible.sort((a,b) => b.price - a.price);
    default: return visible;
  }
}

function statistics(records) {
  const done = records.filter(order => order.completed);
  return {
    total: records.length,
    completed: done.length,
    active: records.filter(order => !order.completed && order.status !== 'Отменён').length,
    completedSum: done.reduce((sum, order) => sum + order.price, 0)
  };
}

module.exports = { STATUSES, CATEGORIES, SORT_MODES, COMPLETION_FILTERS, STORAGE_KEY,
  inferCategory, validate, parseOrders, createOrderStore, categoryOptions, filterOrders, statistics };
