import React, { createContext, useContext, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, KeyboardAvoidingView, Modal, Platform, Pressable,
  ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider, SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { orderStore } from './src/storage';
import { STATUSES, CATEGORIES, SORT_MODES, COMPLETION_FILTERS, STORAGE_KEY, categoryOptions, filterOrders, statistics } from './src/orders';

const C = { navy: '#102d40', teal: '#087e83', dark: '#152e3b', muted: '#647985',
  bg: '#edf3f5', white: '#fff', line: '#dce6e9', red: '#a62c39' };
const fmt = value => String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + ' ₽';
const blank = { clientName: '', device: '', category: 'Ноутбуки', fault: '', price: '', status: 'Принят' };
const tone = {
  'Принят': ['#e7edf5','#415e7a'], 'Диагностика': ['#e9ebfb','#6556a5'],
  'Согласование': ['#fff0d6','#8c5c15'], 'В ремонте': ['#fff1dc','#92601c'],
  'Готов': ['#dff4e8','#14724c'], 'Выдан': ['#dff4e8','#14724c'], 'Отменён': ['#fbe7e9','#ac3440']
};

function Button({ title, onPress, variant='primary', disabled=false, style }) {
  return <Pressable accessibilityRole="button" disabled={disabled} onPress={onPress}
    style={({pressed})=>[s.button, variant==='secondary'&&s.secondary, variant==='danger'&&s.danger,
      pressed&&{opacity:.83}, disabled&&{opacity:.55}, style]}>
    <Text style={[s.buttonLabel,variant==='secondary'&&{color:C.teal},variant==='danger'&&{color:C.red}]}>{title}</Text>
  </Pressable>;
}
function Chip({ label, selected, onPress }) {
  return <Pressable accessibilityRole="button" accessibilityState={{selected}} onPress={onPress}
    style={[s.chip, selected&&s.chipSelected]}>
      <Text style={[s.chipLabel, selected&&{color:C.white}]}>{label}</Text>
    </Pressable>;
}
function Field({ label, value, onChangeText, placeholder, multiline, keyboardType, maxLength }) {
  return <View style={s.field}><Text style={s.fieldLabel}>{label}</Text>
    <TextInput accessibilityLabel={label} value={value} onChangeText={onChangeText}
      placeholder={placeholder} placeholderTextColor="#91a2ac" multiline={multiline}
      keyboardType={keyboardType} maxLength={maxLength} style={[s.input,multiline&&s.multiline]}/>
  </View>;
}
function OrderCard({ order, onPress }) {
  const [bg, color] = tone[order.status];
  return <Pressable accessibilityRole="button" accessibilityLabel={'Заказ № '+order.id+' '+order.device}
    onPress={onPress} style={({pressed})=>[s.order,pressed&&{opacity:.8}]}>
    <View style={s.between}><Text style={s.orderNo}>ЗАКАЗ № {order.id}</Text>
      <View style={[s.badge,{backgroundColor:bg}]}><Text style={[s.badgeText,{color}]}>{order.status}</Text></View>
    </View>
    <Text style={s.device}>{order.device}</Text>
    <Text style={s.category}>{order.category} · {order.completed ? 'Завершён' : 'Не завершён'}</Text>
    <Text style={s.client}>{order.clientName}</Text>
    <Text style={s.fault} numberOfLines={2}>{order.fault}</Text>
    <View style={s.orderBottom}><Text style={s.price}>{fmt(order.price)}</Text><Text style={s.link}>Подробнее  ›</Text></View>
  </Pressable>;
}

const Stack = createNativeStackNavigator();
const Tabs = createBottomTabNavigator();
const OrdersContext = createContext(null);

function useOrders() {
  return useContext(OrdersContext);
}

function OrdersProvider({children}) {
  const [orders,setOrders]=useState([]);
  const [ready,setReady]=useState(false);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState('');
  const [notice,setNotice]=useState('');

  async function load() {
    setLoading(true); setError('');
    try { setOrders(await orderStore.load()); setReady(true); }
    catch (e) { setReady(false); setError('Не удалось загрузить заказы: '+e.message); }
    finally { setLoading(false); }
  }
  useEffect(()=>{load();},[]);

  async function saveOrder(form,id) {
    const updated=await orderStore.save(form,id);
    setOrders(updated);
    setNotice(id===null?'Заказ добавлен и сохранён.':'Изменения сохранены.');
  }

  async function removeOrder(id) {
    setOrders(await orderStore.remove(id));
    setNotice('Заказ удалён из хранилища.');
  }

  return <OrdersContext.Provider value={{orders,ready,loading,error,notice,setNotice,load,saveOrder,removeOrder}}>
    {children}
  </OrdersContext.Provider>;
}

function Header({title,backLabel,onBack,disabled=false}) {
  return <View style={s.header}><View>
    {onBack ? <Pressable accessibilityRole="button" onPress={onBack} disabled={disabled}>
      <Text style={s.back}>{backLabel}</Text>
    </Pressable> : <Text style={s.brand}>РЕМОНТНАЯ МАСТЕРСКАЯ</Text>}
    <Text style={s.title}>{title}</Text>
    </View><View style={s.mark}><Text style={s.markText}>РМ</Text></View>
  </View>;
}

function LoadingState({loading,error,load}) {
  return loading ? <View style={s.center}><ActivityIndicator color={C.teal} size="large"/><Text style={s.muted}>Загрузка заказов…</Text></View> :
    <View style={s.center}><Text style={s.error}>{error}</Text><Button title="Повторить" onPress={load}/></View>;
}

function OrdersScreen({navigation}) {
  const {orders,ready,loading,error,notice,setNotice,load}=useOrders();
  const [query,setQuery]=useState('');
  const [category,setCategory]=useState('all');
  const [completion,setCompletion]=useState('all');
  const [sort,setSort]=useState('original');
  const [menu,setMenu]=useState(null);

  const stats=statistics(orders);
  const visible=filterOrders(orders,query,category,completion,sort);
  const categories=categoryOptions(orders);
  const categoryChoices=[{id:'all',label:'Все категории'}, ...categories.map(value=>({id:value,label:value}))];
  const currentSort=SORT_MODES.find(option=>option.id===sort);

  useEffect(()=>{
    if (category !== 'all' && !categoryOptions(orders).includes(category)) setCategory('all');
  },[orders,category]);

  function reset() {
    setQuery(''); setCategory('all'); setCompletion('all'); setSort('original'); setNotice('');
  }

  return <SafeAreaView style={s.safe} edges={['top','left','right']}>
    <StatusBar style="light"/>
    <Header title="Заказы"/>
    {!ready||loading ? <LoadingState loading={loading} error={error} load={load}/> : <>
      <FlatList
        style={s.scroll}
        contentContainerStyle={s.body}
        data={visible}
        keyExtractor={order=>String(order.id)}
        keyboardShouldPersistTaps="handled"
        renderItem={({item})=><OrderCard order={item} onPress={()=>navigation.navigate('EditOrder',{id:item.id})}/>}
        ListHeaderComponent={<View style={s.listHeader}>
        <View style={s.kpis}>
          {[['Всего',stats.total],['В работе',stats.active],['Готово',stats.completed]].map(([label,value])=>
            <View style={s.kpi} key={label}><Text style={s.kpiValue}>{value}</Text><Text style={s.kpiLabel}>{label}</Text></View>)}
        </View>
        {notice!==''&&<Pressable onPress={()=>setNotice('')} style={s.notice}><Text style={s.noticeText}>{notice}</Text></Pressable>}
        {error!==''&&<Text style={s.error}>{error}</Text>}

          <TextInput accessibilityLabel="Поиск заказов" value={query} onChangeText={setQuery}
            placeholder="Номер, клиент, устройство…" placeholderTextColor="#7d929d" style={s.search}/>
          <View style={s.filterRow}>
            <View style={{flex:1}}>
              <Text style={s.filterLabel}>Категория</Text>
              <Pressable accessibilityRole="button" accessibilityLabel={'Категория: '+(category==='all'?'Все категории':category)}
                style={s.select} onPress={()=>setMenu('category')}>
                <Text numberOfLines={1} style={s.selectText}>{category==='all'?'Все категории':category}</Text><Text style={s.selectArrow}>⌄</Text>
              </Pressable>
            </View>
            <Pressable accessibilityRole="button" onPress={reset} style={s.reset}><Text style={s.resetLabel}>Сбросить</Text></Pressable>
          </View>
          <View>
            <Text style={s.filterLabel}>Статус ремонта</Text>
            <View style={s.wrap}>{COMPLETION_FILTERS.map(item=><Chip key={item.id} label={item.label} selected={completion===item.id} onPress={()=>setCompletion(item.id)}/>)}</View>
          </View>
          <View>
            <Text style={s.filterLabel}>Сортировка</Text>
            <Pressable accessibilityRole="button" accessibilityLabel={'Сортировка: '+currentSort.label} onPress={()=>setMenu('sort')} style={s.select}>
              <Text style={s.selectText}>{currentSort.label}</Text><Text style={s.selectArrow}>⌄</Text>
            </Pressable>
          </View>
          <View style={s.between}><Text style={s.sectionTitle}>Список заказов</Text><Text style={s.muted}>Найдено: {visible.length} из {orders.length}</Text></View>
        </View>}
        ListEmptyComponent={<View style={s.empty}>
          <Text style={s.sectionTitle}>{orders.length===0?'Список пуст':'Ничего не найдено'}</Text>
          <Text style={s.muted}>{orders.length===0?'Добавьте первый заказ.':'Попробуйте изменить настройки поиска.'}</Text>
        </View>}
      />
      <View style={s.footer}>
        <Button title="+ Новый заказ" onPress={()=>navigation.navigate('CreateOrder')}/>
      </View>
    </>}
    {menu!==null&&<Modal visible transparent animationType="none" onRequestClose={()=>setMenu(null)}>
      <View style={s.overlay}>
        <View style={s.menu}>
          <Text style={s.sectionTitle}>{menu==='category'?'Выберите категорию':'Выберите сортировку'}</Text>
          {(menu==='category'?categoryChoices:SORT_MODES).map(item=>
            <Pressable key={item.id} accessibilityRole="button" accessibilityState={{selected:item.id===(menu==='category'?category:sort)}} onPress={()=>{
              if(menu==='category') setCategory(item.id); else setSort(item.id);
              setMenu(null);
            }} style={[s.menuItem,item.id===(menu==='category'?category:sort)&&s.menuSelected]}>
              <Text style={s.menuText}>{item.label}</Text><Text style={s.menuText}>{item.id===(menu==='category'?category:sort)?'✓':''}</Text>
            </Pressable>)}
          <Button title="Отмена" onPress={()=>setMenu(null)} variant="secondary"/>
        </View>
      </View>
    </Modal>}

  </SafeAreaView>;
}

function StatisticsScreen({navigation}) {
  const {orders,ready,loading,error,notice,setNotice,load}=useOrders();
  const stats=statistics(orders);
  return <SafeAreaView style={s.safe} edges={['top','left','right']}>
    <StatusBar style="light"/>
    <Header title="Статистика"/>
    {!ready||loading ? <LoadingState loading={loading} error={error} load={load}/> :
      <ScrollView style={s.scroll} contentContainerStyle={s.body}>
        <View style={s.kpis}>
          {[['Всего',stats.total],['В работе',stats.active],['Готово',stats.completed]].map(([label,value])=>
            <View style={s.kpi} key={label}><Text style={s.kpiValue}>{value}</Text><Text style={s.kpiLabel}>{label}</Text></View>)}
        </View>
        {notice!==''&&<Pressable onPress={()=>setNotice('')} style={s.notice}><Text style={s.noticeText}>{notice}</Text></Pressable>}
        {error!==''&&<Text style={s.error}>{error}</Text>}
          <View style={s.statPanel}><Text style={s.muted}>Сумма готовых и выданных заказов</Text><Text style={s.statValue}>{fmt(stats.completedSum)}</Text></View>
          <Text style={s.sectionTitle}>По статусам</Text>
          <View style={s.statPanel}>{STATUSES.map(status=>{
            const count=orders.filter(order=>order.status===status).length;
            return <View key={status} style={s.statRow}><View style={s.between}><Text style={s.client}>{status}</Text><Text style={s.device}>{count}</Text></View>
              <View style={s.track}><View style={[s.progress,{width:(orders.length?count/orders.length*100:0)+'%',backgroundColor:tone[status][1]}]}/></View>
            </View>;
          })}</View>
          <Button title="Посмотреть сохранённый JSON" variant="secondary" onPress={()=>navigation.navigate('SavedData')}/>

      </ScrollView>}
  </SafeAreaView>;
}

function OrderFormScreen({navigation,route}) {
  const {orders,setNotice,saveOrder,removeOrder}=useOrders();
  const id=route.params?.id ?? null;
  const order=id===null ? null : orders.find(item=>item.id===id);
  const [form,setForm]=useState(()=>order?{...order,price:String(order.price)}:{...blank});
  const [formError,setFormError]=useState('');
  const [confirm,setConfirm]=useState(false);
  const [busy,setBusy]=useState(false);
  const lock=useRef(false);
  const mounted=useRef(true);
  useEffect(()=>{
    mounted.current=true;
    setNotice('');
    return ()=>{mounted.current=false;};
  },[setNotice]);

  function close() {
    if (!lock.current) navigation.goBack();
  }
  function change(field,value) {
    setForm(prev=>({...prev,[field]:value}));
    setFormError('');
  }

  async function save() {
    if (lock.current) return;
    lock.current=true; setBusy(true); setFormError('');
    try {
      await saveOrder(form,id);
      if (mounted.current) navigation.goBack();
    } catch (e) { if (mounted.current) setFormError(e.message); }
    finally { lock.current=false; if (mounted.current) setBusy(false); }
  }

  async function remove() {
    if (lock.current) return;
    lock.current=true; setBusy(true); setFormError(''); setConfirm(false);
    try {
      await removeOrder(id);
      if (mounted.current) navigation.goBack();
    } catch(e) { if (mounted.current) setFormError(e.message); }
    finally { lock.current=false; if (mounted.current) setBusy(false); }
  }

  return <SafeAreaView style={s.safe} edges={['top','bottom','left','right']}>
    <StatusBar style="light"/>
    <Header title={id===null?'Новый заказ':'Заказ № '+id} backLabel={id===null?'‹  Отмена':'‹  Отменить правки'} onBack={close} disabled={busy}/>
    {id!==null&&!order&&!busy ? <View style={s.center}><Text style={s.error}>Заказ не найден.</Text><Button title="Назад" onPress={close}/></View> :
    <KeyboardAvoidingView style={{flex:1}} behavior={Platform.OS==='ios'?'padding':undefined}>
      <ScrollView contentContainerStyle={s.body} keyboardShouldPersistTaps="handled">
            <Field label="Клиент" value={form.clientName} onChangeText={v=>change('clientName',v)} placeholder="Фамилия и имя" maxLength={120}/>
            <Field label="Устройство" value={form.device} onChangeText={v=>change('device',v)} placeholder="Например, ноутбук Acer" maxLength={120}/>
            <Text style={s.fieldLabel}>Категория устройства</Text>
            <View style={s.wrap}>{CATEGORIES.map(value=><Chip key={value} label={value} selected={form.category===value} onPress={()=>change('category',value)}/>)}</View>
            <Field label="Неисправность" value={form.fault} onChangeText={v=>change('fault',v)} placeholder="Что нужно отремонтировать?" multiline maxLength={500}/>
            <Field label="Стоимость, руб." value={form.price} onChangeText={v=>change('price',v)} placeholder="0" keyboardType="number-pad" maxLength={9}/>
            <Text style={s.fieldLabel}>Статус</Text>
            <View style={s.wrap}>{STATUSES.map(status=><Chip key={status} label={status} selected={form.status===status} onPress={()=>change('status',status)}/>)}</View>
            <Text style={s.muted}>{form.status==='Готов'||form.status==='Выдан'?'Ремонт завершён':'Ремонт не завершён'}</Text>
            {formError!==''&&<Text accessibilityRole="alert" style={s.error}>{formError}</Text>}
            {confirm&&<View style={s.confirm}><Text style={s.device}>Удалить заказ № {id}?</Text>
              <Text style={s.muted}>Запись будет удалена из AsyncStorage.</Text>
              <Button title="Да, удалить" variant="danger" onPress={remove} disabled={busy}/>
              <Button title="Отмена" variant="secondary" onPress={()=>setConfirm(false)} disabled={busy}/>
            </View>}

      </ScrollView>
      <View style={s.footer}>
        <Button title={busy?'Сохранение…':'Сохранить заказ'} onPress={save} disabled={busy||confirm}/>
        {id!==null&&<Button title="Удалить заказ" variant="danger" onPress={()=>setConfirm(true)} disabled={busy||confirm}/>}
      </View>
    </KeyboardAvoidingView>}
  </SafeAreaView>;
}

function SavedDataScreen({navigation}) {
  const [raw,setRaw]=useState('');
  const [error,setError]=useState('');
  const [loading,setLoading]=useState(true);
  useEffect(()=>{
    let active=true;
    async function read() {
      try {
        const saved=await orderStore.raw();
        if (saved===null) throw new Error('Данные ещё не записаны.');
        if (active) setRaw(JSON.stringify(JSON.parse(saved),null,2));
      } catch(e) { if (active) setError(e.message); }
      finally { if (active) setLoading(false); }
    }
    read();
    return ()=>{active=false;};
  },[]);
  return <SafeAreaView style={s.safe} edges={['top','bottom','left','right']}>
    <StatusBar style="light"/>
    <Header title="Сохранённые данные" backLabel="‹  Назад" onBack={()=>navigation.goBack()}/>
    <ScrollView style={s.scroll} contentContainerStyle={s.body}>
      <Text style={s.fieldLabel}>Ключ AsyncStorage</Text><Text selectable style={s.rawKey}>{STORAGE_KEY}</Text>
      <Text style={s.fieldLabel}>Значение (JSON)</Text>
      {loading?<ActivityIndicator color={C.teal}/>:error?<Text style={s.error}>{error}</Text>:<Text selectable style={s.raw}>{raw}</Text>}
    </ScrollView>
    <View style={s.footer}><Button title="Закрыть" onPress={()=>navigation.goBack()}/></View>
  </SafeAreaView>;
}

function BottomNav({state,descriptors,navigation}) {
  const insets=useSafeAreaInsets();
  return <View style={[s.footer,{paddingBottom:Math.max(insets.bottom,10)}]}>
    <View style={s.nav}>
      {state.routes.map((route,index)=>{
        const selected=state.index===index;
        const title=descriptors[route.key].options.title ?? route.name;
        return <Pressable key={route.key} accessibilityRole="button"
          accessibilityState={{selected}} onPress={()=>{
            const event=navigation.emit({type:'tabPress',target:route.key,canPreventDefault:true});
            if (!selected&&!event.defaultPrevented) navigation.navigate(route.name);
          }} style={[s.navItem,selected&&s.navActive]}>
          <Text style={[s.navText,selected&&s.navTextActive]}>{title}</Text>
        </Pressable>;
      })}
    </View>
  </View>;
}

function MainTabs() {
  return <Tabs.Navigator initialRouteName="Orders" screenOptions={{headerShown:false,animation:'none'}} tabBar={props=><BottomNav {...props}/>}>
    <Tabs.Screen name="Orders" component={OrdersScreen} options={{title:'Заказы'}}/>
    <Tabs.Screen name="Statistics" component={StatisticsScreen} options={{title:'Статистика'}}/>
  </Tabs.Navigator>;
}

export default function App() {
  return <SafeAreaProvider><OrdersProvider><NavigationContainer>
    <Stack.Navigator initialRouteName="Main" screenOptions={{headerShown:false,presentation:'card',animation:'none',gestureEnabled:false,contentStyle:{backgroundColor:C.bg}}}>
      <Stack.Screen name="Main" component={MainTabs}/>
      <Stack.Screen name="CreateOrder" component={OrderFormScreen}/>
      <Stack.Screen name="EditOrder" component={OrderFormScreen}/>
      <Stack.Screen name="SavedData" component={SavedDataScreen}/>
    </Stack.Navigator>
  </NavigationContainer></OrdersProvider></SafeAreaProvider>;
}

const s=StyleSheet.create({
  safe:{flex:1,backgroundColor:C.navy},
  header:{backgroundColor:C.navy,paddingHorizontal:20,paddingTop:15,paddingBottom:19,flexDirection:'row',justifyContent:'space-between',alignItems:'center'},
  brand:{fontSize:10,letterSpacing:1.6,color:'#b7d4da',fontWeight:'700'}, title:{color:C.white,fontSize:28,fontWeight:'800',marginTop:4},
  mark:{height:43,width:43,borderRadius:13,backgroundColor:'#225268',alignItems:'center',justifyContent:'center'},markText:{fontSize:15,color:'#d1edef',fontWeight:'800'},
  scroll:{flex:1,backgroundColor:C.bg},body:{backgroundColor:C.bg,padding:16,gap:12,flexGrow:1},
  kpis:{flexDirection:'row',gap:8},kpi:{flex:1,borderRadius:12,backgroundColor:C.white,borderWidth:1,borderColor:C.line,padding:12},
  kpiValue:{fontSize:25,fontWeight:'800',color:C.navy},kpiLabel:{fontSize:12,color:C.muted,marginTop:2},
  search:{backgroundColor:C.white,borderWidth:1,borderColor:C.line,borderRadius:11,paddingHorizontal:13,paddingVertical:12,fontSize:13,color:C.dark,minHeight:44},
  chips:{gap:7,paddingBottom:2},wrap:{flexDirection:'row',flexWrap:'wrap',gap:7},
  chip:{backgroundColor:C.white,borderColor:C.line,borderWidth:1,borderRadius:20,paddingVertical:9,paddingHorizontal:12},
  chipSelected:{backgroundColor:C.teal,borderColor:C.teal},chipLabel:{fontSize:13,fontWeight:'600',color:C.muted},
  sectionTitle:{fontSize:17,fontWeight:'800',color:C.navy},between:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',gap:8},
  order:{backgroundColor:C.white,borderColor:C.line,borderWidth:1,borderRadius:13,padding:14,gap:5},
  orderNo:{fontSize:10,fontWeight:'700',letterSpacing:1,color:C.muted},badge:{borderRadius:7,paddingHorizontal:8,paddingVertical:5},badgeText:{fontSize:11,fontWeight:'700'},
  device:{fontSize:17,fontWeight:'700',color:C.dark},client:{fontSize:14,color:C.dark},fault:{fontSize:13,color:C.muted,lineHeight:19},
  orderBottom:{flexDirection:'row',justifyContent:'space-between',alignItems:'center',borderTopWidth:1,borderTopColor:'#eaf0f2',paddingTop:10,marginTop:6},
  price:{color:C.teal,fontWeight:'800',fontSize:17},link:{color:C.teal,fontSize:12,fontWeight:'700'},muted:{fontSize:13,color:C.muted,lineHeight:19},
  listHeader:{gap:10},
  filterRow:{flexDirection:'row',alignItems:'flex-end',gap:10},
  filterLabel:{fontSize:12,fontWeight:'700',color:C.navy,marginBottom:5},
  select:{minHeight:39,backgroundColor:C.white,borderColor:C.line,borderWidth:1,borderRadius:9,paddingHorizontal:12,paddingVertical:9,flexDirection:'row',alignItems:'center',justifyContent:'space-between',gap:8},
  selectText:{fontSize:13,fontWeight:'600',color:C.dark,flex:1},selectArrow:{color:C.teal,fontWeight:'800',fontSize:15},
  reset:{paddingHorizontal:13,paddingVertical:11,borderRadius:9,backgroundColor:'#e3f2f2',minHeight:39,justifyContent:'center'},resetLabel:{fontSize:13,color:C.teal,fontWeight:'700'},
  category:{fontSize:12,fontWeight:'600',color:C.teal},
  overlay:{flex:1,backgroundColor:'rgba(16,45,64,0.50)',justifyContent:'center',padding:22},
  menu:{backgroundColor:C.white,padding:16,borderRadius:14,gap:9},
  menuItem:{padding:12,borderRadius:8,flexDirection:'row',justifyContent:'space-between',alignItems:'center',borderWidth:1,borderColor:C.line},
  menuSelected:{backgroundColor:'#e3f2f2',borderColor:'#b9dedf'},menuText:{fontSize:14,fontWeight:'600',color:C.dark},
  footer:{backgroundColor:C.white,paddingHorizontal:16,paddingTop:10,paddingBottom:10,gap:8,borderTopWidth:1,borderColor:C.line},
  button:{backgroundColor:C.teal,paddingVertical:13,paddingHorizontal:14,borderRadius:11,alignItems:'center',justifyContent:'center',minHeight:45},
  buttonLabel:{color:C.white,fontWeight:'700',fontSize:15,textAlign:'center'},secondary:{backgroundColor:'#e3f2f2',borderWidth:1,borderColor:'#c7e4e5'},danger:{backgroundColor:'#fcecef',borderWidth:1,borderColor:'#f0cbd1'},
  nav:{flexDirection:'row',gap:8},navItem:{flex:1,paddingVertical:10,alignItems:'center',borderRadius:9},navActive:{backgroundColor:'#e3f2f2'},navText:{fontSize:13,fontWeight:'600',color:C.muted},navTextActive:{color:C.teal,fontWeight:'800'},
  center:{flex:1,alignItems:'center',justifyContent:'center',padding:24,gap:14,backgroundColor:C.bg},
  empty:{backgroundColor:C.white,padding:20,borderRadius:12,alignItems:'center',gap:8},error:{backgroundColor:'#fae6e9',color:C.red,padding:12,borderRadius:9,fontSize:14},
  notice:{backgroundColor:'#dff4e8',padding:10,borderRadius:9},noticeText:{color:'#14724c',fontWeight:'600',fontSize:13},
  field:{gap:6},fieldLabel:{fontWeight:'700',fontSize:14,color:C.navy},input:{backgroundColor:C.white,borderRadius:10,borderWidth:1,borderColor:C.line,padding:12,fontSize:15,color:C.dark,minHeight:46},
  multiline:{minHeight:77,textAlignVertical:'top'},back:{color:'#b8e4e5',fontWeight:'600',fontSize:13},
  confirm:{backgroundColor:'#fff5f6',borderWidth:1,borderColor:'#f0cbd1',padding:12,borderRadius:12,gap:8},
  statPanel:{backgroundColor:C.white,borderRadius:13,padding:15,borderWidth:1,borderColor:C.line,gap:10},
  statValue:{fontSize:30,fontWeight:'800',color:C.teal},statRow:{gap:7,paddingVertical:4},track:{height:7,backgroundColor:'#e6edef',borderRadius:8,overflow:'hidden'},
  progress:{height:7,borderRadius:8},rawKey:{fontSize:13,color:C.teal,fontWeight:'700'},raw:{fontFamily:Platform.OS==='ios'?'Menlo':'monospace',fontSize:12,lineHeight:18,color:C.dark,backgroundColor:C.white,padding:12,borderRadius:10}
});
