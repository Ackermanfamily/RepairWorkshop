
from kivy.config import Config
Config.set("graphics","width","1200")
Config.set("graphics","height","760")
Config.set("graphics","minimum_width","950")
Config.set("graphics","minimum_height","650")
from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp,sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget
import sqlite3, webbrowser
from datetime import date
from database import Database, STATUSES, integer

BG=(.94,.96,.97,1); WHITE=(1,1,1,1); NAVY=(.075,.18,.27,1); TEAL=(.055,.46,.43,1); INK=(.08,.17,.23,1); GRAY=(.35,.43,.48,1); LINE=(.86,.91,.93,1); RED=(.65,.18,.18,1)
CAT={
 "clients":("Клиенты",[("full_name","ФИО"),("phone","Телефон"),("email","Электронная почта")],
            [("client_id","№",.09),("full_name","ФИО",.31),("phone","Телефон",.25),("email","Электронная почта",.35)]),
 "masters":("Мастера",[("full_name","ФИО"),("specialization","Специализация"),("phone","Телефон")],
            [("master_id","№",.09),("full_name","ФИО",.32),("specialization","Специализация",.33),("phone","Телефон",.26)]),
 "services":("Услуги",[("name","Название"),("description","Описание"),("price","Цена, руб.")],
            [("service_id","№",.09),("name","Услуга",.30),("description","Описание",.43),("price","Цена, ₽",.18)])}
ORD=[("order_id","№",.06),("client","Клиент",.16),("device","Устройство",.18),("master","Мастер",.16),("received_date","Принят",.11),("due_date","Срок",.11),("status","Статус",.12),("total","Сумма, ₽",.10)]
class Panel(BoxLayout):
 def __init__(self,color=WHITE,**kw):
  super().__init__(**kw)
  with self.canvas.before:Color(*color);self.rect=Rectangle(pos=self.pos,size=self.size)
  self.bind(size=self.sync,pos=self.sync)
 def sync(self,*_):self.rect.pos=self.pos;self.rect.size=self.size

def lab(t,size=15,color=INK,bold=False,h=35,**kw):
 l=Label(text=str(t),font_size=sp(size),color=color,bold=bold,halign="left",valign="middle",size_hint_y=None,height=dp(h),shorten=True,shorten_from="right",**kw)
 l.bind(size=lambda o,v:setattr(o,"text_size",v));return l
def btn(t,fn,primary=False,w=None,h=40):
 b=Button(text=t,font_size=sp(14),bold=primary,background_normal="",background_down="",background_color=TEAL if primary else LINE,color=WHITE if primary else INK,size_hint_y=None,height=dp(h))
 if w:b.size_hint_x=None;b.width=dp(w)
 b.bind(on_release=lambda *_:fn());return b
def entry(t="",hint="",password=False):
 return TextInput(text=str(t or ""),hint_text=hint,password=password,multiline=False,background_normal="",background_active="",background_color=WHITE,foreground_color=INK,font_size=sp(15),padding=[dp(10),dp(10)],size_hint_y=None,height=dp(43))
def spin(values,current=None):
 return Spinner(text=current if current is not None else (values[0] if values else ""),values=list(values),background_normal="",background_color=LINE,color=INK,size_hint_y=None,height=dp(43))
def error_text(e):
 if isinstance(e,sqlite3.IntegrityError):
  if "FOREIGN KEY" in str(e):return "Запись связана с другим объектом. Проверьте заказы."
  if "UNIQUE" in str(e):return "Запись уже существует. Проверьте уникальные поля."
  return "Проверьте ограничения базы данных."
 return str(e)

class Desktop(App):
 title="Ремонтная мастерская — рабочее место"
 def __init__(self,db=None,**kw):super().__init__(**kw);self.db=db or Database();self.user=None;self.page="orders";self.selected=None;self.query="";self.filter="Все"
 def build(self):
  Window.clearcolor=BG;self.rootbox=BoxLayout(orientation="vertical");self.login_screen();return self.rootbox
 def notice(self,title,msg,yes=None):
  body=BoxLayout(orientation="vertical",padding=dp(15),spacing=dp(15))
  message=Label(text=str(msg),color=WHITE,halign="left",valign="middle",font_size=sp(16))
  message.bind(size=lambda o,v:setattr(o,"text_size",v));body.add_widget(message)
  bar=BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(10));body.add_widget(bar)
  pop=Popup(title=title,content=body,size_hint=(None,None),size=(dp(510),dp(230)),auto_dismiss=False)
  self.popup=pop
  if yes:
   bar.add_widget(btn("Отмена",pop.dismiss));bar.add_widget(btn("Подтвердить",lambda:(pop.dismiss(),yes()),True))
  else:bar.add_widget(btn("OK",pop.dismiss,True))
  pop.open()
 def safe(self,fn):
  try:return fn()
  except (ValueError,sqlite3.Error,OSError) as e:self.notice("Ошибка",error_text(e))
 def login_screen(self):
  self.rootbox.clear_widgets();bg=Panel(color=NAVY,padding=dp(20));self.rootbox.add_widget(bg)
  center=BoxLayout(orientation="vertical",spacing=dp(8),size_hint=(None,None),width=dp(435),height=dp(360),pos_hint={"center_x":.5,"center_y":.5},padding=dp(25))

  from kivy.uix.anchorlayout import AnchorLayout
  a=AnchorLayout();bg.add_widget(a);card=Panel(color=WHITE,orientation="vertical",spacing=dp(8),padding=dp(25),size_hint=(None,None),size=(dp(435),dp(360)));a.add_widget(card)
  card.add_widget(lab("РЕМОНТНАЯ МАСТЕРСКАЯ",13,TEAL,True))
  card.add_widget(lab("Вход сотрудника",26,NAVY,True,45));self.login=entry(hint="Логин");self.password=entry(hint="Пароль",password=True)
  card.add_widget(self.login);card.add_widget(self.password)
  card.add_widget(btn("Войти",self.sign_in,True,h=48));card.add_widget(btn("Регистрация сотрудника",self.register,h=43))
 def sign_in(self):
  u=self.db.authenticate(self.login.text,self.password.text)
  if not u:self.notice("Вход не выполнен","Неверный логин или пароль.");return
  self.user=u;self.page="orders";self.query="";self.filter="Все";self.main_screen()
 def form_popup(self,title,fields,values,save,choices=None,passwords=()):
  choices=choices or {};body=BoxLayout(orientation="vertical",padding=dp(15),spacing=dp(6));inputs={}
  for k,caption in fields:
   body.add_widget(lab(caption,14,WHITE,True,25))
   inputs[k]=spin(choices[k],str(values.get(k,choices[k][0]))) if k in choices else entry(values.get(k,""),password=k in passwords)
   body.add_widget(inputs[k])
  self.form_inputs=inputs
  bar=BoxLayout(size_hint_y=None,height=dp(45),spacing=dp(8));body.add_widget(bar)
  pop=Popup(title=title,content=body,size_hint=(None,None),size=(dp(520),dp(105+len(fields)*76)),auto_dismiss=False)
  self.popup=pop
  def commit():
   try:save({k:v.text for k,v in inputs.items()});pop.dismiss()
   except (ValueError,sqlite3.Error,OSError) as e:self.notice("Ошибка",error_text(e))
  self.form_commit=commit
  bar.add_widget(btn("Отмена",pop.dismiss));bar.add_widget(btn("Сохранить",commit,True));pop.open()
 def register(self):
  def save(v):
   if v["password"]!=v["repeat"]:raise ValueError("Пароли не совпадают.")
   self.db.register(v["login"],v["password"]);self.login.text=v["login"]
  self.form_popup("Регистрация",[("login","Логин"),("password","Пароль"),("repeat","Повтор пароля")],{},save,passwords=("password","repeat"))
 def main_screen(self):
  self.rootbox.clear_widgets()
  header=Panel(color=NAVY,orientation="horizontal",size_hint_y=None,height=dp(66),padding=[dp(20),dp(10)],spacing=dp(10))
  header.add_widget(lab("Ремонтная мастерская",25,WHITE,True,46))
  header.add_widget(lab(self.user["login"]+" · "+("Администратор" if self.user["role"]=="admin" else "Сотрудник"),14,WHITE,False,46,size_hint_x=.32))
  header.add_widget(btn("Выход",self.logout,w=95));self.rootbox.add_widget(header)
  nav=Panel(color=LINE,size_hint_y=None,height=dp(55),padding=[dp(15),dp(7)],spacing=dp(8))
  pages=[("orders","Заказы"),("clients","Клиенты"),("masters","Мастера"),("services","Услуги"),("stats","Статистика")]
  if self.user["role"]=="admin":pages.append(("users","Пользователи"))
  for key,title in pages:nav.add_widget(btn(title,lambda k=key:self.switch(k),key==self.page))
  self.rootbox.add_widget(nav)
  self.content=BoxLayout(orientation="vertical",padding=dp(19),spacing=dp(10));self.rootbox.add_widget(self.content)
  self.render_page()
 def logout(self):self.user=None;self.login_screen()
 def switch(self,page):self.page=page;self.selected=None;self.query="";self.filter="Все";self.main_screen()
 def render_page(self):
  self.content.clear_widgets()
  title={"orders":"Заказы на ремонт","stats":"Статистика мастерской","users":"Пользователи"}.get(self.page,CAT.get(self.page,("",))[0])
  self.content.add_widget(lab(title,25,NAVY,True,42))
  if self.page=="stats":
   data=self.db.statistics();grid=GridLayout(cols=3,spacing=dp(12),size_hint_y=None,height=dp(240))
   for key,name in [("all_orders","Всего заказов"),("done","Готово и выдано"),("completed_sum","Сумма выданных, ₽"),("average","Средняя стоимость, ₽"),("minimum","Минимум, ₽"),("maximum","Максимум, ₽")]:
    p=Panel(orientation="vertical",padding=dp(16));p.add_widget(lab(name,15,GRAY,False,30));p.add_widget(lab(f"{data[key]:.2f}" if key=="average" else data[key],28,TEAL,True,55));grid.add_widget(p)
   self.content.add_widget(grid);self.content.add_widget(Widget());return
  bar=BoxLayout(size_hint_y=None,height=dp(43),spacing=dp(7))
  if self.page!="users":
   self.search=entry(self.query,"Поиск");self.search.size_hint_x=.9;bar.add_widget(self.search)
   self.search.bind(text=lambda _,v:self.query_changed(v))
  if self.page=="orders":
   st=spin(("Все",*STATUSES),self.filter);st.size_hint_x=.65;st.bind(text=lambda _,v:self.filter_changed(v));bar.add_widget(st)
  bar.add_widget(btn("+ Добавить",lambda:self.edit(None),True))
  bar.add_widget(btn("Изменить",lambda:self.with_selected(self.edit)))
  bar.add_widget(btn("Удалить",lambda:self.with_selected(self.delete)))
  if self.page=="orders":
   bar.add_widget(btn("Статус",lambda:self.with_selected(self.change_status)))
   bar.add_widget(btn("Квитанция",lambda:self.with_selected(self.receipt)))
  self.content.add_widget(bar)
  self.gridholder=BoxLayout(orientation="vertical");self.content.add_widget(self.gridholder)
  self.count=lab("",14,GRAY);self.content.add_widget(self.count);self.refresh()
 def query_changed(self,v):self.query=v;self.refresh()
 def filter_changed(self,v):self.filter=v;self.refresh()
 def refresh(self):
  if self.page=="stats":self.render_page();return
  if self.page=="orders":rows=self.db.orders(self.query,self.filter);cols=ORD
  elif self.page=="users":rows=self.db.users();cols=[("user_id","№",.15),("login","Логин",.5),("role","Роль",.35)]
  else:rows=self.db.catalog(self.page,self.query);cols=CAT[self.page][2]
  self.gridholder.clear_widgets()
  header=Panel(color=LINE,size_hint_y=None,height=dp(43),padding=[dp(10),0],spacing=dp(5))
  for _,title,w in cols:header.add_widget(lab(title,14,NAVY,True,43,size_hint_x=w))
  self.gridholder.add_widget(header)
  scroll=ScrollView(do_scroll_x=False)
  body=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(2));body.bind(minimum_height=body.setter("height"));scroll.add_widget(body);self.gridholder.add_widget(scroll)
  for i,r in enumerate(rows):
   oid=r[cols[0][0]]
   panel=Panel(color=(.79,.92,.90,1) if self.selected==oid else (WHITE if i%2 else (.97,.98,.99,1)),size_hint_y=None,height=dp(45),padding=[dp(10),0],spacing=dp(5))
   for key,_,w in cols:
    b=Button(text=str(r.get(key) if r.get(key) not in ("",None) else "—"),font_size=sp(14),color=INK,background_color=(0,0,0,0),background_normal="",size_hint_x=w,halign="left",valign="middle",shorten=True,shorten_from="right")
    b.bind(size=lambda o,v:setattr(o,"text_size",v),on_release=lambda _,x=oid:self.select(x));panel.add_widget(b)
   body.add_widget(panel)
  self.count.text=f"Записей: {len(rows)}   |   "+(f"Выбрана запись № {self.selected}" if self.selected is not None else "Выберите строку")
 def select(self,oid):self.selected=oid;self.refresh()
 def with_selected(self,fn):
  if self.selected is None:self.notice("Выбор записи","Сначала выберите строку.");return
  self.safe(lambda:fn(self.selected))
 def edit(self,oid):
  if self.page=="orders":self.order_form(oid);return
  if self.page=="users":
   row=next((x for x in self.db.users() if x["user_id"]==oid),{"role":"employee"})
   fields=[("login","Логин"),("password","Пароль"),("role","Роль")] if oid is None else [("password","Новый пароль (необязательно)"),("role","Роль")]
   def save(v):
    if oid is None:self.db.register(v["login"],v["password"],v["role"])
    else:self.db.change_user(oid,v["role"],v["password"],self.user["user_id"])
    self.refresh()
   self.form_popup("Пользователь",fields,row,save,{"role":("admin","employee")},("password",));return
  page=self.page;fields=CAT[page][1];row=self.db.catalog_item(page,oid) if oid else {}
  def save(v):self.db.save_catalog(page,oid,v);self.refresh()
  self.form_popup("Новая запись" if oid is None else "Редактирование записи",fields,row,save)
 def delete(self,oid):
  page=self.page
  def action():
   def remove():
    if page=="orders":self.db.delete_order(oid)
    elif page=="users":self.db.delete_user(oid,self.user["user_id"])
    else:self.db.delete_catalog(page,oid)
    self.selected=None;self.refresh()
   self.safe(remove)
  self.notice("Подтверждение",f"Удалить запись № {oid}? Связанные данные могут запрещать удаление.",action)
 def change_status(self,oid):
  old,_=self.db.order(oid)
  self.form_popup(f"Статус заказа № {oid}",[("status","Статус")],old,lambda v:(self.db.set_status(oid,v["status"]),self.refresh()),{"status":STATUSES})
 def receipt(self,oid):
  path=self.db.receipt(oid)
  try:webbrowser.open(path.as_uri())
  except Exception:pass
  self.notice("Квитанция сформирована",str(path))
 def order_form(self,oid):
  old,lines=self.db.order(oid) if oid else ({},[])
  clients={f"{r['client_id']} — {r['full_name']}":r["client_id"] for r in self.db.catalog("clients")}
  masters={"Не назначен":None,**{f"{r['master_id']} — {r['full_name']}":r["master_id"] for r in self.db.catalog("masters")}}
  services={f"{r['service_id']} — {r['name']} ({r['price']} ₽)":r for r in self.db.catalog("services")}
  if not clients or not services:raise ValueError("Сначала создайте клиента и услугу.")
  chosen={r["service_id"]:{"name":r["name"],"qty":r["quantity"],"price":r["unit_price"]} for r in lines}
  body=BoxLayout(orientation="vertical",padding=dp(12),spacing=dp(7));grid=GridLayout(cols=2,size_hint_y=None,height=dp(7*46),spacing=dp(5))
  inputs={}
  for k,title,widget in [
   ("client","Клиент",spin(list(clients),next((n for n,i in clients.items() if i==old.get("client_id")),None))),
   ("master","Мастер",spin(list(masters),next((n for n,i in masters.items() if i==old.get("master_id")),None))),
   ("device","Устройство",entry(old.get("device",""))),("fault","Неисправность",entry(old.get("fault",""))),
   ("received","Дата приёма (ГГГГ-ММ-ДД)",entry(old.get("received_date",date.today().isoformat()))),
   ("due","Срок ремонта (ГГГГ-ММ-ДД)",entry(old.get("due_date",""))),
   ("status","Статус",spin(STATUSES,old.get("status","Принят")))]:
   grid.add_widget(lab(title,14,WHITE,False,43));grid.add_widget(widget);inputs[k]=widget
  body.add_widget(grid)
  tools=BoxLayout(size_hint_y=None,height=dp(43),spacing=dp(6));svc=spin(list(services));qty=entry("1");qty.size_hint_x=.19
  tools.add_widget(svc);tools.add_widget(qty)
  names=Label(text="",color=WHITE,halign="left",valign="top",font_size=sp(15))
  names.bind(size=lambda o,v:setattr(o,"text_size",v))
  list_scroll=ScrollView(do_scroll_x=False,size_hint_y=None,height=dp(103))
  names.size_hint_y=None;names.height=dp(100);names.bind(texture_size=lambda o,v:setattr(o,"height",max(dp(100),v[1])))
  list_scroll.add_widget(names)
  def update():names.text="\n".join(f"{r['name']} × {r['qty']} = {r['qty']*r['price']} ₽" for r in chosen.values())+f"\nИтого: {sum(r['qty']*r['price'] for r in chosen.values())} ₽"
  def add():
   def action():
    r=services[svc.text];sid=r["service_id"];n=integer(qty.text,"Количество",1,999)
    chosen[sid]={"name":r["name"],"qty":n,"price":chosen.get(sid,{}).get("price",r["price"])};update()
   self.safe(action)
  def remove():
   r=services.get(svc.text)
   if r:chosen.pop(r["service_id"],None);update()
  tools.add_widget(btn("Добавить / изменить",add));tools.add_widget(btn("Убрать",remove));body.add_widget(tools);body.add_widget(list_scroll);update()
  pop=Popup(title=f"Заказ № {oid}" if oid else "Новый заказ",content=body,size_hint=(None,None),size=(dp(820),dp(660)),auto_dismiss=False)
  self.popup=pop;self.order_inputs=inputs;self.order_add=add;self.order_svc=svc;self.order_qty=qty
  def save():
   def action():
    self.db.save_order(oid,clients[inputs["client"].text],masters[inputs["master"].text],inputs["device"].text,inputs["fault"].text,inputs["received"].text,inputs["due"].text,inputs["status"].text,[(sid,r["qty"]) for sid,r in chosen.items()]);pop.dismiss();self.refresh()
   self.safe(action)
  self.order_commit=save
  bar=BoxLayout(size_hint_y=None,height=dp(45),spacing=dp(8));bar.add_widget(btn("Отмена",pop.dismiss));bar.add_widget(btn("Сохранить заказ",save,True));body.add_widget(bar);pop.open()
 def on_stop(self):self.db.close()

if __name__=="__main__":Desktop().run()
