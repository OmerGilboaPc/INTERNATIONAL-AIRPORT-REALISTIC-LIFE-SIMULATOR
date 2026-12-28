// What people say when the player speaks to them.
import { Agent } from '../sim/agent';
import { clock, Flight } from '../sim/schedule';
const P = <T>(l: T[]) => l[Math.floor(Math.random() * l.length)];
export function line(a: Agent, now: number, extra: { gateOf?: string; wait?: number } = {}): [string, string] {
  const f: Flight | null = a.flight, left = f ? Math.round(f.est - now) : 0; const r = a.role;
  if (r === 'patrol' || r.startsWith('arch') || a.staff && a.actor.v.kind === 'guard') return ['Security', P(['Please keep your bags with you at all times.', 'Everything is quiet today. Enjoy your trip.', 'Security is on the upper level, straight past the check-in rows.', 'If you see an unattended bag, tell one of us.', 'Staff areas need a badge. Follow the yellow signs instead.'])];
  if (r === 'gate') return ['Gate agent', extra.gateOf || P(['We start boarding about half an hour before departure.', 'Please have your boarding pass ready.', 'You can watch the turnaround from the windows by the gate.'])];
  if (a.actor.v.kind === 'cook') return ['Barista', P(['What can I get you?', 'Coffee is fresh. The kitchen closes late today.', 'Find a table, we will bring it over.'])];
  if (a.staff && /vest/.test(a.actor.v.kind || '')) return ['Baggage crew', P(['Mind the belts. Bags for three flights are coming through.', 'We have forty minutes to turn an aircraft around.', 'Each bag is scanned before it goes on a dolly.'])];
  if (a.staff && a.actor.v.kind === 'lanyard') return ['Operations', P(['We track every stand from here.', 'Runway two seven left is in use.', 'Two arrivals on approach, one pushing back.'])];
  if (a.staff) return ['Airport staff', P(['Good to see you. How can I help?', 'Self-service kiosks are along the west side of the hall.', 'Gates A1 to A5 are past duty free.', 'The information desk can show you the way.'])];
  if (r === 'greeter') return ['Visitor', P(['I am waiting for my sister. Her flight just landed.', 'I made this sign myself.', 'They should come out through customs any minute.'])];
  if (f && a.flight && a.stage >= 0 && f.est > now) return ['Passenger', P([`I am flying to ${f.city} at ${clock(f.est)}.`, left > 60 ? `My flight to ${f.city} is not for ${Math.floor(left / 60)} hour${left >= 120 ? 's' : ''} yet, so I have time for a coffee.` : left > 30 ? `Boarding for ${f.city} starts soon at gate ${f.gate}.` : `They are boarding for ${f.city} now. I have to run.`, `Gate ${f.gate}, right? I keep checking the board.`, 'The light in this hall is lovely in the evening.', 'I always bring too much luggage.', 'Have you seen a free charging point anywhere?'])];
  return ['Passenger', P(['I just landed. It is good to stand up again.', f ? `We came in from ${f.city}. It was a smooth flight.` : 'I am just looking around.', 'Do you know where the lifts are?', 'I am waiting for my bag.', 'I love watching the aircraft from here.'])];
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
