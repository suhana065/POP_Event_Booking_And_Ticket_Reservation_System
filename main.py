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
            
            def show_details(self):
                print(
                self.event_id, "|", self.name, "|", self.date, "|", self.venue,
                "|", self.category, "| Rs.", format(self.price, ".2f"),
                "| Tickets available:", self.available
                )
                
            def to_record(self):
                return (
                self.event_id + "|" + self.name + "|" + self.date + "|" +
                self.venue + "|" + self.category + "|" + str(self.price) +
                "|" + str(self.available)
                )
                
class TicketDetails:
    """Ticket details belong to a booking (composition example)."""

    def __init__(self, event_id, quantity, total):
        self.event_id = event_id
        self.quantity = int(quantity)
        self.total = float(total)
    
        def show_details(self):
            print(
            "Event:", self.event_id,
            "| Tickets:", self.quantity,
            "| Total: Rs.", format(self.total, ".2f")
        )