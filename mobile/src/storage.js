import AsyncStorage from '@react-native-async-storage/async-storage';
import demoOrders from '../data.json';
import { createOrderStore } from './orders';


export const orderStore = createOrderStore(AsyncStorage, demoOrders);
