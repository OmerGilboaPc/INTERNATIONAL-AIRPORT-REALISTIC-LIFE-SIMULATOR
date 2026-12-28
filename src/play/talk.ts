// What people say when the player speaks to them.
import DATA from '../data/lines.json';
import { Agent } from '../sim/agent';
import { Turn } from '../sim/schedule';
const L = (DATA as any).lines as Record<string, string[]>; const P = (...k: string[]) => { const l = k.flatMap(q => L[q]); return l[Math.floor(Math.random() * l.length)]; };
const fill = (t: string, city = '', gate = '') => t.replace('{city}', city).replace('{gate}', gate);
/** Speaker and text for a person the player addresses. `t` is the flight handled at the gate the person works at. */
export function line(a: Agent, now: number, t: Turn | null): [string, string] {
  const f = a.flight, left = f ? Math.round(f.est - now) : 0, r = a.role, k = a.actor.v.kind || '';
  if (r === 'patrol' || r.startsWith('arch') || a.staff && k === 'guard') return ['Security', L.security[Math.floor(Math.random() * 5)]];
  if (r === 'gate') return ['Gate agent', t ? fill(t.out.est - now > 30 ? L.gate[4] : L.gate[3], t.out.city) : L.gate[Math.floor(Math.random() * 3)]];
  if (k === 'cook') return ['Barista', P('barista')]; if (a.staff && /vest/.test(k)) return ['Baggage crew', P('bags')]; if (a.staff && k === 'lanyard') return ['Operations', P('ops')]; if (a.staff) return ['Airport staff', P('staff')]; if (r === 'greeter') return ['Visitor', P('greeter')];
  if (f && f.est > now && !(f as any).inb && a.stage >= 0 && f.gate) return ['Passenger', fill(Math.random() < .45 ? L[left > 50 ? 'early' : left > 30 ? 'soon' : 'late'][0] : P('flying'), f.city, f.gate)];
  return ['Passenger', fill(f ? P('landed') : L.landed[5 - Math.floor(Math.random() * 2)], f?.city)];
}
export const MENU: Record<string, { title: string; items: [string, number, string][] }> = {
  cafe: { title: 'Café', items: [['Flat white', 4.2, 'cup'], ['Filter coffee', 3.4, 'cup'], ['Green tea', 3.6, 'cup'], ['Fresh orange juice', 4.9, 'cup'], ['Butter croissant', 3.2, 'food'], ['Chicken sandwich', 7.9, 'food'], ['Almond cake', 4.8, 'food']] },
  rest: { title: 'Restaurant', items: [['Soup of the day', 8.5, 'food'], ['Grilled salmon', 19.5, 'food'], ['Burger and fries', 15.9, 'food'], ['Mushroom pasta', 14.2, 'food'], ['Sparkling water', 3.9, 'cup'], ['Lemon tart', 6.8, 'food']] },
  shop: { title: 'Shop', items: [['Travel pillow', 22, 'item'], ['Noise-cancelling headphones', 189, 'item'], ['Paperback novel', 11.5, 'item'], ['Model aircraft', 34, 'item'], ['Box of chocolates', 16.9, 'item'], ['Eau de parfum', 78, 'item'], ['Sunglasses', 95, 'item'], ['Power adapter', 18.5, 'item']] },
  vending: { title: 'Vending machine', items: [['Still water', 2.4, 'cup'], ['Cola', 2.9, 'cup'], ['Crisps', 2.2, 'food'], ['Chocolate bar', 1.9, 'food']] },
};
export const PLACES: { name: string; group: string; p: [number, number, number]; stage?: string }[] = [
  { name: 'Check-in kiosks', group: 'Departures', p: [-40, 6, 34.6] }, { name: 'Bag drop and check-in', group: 'Departures', p: [-20, 6, 30] }, { name: 'Security', group: 'Departures', p: [6.6, 6, 13.9] }, { name: 'Passport control', group: 'Departures', p: [-20, 6, -8.5] }, { name: 'Duty free', group: 'Shops and food', p: [0, 6, -19] }, { name: 'Lounge', group: 'Shops and food', p: [19.3, 6, -15.4] },
  { name: 'Gate A1', group: 'Gates', p: [-64, 6, -39.5] }, { name: 'Gate A2', group: 'Gates', p: [-17, 6, -39.5] }, { name: 'Gate A3', group: 'Gates', p: [23, 6, -39.5] }, { name: 'Gate A4', group: 'Gates', p: [63, 6, -39.5] }, { name: 'Gate A5', group: 'Gates', p: [103, 6, -39.5] },
  { name: 'Baggage reclaim', group: 'Arrivals', p: [5, 0, -13] }, { name: 'Arrivals hall', group: 'Arrivals', p: [0, 0, 30] }, { name: 'Taxi and bus stops', group: 'Arrivals', p: [30, 0, 52] },
];
