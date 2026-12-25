
import sqlite3
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox
import webbrowser
from database import Database, STATUSES, integer

BG = "#eef3f6"
NAVY = "#153149"
TEAL = "#167c79"
INK = "#143047"
GRAY = "#5b7182"
CATALOG_FORMS = {
    "clients": ("Клиенты", [("full_name", "ФИО"), ("phone", "Телефон"), ("email", "Электронная почта")],
                [("client_id", "№", 65), ("full_name", "ФИО", 260), ("phone", "Телефон", 195), ("email", "Электронная почта", 260)]),
    "masters": ("Мастера", [("full_name", "ФИО"), ("specialization", "Специализация"), ("phone", "Телефон")],
                [("master_id", "№", 65), ("full_name", "ФИО", 280), ("specialization", "Специализация", 260), ("phone", "Телефон", 200)]),
    "services": ("Услуги", [("name", "Название"), ("description", "Описание"), ("price", "Цена, руб.")],
                 [("service_id", "№", 65), ("name", "Услуга", 220), ("description", "Описание", 350), ("price", "Цена, руб.", 130)])
}
ORDER_COLS = [("order_id", "№", 54), ("client", "Клиент", 165), ("device", "Устройство", 180),
              ("master", "Мастер", 175), ("received_date", "Принят", 102),
              ("due_date", "Срок", 102), ("status", "Статус", 120), ("total", "Сумма, ₽", 100)]


def error_text(error):
    if isinstance(error, sqlite3.IntegrityError):
        if "FOREIGN KEY" in str(error):
            return "Запись связана с другим объектом или не существует. Проверьте связанные заказы."
        if "UNIQUE" in str(error):
            return "Такая запись уже существует. Проверьте уникальные поля."
        return "Не соблюдены ограничения базы данных. Проверьте значения."
    return str(error)


def configure(root):
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=("Segoe UI", 10), background=BG, foreground=INK)
    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=INK)
    style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), foreground=NAVY)
    style.configure("Sub.TLabel", font=("Segoe UI", 10), foreground=GRAY)
    style.configure("TButton", padding=(10, 7), background="#ffffff", foreground=INK)
    style.map("TButton", background=[("active", "#dce8ed")])
    style.configure("Accent.TButton", background=TEAL, foreground="#ffffff", padding=(12, 8))
    style.map("Accent.TButton", background=[("active", "#12615f")], foreground=[("disabled", "#cccccc")])
    style.configure("Treeview", background="#ffffff", fieldbackground="#ffffff", foreground=INK, rowheight=32)
    style.configure("Treeview.Heading", background="#dce8ed", foreground=NAVY, font=("Segoe UI", 10, "bold"), padding=8)
    style.map("Treeview", background=[("selected", "#c3e6e2")], foreground=[("selected", NAVY)])
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(18, 12), font=("Segoe UI", 10, "bold"))
    style.map("TNotebook.Tab", background=[("selected", "#ffffff"), ("!selected", "#e0e9ed")])
    style.configure("TEntry", padding=6)
    style.configure("TCombobox", padding=6)


class Modal(tk.Toplevel):
    def __init__(self, parent, title, size="520x350"):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=BG)
        self.geometry(size)
        self.transient(parent)
        self.grab_set()
        self.body = ttk.Frame(self, padding=20)
        self.body.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def form(self, fields, values=None, combos=None, secret=()):
        values, combos = values or {}, combos or {}
        self.vars = {}
        self.body.columnconfigure(1, weight=1)
        for row, (key, label) in enumerate(fields):
            ttk.Label(self.body, text=label).grid(row=row, column=0, sticky="w", pady=6, padx=(0, 12))
            value = values.get(key, "")
            var = tk.StringVar(value="" if value is None else str(value))
            self.vars[key] = var
            if key in combos:
                entry = ttk.Combobox(self.body, textvariable=var, values=combos[key], state="readonly")
            else:
                entry = ttk.Entry(self.body, textvariable=var, show="*" if key in secret else "")
            entry.grid(row=row, column=1, sticky="ew", pady=6)
            if row == 0:
                entry.focus_set()
        return len(fields)

    def actions(self, row, handler, label="Сохранить"):
        bar = ttk.Frame(self.body)
        bar.grid(row=row, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(bar, text="Отмена", command=self.destroy).pack(side="left", padx=5)
        ttk.Button(bar, text=label, style="Accent.TButton", command=handler).pack(side="left")
        self.bind("<Return>", lambda e: handler())

    def values(self):
        return {key: var.get() for key, var in self.vars.items()}


class TableView(ttk.Frame):
    def __init__(self, parent, columns):
        super().__init__(parent)
        self.columns = columns
        self.tree = ttk.Treeview(self, columns=[c[0] for c in columns], show="headings", selectmode="browse")
        for key, label, width in columns:
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=55, anchor="center" if key.endswith("_id") or key in ("total","price") else "w")
        y = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        x = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tree.tag_configure("even", background="#f5f9fa")

    def fill(self, rows):
        selected = self.selected(silent=True)
        self.tree.delete(*self.tree.get_children())
        for i, row in enumerate(rows):
            iid = str(row[self.columns[0][0]])
            values = [row.get(k) if row.get(k) not in (None, "") else "—" for k, _, _ in self.columns]
            self.tree.insert("", "end", iid=iid, values=values, tags=("even",) if i % 2 == 0 else ())
        if selected is not None and self.tree.exists(str(selected)):
            self.tree.selection_set(str(selected))

    def selected(self, silent=False):
        selection = self.tree.selection()
        if not selection:
            if not silent:
                messagebox.showwarning("Выбор записи", "Сначала выберите строку в таблице.", parent=self)
            return None
        return int(selection[0])


class CatalogPage(ttk.Frame):
    def __init__(self, parent, app, table):
        super().__init__(parent, padding=18)
        self.app, self.table = app, table
        title, self.fields, columns = CATALOG_FORMS[table]
        ttk.Label(self, text=title, style="Title.TLabel").pack(anchor="w")
        ttk.Label(self, text="Выберите строку для изменения или удаления.", style="Sub.TLabel").pack(anchor="w", pady=(2, 12))
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 12))
        self.search = tk.StringVar()
        ttk.Label(bar, text="Поиск").pack(side="left", padx=(0, 6))
        entry = ttk.Entry(bar, textvariable=self.search, width=28)
        entry.pack(side="left", padx=(0, 8))
        self.search.trace_add("write", lambda *_: self.refresh())
        ttk.Button(bar, text="+ Добавить", style="Accent.TButton", command=lambda: self.edit()).pack(side="left", padx=3)
        ttk.Button(bar, text="Изменить", command=self.edit_selected).pack(side="left", padx=3)
        ttk.Button(bar, text="Удалить", command=self.delete).pack(side="left", padx=3)
        ttk.Button(bar, text="Обновить", command=self.refresh).pack(side="left", padx=3)
        self.view = TableView(self, columns)
        self.view.pack(fill="both", expand=True)
        self.view.tree.bind("<Double-1>", lambda e: self.edit_selected())
        self.count = ttk.Label(self, style="Sub.TLabel")
        self.count.pack(anchor="w", pady=(9, 0))
        self.refresh()

    def refresh(self):
        if not hasattr(self, "view"):
            return
        rows = self.app.db.catalog(self.table, self.search.get())
        self.view.fill(rows)
        self.count.config(text=f"Записей: {len(rows)}")

    def edit_selected(self):
        item_id = self.view.selected()
        if item_id is not None:
            self.edit(item_id)

    def edit(self, item_id=None):

        values = self.app.db.catalog_item(self.table, item_id) if item_id is not None else {}
        dlg = Modal(self.app.root, "Редактирование записи" if item_id else "Добавление записи", "540x300")
        row = dlg.form(self.fields, values)
        def save():
            try:
                self.app.db.save_catalog(self.table, item_id, dlg.values())
                self.app.refresh_all()
                dlg.destroy()
            except (ValueError, sqlite3.Error) as e:
                messagebox.showerror("Не удалось сохранить", error_text(e), parent=dlg)
        dlg.actions(row, save)

    def delete(self):
        item_id = self.view.selected()
        if item_id is not None and messagebox.askyesno("Удаление", "Удалить выбранную запись?", parent=self):
            try:
                self.app.db.delete_catalog(self.table, item_id)
                self.app.refresh_all()
            except sqlite3.Error as e:
                messagebox.showerror("Удаление невозможно", error_text(e), parent=self)


class OrderEditor(Modal):
    def __init__(self, app, oid=None):
        super().__init__(app.root, "Карточка заказа" if oid else "Новый заказ", "820x720")
        self.app, self.oid = app, oid
        self.minsize(720, 660)
        self.clients = {f"{r['client_id']} — {r['full_name']}": r["client_id"] for r in app.db.catalog("clients")}
        self.masters = {"Не назначен": None, **{f"{r['master_id']} — {r['full_name']}": r["master_id"] for r in app.db.catalog("masters")}}
        self.services = {f"{r['service_id']} — {r['name']} ({r['price']} ₽)": r for r in app.db.catalog("services")}
        old, lines = app.db.order(oid) if oid else ({}, [])
        self.lines = {l["service_id"]: {"name":l["name"], "quantity":l["quantity"], "price":l["unit_price"]} for l in lines}
        values = dict(old)
        values.update(client=next((k for k,v in self.clients.items() if v==old.get("client_id")), ""),
                      master=next((k for k,v in self.masters.items() if v==old.get("master_id")), "Не назначен"),
                      received_date=old.get("received_date", date.today().isoformat()),
                      status=old.get("status", "Принят"))
        fields = [("client","Клиент"),("master","Мастер"),("device","Устройство"),("fault","Неисправность"),
                  ("received_date","Дата приёма (ГГГГ-ММ-ДД)"),("due_date","Срок (ГГГГ-ММ-ДД)"),("status","Статус")]
        row = self.form(fields, values, {"client": list(self.clients), "master": list(self.masters), "status": STATUSES})
        ttk.Label(self.body, text="Услуги заказа", font=("Segoe UI", 13, "bold")).grid(row=row, column=0, columnspan=2, sticky="w", pady=(10, 4))
        tools = ttk.Frame(self.body)
        tools.grid(row=row+1, column=0, columnspan=2, sticky="ew")
        self.service_var, self.qty = tk.StringVar(), tk.StringVar(value="1")
        ttk.Combobox(tools, textvariable=self.service_var, values=list(self.services), state="readonly", width=39).pack(side="left", fill="x", expand=True)
        ttk.Label(tools, text="Кол-во").pack(side="left", padx=5)
        ttk.Entry(tools, textvariable=self.qty, width=6).pack(side="left")
        ttk.Button(tools, text="Добавить / изменить", command=self.add_line).pack(side="left", padx=5)
        self.line_view = TableView(self.body, [("service_id","№",70),("name","Услуга",240),("quantity","Кол-во",80),("price","Цена, ₽",110),("sum","Сумма, ₽",110)])
        self.line_view.tree.configure(height=4)
        self.line_view.grid(row=row+2,column=0,columnspan=2,sticky="nsew",pady=6)
        self.body.rowconfigure(row+2,weight=1)
        totalbar = ttk.Frame(self.body)
        totalbar.grid(row=row+3,column=0,columnspan=2,sticky="ew")
        ttk.Button(totalbar,text="Убрать услугу",command=self.remove_line).pack(side="left")
        self.total = ttk.Label(totalbar, font=("Segoe UI",12,"bold"))
        self.total.pack(side="right")
        self.actions(row+4,self.save)
        self.refresh_lines()

    def add_line(self):
        try:
            svc = self.services.get(self.service_var.get())
            if not svc:
                raise ValueError("Выберите услугу.")
            sid = svc["service_id"]
            qty = integer(self.qty.get(),"Количество",1,999)
            price = self.lines.get(sid, {}).get("price", svc["price"])
            self.lines[sid] = {"name":svc["name"],"quantity":qty,"price":price}
            self.refresh_lines()
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e), parent=self)

    def remove_line(self):
        sid = self.line_view.selected()
        if sid is not None:
            self.lines.pop(sid, None)
            self.refresh_lines()

    def refresh_lines(self):
        rows = [dict(l, service_id=sid, sum=l["quantity"]*l["price"]) for sid,l in self.lines.items()]
        self.line_view.fill(rows)
        self.total.config(text=f"Итого: {sum(r['sum'] for r in rows)} ₽")

    def save(self):
        v = self.values()
        try:
            if v["client"] not in self.clients:
                raise ValueError("Выберите клиента. При необходимости добавьте его во вкладке «Клиенты».")
            self.app.db.save_order(self.oid, self.clients[v["client"]], self.masters[v["master"]],
                                   v["device"], v["fault"], v["received_date"], v["due_date"],
                                   v["status"], [(sid,l["quantity"]) for sid,l in self.lines.items()])
            self.app.refresh_all()
            self.destroy()
        except (ValueError, sqlite3.Error) as e:
            messagebox.showerror("Не удалось сохранить заказ", error_text(e), parent=self)


class OrdersPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent,padding=18)
        self.app = app
        ttk.Label(self,text="Заказы на ремонт",style="Title.TLabel").pack(anchor="w")
        ttk.Label(self,text="Приём устройства, исполнители, стоимость и состояние ремонта.",style="Sub.TLabel").pack(anchor="w",pady=(2,12))
        bar = ttk.Frame(self); bar.pack(fill="x",pady=(0,8))
        self.search=tk.StringVar()
        ttk.Label(bar,text="Поиск").pack(side="left")
        ttk.Entry(bar,textvariable=self.search,width=27).pack(side="left",padx=7)
        self.status=tk.StringVar(value="Все")
        ttk.Combobox(bar,textvariable=self.status,values=("Все",*STATUSES),state="readonly",width=18).pack(side="left")
        self.search.trace_add("write",lambda *_:self.refresh())
        self.status.trace_add("write",lambda *_:self.refresh())
        actions=ttk.Frame(self);actions.pack(fill="x",pady=(0,12))
        for title,fn in [("+ Новый заказ",lambda: OrderEditor(app)),("Изменить",self.edit),
                         ("Статус",self.change_status),("Удалить",self.delete),("Квитанция",self.receipt),
                         ("Обновить",self.refresh)]:
            ttk.Button(actions,text=title,command=fn,style="Accent.TButton" if title.startswith("+") else "TButton").pack(side="left",padx=(0,7))
        self.view=TableView(self,ORDER_COLS);self.view.pack(fill="both",expand=True)
        self.view.tree.bind("<Double-1>",lambda e:self.edit())
        self.count=ttk.Label(self,style="Sub.TLabel");self.count.pack(anchor="w",pady=(8,0))
        self.refresh()
    def refresh(self):
        if not hasattr(self,"view"): return
        rows=self.app.db.orders(self.search.get(),self.status.get());self.view.fill(rows)
        self.count.config(text=f"Заказов в списке: {len(rows)}")
    def edit(self):
        oid=self.view.selected()
        if oid is not None: OrderEditor(self.app,oid)
    def change_status(self):
        oid=self.view.selected()
        if oid is None:return
        old,_=self.app.db.order(oid)
        dlg=Modal(self.app.root,f"Статус заказа № {oid}","420x190")
        row=dlg.form([("status","Статус")],old,{"status":STATUSES})
        def save():
            try:self.app.db.set_status(oid,dlg.values()["status"]);self.app.refresh_all();dlg.destroy()
            except (ValueError,sqlite3.Error) as e:messagebox.showerror("Ошибка",error_text(e),parent=dlg)
        dlg.actions(row,save)
    def delete(self):
        oid=self.view.selected()
        if oid is None:return
        if not messagebox.askyesno("Удаление",f"Удалить заказ № {oid} и его услуги? Для истории лучше выбрать статус «Отменён».",parent=self):return
        try:self.app.db.delete_order(oid);self.app.refresh_all()
        except sqlite3.Error as e:messagebox.showerror("Ошибка",error_text(e),parent=self)
    def receipt(self):
        oid=self.view.selected()
        if oid is None:return
        try:
            path=self.app.db.receipt(oid)
            try:webbrowser.open(path.as_uri())
            except Exception:pass
            messagebox.showinfo("Квитанция сформирована",f"Файл сохранён:\n{path}\n\nОткройте в браузере для печати.",parent=self)
        except (OSError,ValueError,sqlite3.Error) as e:messagebox.showerror("Ошибка",error_text(e),parent=self)


class StatsPage(ttk.Frame):
    LABELS=[("all_orders","Всего заказов"),("done","Готово и выдано"),("completed_sum","Сумма выданных заказов, ₽"),
            ("average","Средняя стоимость, ₽"),("minimum","Минимальная стоимость, ₽"),("maximum","Максимальная стоимость, ₽")]
    def __init__(self,parent,app):
        super().__init__(parent,padding=18);self.app=app
        ttk.Label(self,text="Статистика мастерской",style="Title.TLabel").pack(anchor="w")
        ttk.Label(self,text="Средняя, минимальная и максимальная стоимость — без отменённых заказов.",style="Sub.TLabel").pack(anchor="w",pady=8)
        box=ttk.Frame(self);box.pack(fill="x",pady=12);self.labels={}
        for i,(key,label) in enumerate(self.LABELS):
            f=tk.Frame(box,bg="white",highlightbackground="#d9e5e9",highlightthickness=1,padx=18,pady=14)
            f.grid(row=i//3,column=i%3,sticky="nsew",padx=6,pady=6)
            box.columnconfigure(i%3,weight=1)
            tk.Label(f,text=label,bg="white",fg=GRAY,font=("Segoe UI",10)).pack(anchor="w")
            v=tk.Label(f,text="—",bg="white",fg=TEAL,font=("Segoe UI",24,"bold"));v.pack(anchor="w",pady=4);self.labels[key]=v
        ttk.Button(self,text="Обновить",command=self.refresh).pack(anchor="w")
        self.refresh()
    def refresh(self):
        if not hasattr(self,"labels"):return
        data=self.app.db.statistics()
        for key,label in self.labels.items():
            value=data[key]
            label.config(text=(f"{value:,.2f}".replace(","," ").replace(".",",") if key=="average" else f"{int(value):,}".replace(","," ")))


class UsersPage(ttk.Frame):
    def __init__(self,parent,app):
        super().__init__(parent,padding=18);self.app=app
        ttk.Label(self,text="Пользователи",style="Title.TLabel").pack(anchor="w")
        ttk.Label(self,text="Управление ролями и паролями. Пароли в таблице не отображаются.",style="Sub.TLabel").pack(anchor="w",pady=8)
        bar=ttk.Frame(self);bar.pack(fill="x",pady=8)
        ttk.Button(bar,text="+ Добавить",style="Accent.TButton",command=lambda:self.edit()).pack(side="left",padx=4)
        ttk.Button(bar,text="Изменить",command=self.edit_selected).pack(side="left",padx=4)
        ttk.Button(bar,text="Удалить",command=self.delete).pack(side="left",padx=4)
        self.view=TableView(self,[("user_id","№",80),("login","Логин",250),("role","Роль",240)]);self.view.pack(fill="both",expand=True);self.refresh()
    def refresh(self): self.view.fill(self.app.db.users())
    def edit_selected(self):
        uid=self.view.selected()
        if uid is not None:self.edit(uid)
    def edit(self,uid=None):
        values=next((r for r in self.app.db.users() if r["user_id"]==uid),{"role":"employee"})
        dlg=Modal(self.app.root,"Пользователь","500x280")
        fields=[("login","Логин"),("password","Пароль"),("role","Роль")] if uid is None else [("password","Новый пароль (необязательно)"),("role","Роль")]
        row=dlg.form(fields,values,{"role":("admin","employee")},secret=("password",))
        def save():
            v=dlg.values()
            try:
                if uid is None:self.app.db.register(v["login"],v["password"],v["role"])
                else:self.app.db.change_user(uid,v["role"],v["password"],self.app.user["user_id"])
                self.refresh();dlg.destroy()
            except (ValueError,sqlite3.Error) as e:messagebox.showerror("Ошибка",error_text(e),parent=dlg)
        dlg.actions(row,save)
    def delete(self):
        uid=self.view.selected()
        if uid is None or not messagebox.askyesno("Удаление","Удалить пользователя?",parent=self):return
        try:self.app.db.delete_user(uid,self.app.user["user_id"]);self.refresh()
        except (ValueError,sqlite3.Error) as e:messagebox.showerror("Ошибка",error_text(e),parent=self)


class WorkshopApp:
    def __init__(self, root, db=None):
        self.root=root;self.db=db or Database();self.user=None;self.pages=[]
        root.title("Ремонтная мастерская")
        root.geometry("1180x760");root.minsize(940,650)
        configure(root);root.protocol("WM_DELETE_WINDOW",self.close)
        self.login_screen()
    def clear(self):
        for child in self.root.winfo_children():child.destroy()
        self.pages=[]
    def login_screen(self):
        self.clear()
        shell=tk.Frame(self.root,bg=NAVY);shell.pack(fill="both",expand=True)
        card=tk.Frame(shell,bg="white",padx=38,pady=30,highlightthickness=1,highlightbackground="#dce8ed")
        card.place(relx=.5,rely=.5,anchor="center")
        tk.Label(card,text="РЕМОНТНАЯ МАСТЕРСКАЯ",font=("Segoe UI",10,"bold"),fg=TEAL,bg="white").pack(anchor="w")
        tk.Label(card,text="Вход сотрудника",font=("Segoe UI",24,"bold"),fg=NAVY,bg="white").pack(anchor="w",pady=(12,22))
        self.login=tk.StringVar();self.password=tk.StringVar()
        for label,var,mask in [("Логин",self.login,""),("Пароль",self.password,"*")]:
            tk.Label(card,text=label,bg="white",fg=INK,font=("Segoe UI",10)).pack(anchor="w",pady=(7,2))
            entry=ttk.Entry(card,textvariable=var,width=38,show=mask);entry.pack(fill="x")
            if not mask:entry.focus_set()
        ttk.Button(card,text="Войти",style="Accent.TButton",command=self.sign_in).pack(fill="x",pady=(21,8))
        ttk.Button(card,text="Зарегистрировать сотрудника",command=self.register_dialog).pack(fill="x")
        self.root.bind("<Return>",lambda e:self.sign_in())
    def sign_in(self):
        user=self.db.authenticate(self.login.get(),self.password.get())
        if not user:messagebox.showerror("Вход не выполнен","Неверный логин или пароль.",parent=self.root);return
        self.user=user;self.main_screen()
    def register_dialog(self):
        dlg=Modal(self.root,"Регистрация сотрудника","500x280")
        row=dlg.form([("login","Логин"),("password","Пароль (от 8 символов)"),("repeat","Повторите пароль")],secret=("password","repeat"))
        def save():
            v=dlg.values()
            try:
                if v["password"]!=v["repeat"]:raise ValueError("Пароли не совпадают.")
                self.db.register(v["login"],v["password"])
                self.login.set(v["login"]);self.password.set("");dlg.destroy()
                messagebox.showinfo("Готово","Учётная запись сотрудника создана. Войдите с новым паролем.",parent=self.root)
            except (ValueError,sqlite3.Error) as e:messagebox.showerror("Ошибка",error_text(e),parent=dlg)
        dlg.actions(row,save,"Зарегистрироваться")
    def main_screen(self):
        self.root.unbind("<Return>");self.clear()
        header=tk.Frame(self.root,bg=NAVY,padx=21,pady=12);header.pack(fill="x")
        tk.Label(header,text="Ремонтная мастерская",bg=NAVY,fg="white",font=("Segoe UI",18,"bold")).pack(side="left")
        ttk.Button(header,text="Выход",command=self.logout).pack(side="right",padx=(12,0))
        tk.Label(header,text=f"{self.user['login']}  |  {'Администратор' if self.user['role']=='admin' else 'Сотрудник'}",
                 bg=NAVY,fg="#d9e8ef",font=("Segoe UI",10)).pack(side="right")
        self.tabs=ttk.Notebook(self.root);self.tabs.pack(fill="both",expand=True,padx=16,pady=14)
        for table in ("clients","masters","services"):
            page=CatalogPage(self.tabs,self,table);self.tabs.add(page,text=CATALOG_FORMS[table][0]);self.pages.append(page)
        self.orders_page=OrdersPage(self.tabs,self);self.tabs.insert(0,self.orders_page,text="Заказы");self.pages.insert(0,self.orders_page)
        stats=StatsPage(self.tabs,self);self.tabs.add(stats,text="Статистика");self.pages.append(stats)
        if self.user["role"]=="admin":
            users=UsersPage(self.tabs,self);self.tabs.add(users,text="Пользователи");self.pages.append(users)
        self.tabs.select(self.orders_page)
        self.tabs.bind("<<NotebookTabChanged>>",lambda e:self.refresh_all())
    def refresh_all(self):
        for page in self.pages:page.refresh()
    def logout(self):
        self.user=None;self.login_screen()
    def close(self):
        self.db.close();self.root.destroy()


if __name__=="__main__":
    root=tk.Tk()
    app=WorkshopApp(root)
    root.mainloop()
