
import hashlib
import hmac
import html
import re
import secrets
import sqlite3
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent
STATUSES = ("Принят", "Диагностика", "Согласование", "В ремонте",
            "Готов", "Выдан", "Отменён")
CATALOGS = {
    "clients": ("client_id", ("full_name", "phone", "email")),
    "masters": ("master_id", ("full_name", "specialization", "phone")),
    "services": ("service_id", ("name", "description", "price")),
}


def text(value, label, required=True, max_len=200):
    value = str(value or "").strip()
    if required and not value:
        raise ValueError(f"Заполните поле «{label}».")
    if len(value) > max_len:
        raise ValueError(f"Поле «{label}» должно содержать не более {max_len} символов.")
    return value


def integer(value, label, minimum=0, maximum=100000000):
    try:

        if isinstance(value, bool) or not re.fullmatch(r"[0-9]+", str(value).strip()):
            raise ValueError
        number = int(value)
    except (ValueError, TypeError):
        raise ValueError(f"Поле «{label}» должно быть целым числом.") from None
    if not minimum <= number <= maximum:
        raise ValueError(f"«{label}»: допустимо от {minimum} до {maximum}.")
    return number


def phone(value):
    value = text(value, "Телефон", max_len=40)
    if not re.fullmatch(r"[+0-9()\-\s]+", value) or not 7 <= len(re.findall(r"\d", value)) <= 15:
        raise ValueError("Укажите телефон из 7–15 цифр.")
    return value


def iso_date(value, label, required=True):
    value = text(value, label, required, 10)
    if not value:
        return None
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError(f"Поле «{label}»: дата в формате ГГГГ-ММ-ДД.") from None


def password_hash(password):
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        raise ValueError("Пароль должен содержать от 8 до 128 символов.")
    salt = secrets.token_hex(16)
    rounds = 240000
    result = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), rounds)
    return f"pbkdf2_sha256${rounds}${salt}${result.hex()}"


def password_ok(password, encoded):
    try:
        kind, rounds, salt, digest = encoded.split("$")
        if kind != "pbkdf2_sha256" or not 1 <= int(rounds) <= 1000000:
            return False
        computed = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(rounds))
        return hmac.compare_digest(computed.hex(), digest)
    except (ValueError, TypeError, AttributeError):
        return False


class Database:
    def __init__(self, path=BASE / "data" / "repair_shop.db", seed=True):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        new = not self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
        ).fetchone()
        self.conn.executescript((BASE / "schema.sql").read_text(encoding="utf-8"))
        if new and seed:
            self.seed()

    def close(self):
        self.conn.close()

    def seed(self):

        with self.conn:
            self.conn.executemany("INSERT INTO users(login,password_hash,role) VALUES(?,?,?)",
                [("admin", password_hash("Repair2026!"), "admin"),
                 ("employee", password_hash("Demo2026!"), "employee")])
            self.conn.executemany("INSERT INTO clients(full_name,phone,email) VALUES(?,?,?)",
                [("Иванов Иван", "+7 900 000-00-01", "ivanov@example.com"),
                 ("Петрова Анна", "+7 900 000-00-02", ""),
                 ("Смирнов Павел", "+7 900 000-00-04", "smirnov@example.com")])
            self.conn.executemany("INSERT INTO masters(full_name,specialization,phone) VALUES(?,?,?)",
                [("Сидоров Алексей", "Ноутбуки", "+7 900 000-00-10"),
                 ("Кузнецова Елена", "Смартфоны", "+7 900 000-00-11")])
            self.conn.executemany("INSERT INTO services(name,description,price) VALUES(?,?,?)",
                [("Диагностика", "Проверка устройства", 500),
                 ("Замена клавиатуры", "Работа по замене", 1500),
                 ("Замена экрана", "Работа по замене", 3000),
                 ("Чистка", "Удаление пыли и загрязнений", 900)])
        self.save_order(None, 1, 1, "Ноутбук ASUS", "Не работает клавиатура",
                        "2026-12-17", "2026-12-23", "В ремонте", [(1, 1), (2, 1)])
        self.save_order(None, 2, 2, "Смартфон Samsung", "Повреждён экран",
                        "2026-12-18", "2026-12-24", "Готов", [(1, 1), (3, 1)])
        self.save_order(None, 3, None, "Ноутбук Lenovo", "Сильно нагревается",
                        "2026-12-20", None, "Принят", [(1, 1)])


    def authenticate(self, login, password):
        row = self.conn.execute("SELECT * FROM users WHERE login=?", (str(login).strip(),)).fetchone()
        return dict(row) if row and password_ok(password, row["password_hash"]) else None

    def register(self, login, password, role="employee"):
        login = text(login, "Логин", max_len=32)
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", login):
            raise ValueError("Логин: 3–32 латинских буквы, цифры, точка, дефис или подчёркивание.")
        if role not in ("admin", "employee"):
            raise ValueError("Неизвестная роль.")
        with self.conn:
            return self.conn.execute("INSERT INTO users(login,password_hash,role) VALUES(?,?,?)",
                                     (login, password_hash(password), role)).lastrowid

    def users(self):
        return [dict(r) for r in self.conn.execute("SELECT user_id,login,role FROM users ORDER BY user_id")]

    def change_user(self, uid, role, password="", current=None):
        if role not in ("admin", "employee"):
            raise ValueError("Неизвестная роль.")
        with self.conn:
            old = self.conn.execute("SELECT role FROM users WHERE user_id=?", (uid,)).fetchone()
            if not old:
                raise ValueError("Пользователь не найден.")
            if uid == current and role != old["role"]:
                raise ValueError("Нельзя менять собственную роль.")
            if old["role"] == "admin" and role != "admin" and self.admin_count() <= 1:
                raise ValueError("Должен остаться хотя бы один администратор.")
            if password:
                self.conn.execute("UPDATE users SET role=?,password_hash=? WHERE user_id=?",
                                  (role, password_hash(password), uid))
            else:
                self.conn.execute("UPDATE users SET role=? WHERE user_id=?", (role, uid))

    def admin_count(self):
        return self.conn.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]

    def delete_user(self, uid, current):
        if uid == current:
            raise ValueError("Нельзя удалить собственную учётную запись.")
        with self.conn:
            old = self.conn.execute("SELECT role FROM users WHERE user_id=?", (uid,)).fetchone()
            if old and old["role"] == "admin" and self.admin_count() <= 1:
                raise ValueError("Должен остаться хотя бы один администратор.")
            self.conn.execute("DELETE FROM users WHERE user_id=?", (uid,))


    def catalog(self, table, query=""):
        pk, fields = CATALOGS[table]
        rows = [dict(r) for r in self.conn.execute(f"SELECT * FROM {table} ORDER BY {pk}")]
        word = query.strip().casefold()
        return [r for r in rows if any(word in str(r[f] or "").casefold() for f in (pk, *fields))]

    def catalog_item(self, table, item_id):
        pk, _ = CATALOGS[table]
        row = self.conn.execute(f"SELECT * FROM {table} WHERE {pk}=?", (item_id,)).fetchone()
        return dict(row) if row else None

    def save_catalog(self, table, item_id, values):
        pk, fields = CATALOGS[table]
        if table == "clients":
            mail = text(values["email"], "Почта", False, 120)
            if mail and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", mail):
                raise ValueError("Укажите корректный адрес электронной почты.")
            data = (text(values["full_name"], "ФИО", max_len=120), phone(values["phone"]), mail)
        elif table == "masters":
            data = (text(values["full_name"], "ФИО", max_len=120),
                    text(values["specialization"], "Специализация"), phone(values["phone"]))
        else:
            data = (text(values["name"], "Название", max_len=120),
                    text(values["description"], "Описание", False, 500),
                    integer(values["price"], "Цена"))
        with self.conn:
            if item_id is None:
                marks = ",".join("?" for _ in fields)
                sql = f"INSERT INTO {table} ({','.join(fields)}) VALUES ({marks})"
                return self.conn.execute(sql, data).lastrowid
            sql = f"UPDATE {table} SET " + ",".join(f"{f}=?" for f in fields) + f" WHERE {pk}=?"
            if self.conn.execute(sql, (*data, item_id)).rowcount != 1:
                raise ValueError("Запись не найдена.")
            return item_id

    def delete_catalog(self, table, item_id):
        pk, _ = CATALOGS[table]
        with self.conn:
            self.conn.execute(f"DELETE FROM {table} WHERE {pk}=?", (item_id,))


    def orders(self, query="", status="Все"):
        sql = """SELECT o.*, c.full_name AS client, m.full_name AS master,
             COALESCE(SUM(os.quantity * os.unit_price),0) AS total
             FROM orders o JOIN clients c ON c.client_id=o.client_id
             LEFT JOIN masters m ON m.master_id=o.master_id
             LEFT JOIN order_services os ON os.order_id=o.order_id
             GROUP BY o.order_id ORDER BY o.order_id DESC"""
        rows = [dict(r) for r in self.conn.execute(sql)]
        word = query.strip().casefold()
        return [r for r in rows if (status == "Все" or r["status"] == status) and
                any(word in str(r[k] or "").casefold() for k in
                    ("order_id", "client", "master", "device", "fault", "status"))]

    def order(self, oid):
        row = self.conn.execute("SELECT * FROM orders WHERE order_id=?", (oid,)).fetchone()
        if not row:
            raise ValueError("Заказ не найден.")
        lines = [dict(r) for r in self.conn.execute(
            """SELECT os.*,s.name FROM order_services os JOIN services s
               ON s.service_id=os.service_id WHERE os.order_id=? ORDER BY os.id""", (oid,))]
        return dict(row), lines

    def save_order(self, oid, client_id, master_id, device, fault, received,
                   due, status, lines):
        client_id = integer(client_id, "Клиент", 1)
        master_id = integer(master_id, "Мастер", 1) if master_id not in (None, "") else None
        device = text(device, "Устройство", max_len=120)
        fault = text(fault, "Неисправность", max_len=500)
        received = iso_date(received, "Дата приёма")
        due = iso_date(due, "Срок ремонта", False)
        if due and due < received:
            raise ValueError("Срок ремонта не может быть раньше даты приёма.")
        if status not in STATUSES:
            raise ValueError("Выберите допустимый статус.")
        if not lines:
            raise ValueError("Добавьте хотя бы одну услугу, например диагностику.")
        unique = {}
        for sid, qty in lines:
            sid = integer(sid, "Услуга", 1)
            if sid in unique:
                raise ValueError("Услуга уже добавлена. Измените её количество.")
            unique[sid] = integer(qty, "Количество", 1, 999)
        with self.conn:
            old_prices = {}
            if oid is not None:
                old_prices = {r["service_id"]: r["unit_price"] for r in self.conn.execute(
                    "SELECT service_id,unit_price FROM order_services WHERE order_id=?", (oid,))}
                cursor = self.conn.execute("""UPDATE orders SET client_id=?,master_id=?,
                    device=?,fault=?,received_date=?,due_date=?,status=? WHERE order_id=?""",
                    (client_id, master_id, device, fault, received, due, status, oid))
                if cursor.rowcount != 1:
                    raise ValueError("Заказ не найден.")
                self.conn.execute("DELETE FROM order_services WHERE order_id=?", (oid,))
            else:
                oid = self.conn.execute("""INSERT INTO orders
                    (client_id,master_id,device,fault,received_date,due_date,status)
                    VALUES(?,?,?,?,?,?,?)""",
                    (client_id, master_id, device, fault, received, due, status)).lastrowid
            for sid, qty in unique.items():
                service = self.conn.execute("SELECT price FROM services WHERE service_id=?", (sid,)).fetchone()
                if not service:
                    raise ValueError("Услуга не найдена.")
                price = old_prices.get(sid, service["price"])
                self.conn.execute("""INSERT INTO order_services
                    (order_id,service_id,quantity,unit_price) VALUES(?,?,?,?)""",
                    (oid, sid, qty, price))
        return oid

    def set_status(self, oid, status):
        if status not in STATUSES:
            raise ValueError("Неизвестный статус.")
        with self.conn:
            if self.conn.execute("UPDATE orders SET status=? WHERE order_id=?", (status, oid)).rowcount != 1:
                raise ValueError("Заказ не найден.")

    def delete_order(self, oid):
        with self.conn:
            self.conn.execute("DELETE FROM orders WHERE order_id=?", (oid,))

    def statistics(self):
        return dict(self.conn.execute("""WITH totals AS (
          SELECT o.order_id,o.status,COALESCE(SUM(s.quantity*s.unit_price),0) total
          FROM orders o LEFT JOIN order_services s ON s.order_id=o.order_id
          GROUP BY o.order_id)
          SELECT COUNT(*) AS all_orders,
          COALESCE(SUM(CASE WHEN status IN ('Готов','Выдан') THEN 1 ELSE 0 END),0) AS done,
          COALESCE(SUM(CASE WHEN status='Выдан' THEN total ELSE 0 END),0) AS completed_sum,
          COALESCE(AVG(CASE WHEN status<>'Отменён' THEN total END),0) AS average,
          COALESCE(MIN(CASE WHEN status<>'Отменён' THEN total END),0) AS minimum,
          COALESCE(MAX(CASE WHEN status<>'Отменён' THEN total END),0) AS maximum
          FROM totals""").fetchone())

    def receipt(self, oid, directory=BASE / "receipts"):

        order, lines = self.order(oid)
        client = self.catalog_item("clients", order["client_id"])
        master = self.catalog_item("masters", order["master_id"]) if order["master_id"] else None
        def esc(v):
            return html.escape(str(v if v not in (None,"") else "—"))
        rows = "".join(f"<tr><td>{esc(l['name'])}</td><td>{l['quantity']}</td>"
                       f"<td>{l['unit_price']}</td><td>{l['quantity']*l['unit_price']}</td></tr>" for l in lines)
        total = sum(l["quantity"]*l["unit_price"] for l in lines)
        content = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<title>Квитанция № {oid}</title><style>
body{{font:16px Arial,sans-serif;max-width:760px;margin:40px auto;padding:20px;color:#182a36}}
h1{{font-size:27px}} table{{width:100%;border-collapse:collapse}} th,td{{border:1px solid #999;padding:9px}}
th{{background:#eee;text-align:left}} .sum{{text-align:right;font-size:20px}} @media print{{button{{display:none}}}}
</style><body><h1>Ремонтная мастерская</h1><h2>Квитанция № {oid}</h2>
<p><b>Клиент:</b> {esc(client['full_name'])} · {esc(client['phone'])}</p>
<p><b>Мастер:</b> {esc(master['full_name'] if master else None)}</p>
<p><b>Устройство:</b> {esc(order['device'])}<br><b>Неисправность:</b> {esc(order['fault'])}</p>
<p><b>Дата приёма:</b> {esc(order['received_date'])} &nbsp; <b>Срок:</b> {esc(order['due_date'])}<br>
<b>Статус:</b> {esc(order['status'])}</p>
<table><thead><tr><th>Услуга</th><th>Количество</th><th>Цена, руб.</th><th>Сумма, руб.</th></tr></thead>
<tbody>{rows}</tbody></table><p class="sum"><b>Итого: {total} руб.</b></p>
<p>Принял __________________ &nbsp; Клиент __________________</p>
<button onclick="window.print()">Печать / Сохранить в PDF</button></body></html>"""
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"receipt_{oid}.html"
        path.write_text(content, encoding="utf-8")
        return path.resolve()


if __name__ == "__main__":
    db = Database()
    print("База данных:", db.path)
    print("Количество заказов:", len(db.orders()))
    db.close()
