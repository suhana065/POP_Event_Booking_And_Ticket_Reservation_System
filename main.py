EVENTS_FILE = "events.txt"
BOOKINGS_FILE = "bookings.txt"
ADMINS_FILE = "admins.txt"

class Event:
        def __init__(self, event_id, name, date, venue, category, price, available):
            self.event_id = event_id
            self.name = name
            self.date = date
            self.venue = venue
            self.category = category
            self.price = float(price)
            self.available = int(available)
            