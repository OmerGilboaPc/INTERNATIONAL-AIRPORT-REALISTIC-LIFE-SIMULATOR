"""Everything that is said in the airport. `{city}` and `{gate}` are expanded; the game shows the same text as subtitles."""
CITY = ['London', 'Paris', 'New York', 'Dubai', 'Singapore', 'Tokyo', 'Rome', 'Madrid', 'Lisbon', 'Vienna', 'Copenhagen', 'Stockholm', 'Athens', 'Zurich', 'Amsterdam', 'Berlin', 'Prague', 'Oslo', 'Dublin', 'Barcelona', 'Los Angeles', 'Toronto', 'Hong Kong', 'Seoul', 'Bangkok', 'Cape Town', 'São Paulo', 'Boston', 'Geneva', 'Warsaw', 'Helsinki', 'Milan', 'Edinburgh', 'Nice', 'Budapest', 'Larnaca', 'Sydney', 'Mumbai']
SAY = {'Nice': 'Neece', 'São Paulo': 'Sao Paulo', 'Larnaca': 'Larnaka'}
GATE = ['A1', 'A2', 'A3', 'A4', 'A5']
AIR = ['Aurelia Airways', 'Nordhaven', 'Pacific Crown', 'Solis Air', 'Kestrel Air', 'Azure Atlantic', 'Halcyon']
NUM = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine']
LINES = {
 'security': ['Please keep your bags with you at all times.', 'Everything is quiet today. Enjoy your trip.', 'Security is on the upper level, straight past the check-in rows.', 'If you see an unattended bag, tell one of us.', 'Staff areas need a badge. Follow the yellow signs instead.', 'May I see your boarding pass? You can check in at the kiosks in the hall.', 'Please put your things in a tray first.'],
 'gate': ['We start boarding about half an hour before departure.', 'Please have your boarding pass ready.', 'You can watch the turnaround from the windows by the gate.', 'We are boarding the flight to {city}. Please have your pass ready.', 'The flight to {city} is not boarding yet. Please take a seat.', 'Your flight leaves from gate {gate}.', 'Thank you. Enjoy your flight.'],
 'barista': ['What can I get you?', 'Coffee is fresh. The kitchen closes late today.', 'Find a table, we will bring it over.'],
 'bags': ['Mind the belts. Bags for three flights are coming through.', 'We have forty minutes to turn an aircraft around.', 'Each bag is scanned before it goes on a dolly.'],
 'ops': ['We track every stand from here.', 'Runway two seven left is in use.', 'Two arrivals on approach, one pushing back.'],
 'staff': ['Good to see you. How can I help?', 'Self-service kiosks are along the west side of the hall.', 'Gates A1 to A5 are past duty free.', 'The information desk can show you the way.'],
 'agent': ['Good to see you. Where are you flying today?', 'Thank you. Your suitcase is checked through to {city}. Security is straight ahead.', 'Of course. Where would you like to go?', 'Thank you. Have a good flight.', 'Passport, please. Step back to the counter for a moment.', 'Welcome. Help yourself to anything you like.', 'A day pass is forty-five euros. Thank you, please come in.', 'The lounge is for business and first class guests, or with a day pass for forty-five euros.'],
 'greeter': ['I am waiting for my sister. Her flight just landed.', 'I made this sign myself.', 'They should come out through customs any minute.'],
 'flying': ['I am flying to {city}.', 'Gate {gate}, right? I keep checking the board.', 'The light in this hall is lovely in the evening.', 'I always bring too much luggage.', 'Have you seen a free charging point anywhere?'],
 'early': ['My flight to {city} is not for a while, so I have time for a coffee.'], 'soon': ['Boarding for {city} starts soon.'], 'late': ['They are boarding for {city} now. I have to run.'],
 'landed': ['I just landed. It is good to stand up again.', 'We came in from {city}. It was a smooth flight.', 'Do you know where the lifts are?', 'I am waiting for my bag.', 'I love watching the aircraft from here.', 'I am just looking around.'],
 'captain': ['Come in, have a look around.', 'Cabin crew, doors to automatic. We are ready for departure.', 'We have reached our cruising altitude. You can move about the cabin.', 'Ladies and gentlemen, we have started our descent.', 'Cabin crew, please take your seats for take-off.', 'Cabin crew, please take your seats for landing.'],
 'crew': ['Welcome aboard. Have a look around, and mind your step.', 'Welcome aboard. Your seat is further back.', 'Welcome aboard. Your seat is right up here.', 'We are on our way. Can I bring you some water?', 'Welcome on board this flight to {city}. Please fasten your seat belt.', 'Your nearest exits are at the front, over the wings and at the rear of the cabin.', 'We have just arrived from {city}. Please stay seated until the aircraft has stopped.'],
}
NOTICE = ['Please keep your baggage with you at all times. Unattended items will be removed by security.', 'Please have your boarding pass and passport ready before you reach the security check.', 'You are approaching the end of the moving walkway. Please mind your step.', 'Passengers are reminded that smoking is not permitted anywhere in the terminal.', 'If you need assistance, please speak to any member of our airport team.', 'Liquids and electronic devices must be placed in a separate tray at security.']
def expand(t): return [t.replace('{city}', c) for c in CITY] if '{city}' in t else [t.replace('{gate}', g) for g in GATE] if '{gate}' in t else [t]
def spoken(t):
    for a, b in SAY.items(): t = t.replace(a, b)
    for g in GATE: t = t.replace(g, 'A ' + NUM[int(g[1])])
    return t
