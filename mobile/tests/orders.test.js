const test = require('node:test');
const assert = require('node:assert/strict');
const { createOrderStore, STORAGE_KEY, filterOrders, statistics, categoryOptions, validate, parseOrders, SORT_MODES, CATEGORIES, STATUSES } = require('../src/orders');
const demo = require('../data.json');
const example = {clientName:'Тестовый клиент',device:'Ноутбук Acer Test',category:'Ноутбуки',fault:'Не включается',price:'1800',status:'Принят'};
const ids = items => items.map(order=>order.id);
function memory() {
  const values = new Map();
  return {values, async getItem(k){return values.get(k)??null;},async setItem(k,v){values.set(k,v);}};
}
test('этап 1: не менее 12 записей, уникальные id и типы полей',()=>{
  assert.equal(demo.length,12);
  assert.equal(new Set(ids(demo)).size,12);
  assert.ok(demo.every(x=>Number.isSafeInteger(x.id)&&x.id>0&&typeof x.clientName==='string'&&typeof x.device==='string'&&typeof x.fault==='string'&&CATEGORIES.includes(x.category)&&Number.isSafeInteger(x.price)&&STATUSES.includes(x.status)&&typeof x.completed==='boolean'));
  assert.ok(categoryOptions(demo).length>=3);
  assert.equal(new Set(demo.map(x=>x.completed)).size,2);
  assert.deepEqual(parseOrders(JSON.stringify(demo)),demo);
});
test('первый запуск загружает демонстрационные заказы',async()=>{
  const io=memory(), store=createOrderStore(io,demo);
  assert.equal((await store.load()).length,12);
  assert.equal(JSON.parse(io.values.get(STORAGE_KEY)).length,12);
});
test('поиск игнорирует пробелы и регистр, ищет по нескольким полям',()=>{
  assert.deepEqual(ids(filterOrders(demo,'  НоУтБуК  ')),[1,3,5,8]);
  assert.deepEqual(ids(filterOrders(demo,'орлова')),[4]);
  assert.deepEqual(ids(filterOrders(demo,'НЕ ЗАРЯЖАЕТСЯ')),[4]);
  assert.equal(filterOrders(demo,'несуществующий').length,0);
});
test('категории уникальны и фильтры применяются одновременно',()=>{
  assert.deepEqual(categoryOptions(demo),['Ноутбуки','Смартфоны','Компьютеры','Планшеты']);
  assert.deepEqual(ids(filterOrders(demo,'ноутбук','Ноутбуки','incomplete','priceAsc')),[3,5,1]);
  assert.deepEqual(ids(filterOrders(demo,'ноутбук','Ноутбуки','completed')),[8]);
  assert.equal(filterOrders(demo,'ноутбук','Смартфоны','all').length,0);
});
test('пять режимов сортировки, число результатов и исходный порядок',()=>{
  const before=JSON.stringify(demo), expected=ids(demo);
  assert.equal(SORT_MODES.length,5);
  for(const mode of SORT_MODES) {
    const filtered=filterOrders(demo,'ноутбук','Ноутбуки','incomplete',mode.id);
    assert.equal(filtered.length,3);
  }
  assert.deepEqual(ids(filterOrders(demo,'ноутбук','Ноутбуки','incomplete','nameAsc')),[5,1,3]);
  assert.deepEqual(ids(filterOrders(demo,'ноутбук','Ноутбуки','incomplete','nameDesc')),[3,1,5]);
  assert.deepEqual(ids(filterOrders(demo,'ноутбук','Ноутбуки','incomplete','priceAsc')),[3,5,1]);
  assert.deepEqual(ids(filterOrders(demo,'ноутбук','Ноутбуки','incomplete','priceDesc')),[1,5,3]);
  assert.deepEqual(ids(filterOrders(demo)),expected);
  assert.equal(JSON.stringify(demo),before);
});
test('пустой массив и поиск без совпадений',()=>{
  assert.deepEqual(filterOrders([],'ноутбук','Ноутбуки','completed','nameDesc'),[]);
  assert.deepEqual(filterOrders(demo,'не существует'),[]);
});
test('добавление сохраняет заказ между экземплярами хранилища',async()=>{
  const io=memory(), store=createOrderStore(io,demo);
  const added=await store.save(example);
  assert.equal(added.length,13); assert.equal(added.at(-1).id,13);
  assert.deepEqual(await createOrderStore(io,demo).load(),added);
});
test('редактирование сохраняет id, категорию, цену и completed',async()=>{
  const io=memory(), store=createOrderStore(io,demo);
  const updated=await store.save({...example,status:'Готов',price:'2000'},1);
  assert.equal(updated[0].id,1); assert.equal(updated[0].category,'Ноутбуки');
  assert.equal(updated[0].completed,true); assert.equal(updated[0].price,2000);
  assert.equal((await createOrderStore(io,demo).load())[0].status,'Готов');
});
test('добавление, правка другой записи и удаление третьей при активном фильтре',async()=>{
  const io=memory(); let store=createOrderStore(io,demo);
  const added=await store.save(example);
  store=createOrderStore(io,demo);
  const filtered=filterOrders(await store.load(),'ноутбук','Ноутбуки','incomplete','priceAsc');
  assert.equal(filtered.length,4);
  const edit=filtered.find(x=>x.id===3);
  await store.save({...edit,price:'650'},edit.id);
  store=createOrderStore(io,demo);
  assert.equal((await store.load()).find(x=>x.id===3).price,650);
  await store.remove(5);
  const after=await createOrderStore(io,demo).load();
  assert.equal(after.length,12); assert.ok(after.some(x=>x.id===13)); assert.ok(!after.some(x=>x.id===5));
  assert.equal(after.find(x=>x.id===3).price,650);
  for(const old of added.filter(x=>x.id!==3&&x.id!==5)) assert.deepEqual(after.find(x=>x.id===old.id),old);
});
test('удаление всех заказов: пустой список сохраняется',async()=>{
  const io=memory(), store=createOrderStore(io,demo);
  await store.load(); for(const id of ids(demo)) await store.remove(id);
  assert.equal(await store.raw(),'[]');
  assert.deepEqual(await createOrderStore(io,demo).load(),[]);
});
test('отмена правок не меняет исходный заказ',async()=>{
  const io=memory(), store=createOrderStore(io,demo);
  const original=await store.load(), draft={...original[0],device:'Новый черновик'};
  assert.notEqual(draft.device,original[0].device);
  assert.equal((await createOrderStore(io,demo).load())[0].device,original[0].device);
});
test('неверные поля не изменяют сохранённые данные',async()=>{
  const io=memory(), store=createOrderStore(io,demo);
  await store.load(); const raw=await store.raw();
  for(const bad of [{clientName:''},{device:'  '},{price:'-5'},{price:'5.5'},{status:'Неизвестный'},{category:'Неизвестно'}])
    await assert.rejects(store.save({...example,...bad}));
  assert.equal(await store.raw(),raw);
});
test('повреждённые записи не перезаписываются',async()=>{
  const io=memory(); io.values.set(STORAGE_KEY,'{bad}');
  await assert.rejects(createOrderStore(io,demo).load());
  assert.equal(io.values.get(STORAGE_KEY),'{bad}');
  io.values.set(STORAGE_KEY,JSON.stringify([demo[0],demo[0]]));
  await assert.rejects(createOrderStore(io,demo).load());
});
test('заполнение отсутствующей категории сохраняет записи',async()=>{
  const io=memory(), old=demo.slice(0,3).map(({category,...order})=>order);
  io.values.set(STORAGE_KEY,JSON.stringify(old));
  assert.deepEqual(await createOrderStore(io,demo).load(),demo.slice(0,3));
  assert.deepEqual(JSON.parse(io.values.get(STORAGE_KEY)),demo.slice(0,3));
});
test('статистика',()=>{
  assert.deepEqual(statistics(demo),{total:12,completed:4,active:7,completedSum:15600});
});
test('одновременные операции не теряют записи',async()=>{
  const io=memory(),store=createOrderStore(io,demo);
  await Promise.all([store.save(example),store.save({...example,device:'Телефон',category:'Смартфоны'})]);
  const records=await store.load(); assert.equal(records.length,14);
  assert.equal(new Set(records.map(x=>x.id)).size,14);
});
test('ошибка записи передаётся интерфейсу',async()=>{
  const io=memory(),store=createOrderStore(io,demo);
  await store.load(); const raw=await store.raw();
  io.setItem=async()=>{throw new Error('Нет места');};
  await assert.rejects(store.save(example),/Нет места/);
  assert.equal(await store.raw(),raw);
});
