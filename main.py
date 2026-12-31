
import sys
import hashlib
import secrets
import hmac
from datetime import date, datetime
from abc import ABC, abstractmethod


EVENTS_FILE = "events.txt"
BOOKINGS_FILE = "bookings.txt"
ADMINS_FILE = "admins.txt"
CUSTOMERS_FILE = "customers.txt"
PASSWORD_REQUESTS_FILE = "password_requests.txt"

CONFIRMED = "Confirmed"
CANCELLED = "Cancelled"
MIN_PASSWORD_LENGTH = 6
MAX_LOGIN_ATTEMPTS = 3

class Event:
    """This class stores the details of an event."""
    def __init__(self, event_id, name, date, venue, category, price, available):
        self.event_id = event_id
        self.name = name
        self.date = date
        self.venue = venue
        self.category = category
        self.price = float(price)
        self.available = int(available)

    def show_details(self):
        """Prints the details."""
        print(
            self.event_id, "|", self.name, "|", self.date, "|", self.venue,
            "|", self.category, "| Rs.", format(self.price, ".2f"),
            "| Tickets available:", self.available
        )

    def to_record(self):
        """Converts the object to a file line."""
        return (
            self.event_id + "|" + self.name + "|" + self.date + "|" +
            self.venue + "|" + self.category + "|" + str(self.price) +
            "|" + str(self.available)
        )

                
class TicketDetails:
    
    """This class stores the ticket details for a booking, including the event ID,
    the number of tickets booked, and the total price, it also has a function
    to display the ticket information so the customer can see how many tickets
    they have booked and how much they need to pay."""

    def __init__(self, event_id, quantity, total):
        self.event_id = event_id
        self.quantity = int(quantity)
        self.total = float(total)
    
    def show_details(self, event_name=None):
        if event_name is None:
            event_text = self.event_id
        else:
            event_text = self.event_id + " (" + event_name + ")"
        print(
            "Event:", event_text,
            "| Tickets:", self.quantity,
            "| Total: Rs.", format(self.total, ".2f")
        )

class Booking:
    """Stores one booking and owns its ticketdetails object."""

    def __init__(self, booking_id, customer, email, ticket_details, status=CONFIRMED):
        self.booking_id = booking_id
        self.customer = customer
        self.email = email
        self.ticket_details = ticket_details
        self.status = status
        
    def show_details(self, event_name=None):
        print(
            self.booking_id, "|", self.customer, "|", self.email,
            "| Status:", self.status
        )
        self.ticket_details.show_details(event_name)
        
        
    def to_record(self):
        return (
            self.booking_id + "|" + self.customer + "|" + self.email + "|" +
            self.ticket_details.event_id + "|" + str(self.ticket_details.quantity) +
            "|" + str(self.ticket_details.total) + "|" + self.status
        )
    

class User(ABC):
    """Abstract parent class for system users."""

    def __init__(self, username):
        self.username = username

    @abstractmethod
    def open_dashboard(self, system):
        """Opens this user's menu."""
        pass


class Customer(User):
    """Represents a customer who uses the booking system."""

    def __init__(self, name, email):
        super().__init__(name)
        self.email = email

    def open_dashboard(self, system):
        """Opens this user's menu."""
        system.customer_dashboard(self.username, self.email)


class Admin(User):
    """Represents an administrator of the booking system."""

    def open_dashboard(self, system):
        """Opens this user's menu."""
        system.admin_dashboard(self.username)
    
    
class EventBookingSystem:
    """manages events, bookings, administrators and saving data to text files."""
        
    def __init__(self):
        self.events = []      
        self.bookings = []     
        self.event_dictionary = {} 
        self.categories = set()     
        self.load_events()
        self.load_bookings()
        self.load_admins()
        
        
    def read_lines(self, filename):
        """Reads / overwrites a file safely."""
        lines = []
        try:
            with open(filename, "r", encoding="utf-8") as file:
                lines = file.readlines()
        except FileNotFoundError:
            with open(filename, "w", encoding="utf-8") as file:
                pass
        except OSError as error:
            print("Could not read", filename, ":", error)
        return lines
    
    def write_lines(self, filename, lines):
        """Reads / overwrites a file safely."""
        try:
            with open(filename, "w", encoding="utf-8") as file:
                for line in lines:
                    file.write(line.rstrip("\n") + "\n")
            return True
        except OSError as error:
            print("Could not save", filename, ":", error)
            return False
        
    def append_line(self, filename, line):
        """Adds one line to a file. Returns False if saving fails."""
        try:
            with open(filename, "a", encoding="utf-8") as file:
                file.write(line + "\n")
            return True
        except OSError as error:
            print("Could not save", filename, ":", error)
            return False
         
    def load_events(self):
        """Loads events from file and reports broken lines."""
        self.events = []
        for line in self.read_lines(EVENTS_FILE):
            parts = line.strip().split("|")
            try:
                if len(parts) == 7:
                    event = Event(parts[0], parts[1], parts[2], parts[3],
                                  parts[4], parts[5], parts[6])
                    if event.price < 0 or event.available < 0:
                        raise ValueError
                    self.events.append(event)
                elif line.strip():
                    print("Skipping a broken event record:", line.strip())
            except ValueError:
                print("Skipping an invalid event record.")
        self.refresh_data()
        
    def load_bookings(self):
        """Loads bookings from file and reports broken lines."""
        self.bookings = []
        for line in self.read_lines(BOOKINGS_FILE):
            parts = line.strip().split("|")
            try:
                if len(parts) == 7:
                    ticket = TicketDetails(parts[3], parts[4], parts[5])
                    if ticket.quantity < 1 or ticket.total < 0:
                        raise ValueError
                    booking = Booking(parts[0], parts[1], parts[2], ticket, parts[6])
                    self.bookings.append(booking)
                elif line.strip():
                    print("Skipping a broken booking record:", line.strip())
            except ValueError:
                print("Skipping an invalid booking record.")
                

    def load_admins(self):
        """Creates a default admin if none exists."""
        lines = self.read_lines(ADMINS_FILE)

        if len([line for line in lines if line.strip()]) == 0:
            hashed_password = self.hash_password("admin123")

            self.write_lines(
                ADMINS_FILE,
                ["admin|" + hashed_password]
            )

            print("Default admin created: admin / admin123")

        
        
    def refresh_data(self):
        """Rebuilds the dictionary and set."""
        self.event_dictionary = {}
        self.categories = set()
        for event in self.events:
            self.event_dictionary[event.event_id] = event
            self.categories.add(event.category)    
    
    def find_event(self, event_id):
        """Finds by ID, or returns None."""
        return self.event_dictionary.get(event_id.strip().upper())

    def find_booking(self, booking_id):
        """Finds by ID, or returns None."""
        booking_id = booking_id.strip().upper()
        for booking in self.bookings:
            if booking.booking_id == booking_id:
                return booking
        return None

    def event_name(self, event_id):
        """Returns an event's name."""
        event = self.find_event(event_id)
        if event is None:
            return None
        return event.name
    
    def save_events(self):
        """Saves all records."""
        lines = []
        for event in self.events:
            lines.append(event.to_record())
        return self.write_lines(EVENTS_FILE, lines)
    
    def save_bookings(self):
        """Saves all records."""
        lines = []
        for booking in self.bookings:
            lines.append(booking.to_record())
        return self.write_lines(BOOKINGS_FILE, lines)
    
    def get_number(self, prompt, minimum=0):
        """Asks until the input is valid."""
        while True:
            try:
                number = int(input(prompt))
                if number < minimum:
                    print("Please enter a number of at least", minimum)
                else:
                    return number
            except ValueError:
                print("Please enter a whole number.")
                
    def next_id(self, objects, prefix, id_attribute):
        """Creates the next ID."""
        highest = 0
        for item in objects:
            item_id = getattr(item, id_attribute)
            try:
                number = int(item_id[1:])
                if number > highest:
                    highest = number
            except ValueError:
                pass
        return prefix + str(highest + 1).zfill(3)
    
    def next_event_id(self):
        """Next event ID, also skipping IDs still used by old bookings."""
        highest = 0
        used = [e.event_id for e in self.events]
        used += [b.ticket_details.event_id for b in self.bookings]
        for item_id in used:
            try:
                highest = max(highest, int(item_id[1:]))
            except ValueError:
                pass
        return "E" + str(highest + 1).zfill(3)
    
    def safe_text(self, prompt):
        """Asks until the input is valid."""
        while True:
            value = input(prompt).strip()
            if value and "|" not in value and "\n" not in value:
                return value
            print("Please enter text and do not use the | character.")
    
    def optional_text(self, prompt):
        """Like safe_text, but pressing Enter is allowed, means returns an empty string"""
        while True:
            value = input(prompt).strip()
            if value == "":
                return ""
            if "|" not in value and "\n" not in value:
                return value
            print("Do not use the | character.")

    def valid_date(self, text):
        """Checks that text looks like YYYY-MM-DD"""
        parts = text.split("-")
        if len(parts) != 3:
            return False
        year, month, day = parts
        if len(year) != 4 or len(month) != 2 or len(day) != 2:
            return False
        if not (year.isdigit() and month.isdigit() and day.isdigit()):
            return False
        try:
            datetime(int(year), int(month), int(day))
        except ValueError:
            return False
        return True

    def get_date(self, prompt, allow_blank=False):
        """Asks until the input is valid."""
        while True:
            value = input(prompt).strip()
            if allow_blank and value == "":
                return ""
            if not self.valid_date(value):
                print("Please enter the date as YYYY-MM-DD, for example 2027-01-15.")
            elif value < date.today().isoformat():
                print("The date cannot be in the past.")
            else:
                return value
            
    def valid_email(self, email):
        """Simple check: text@domain.tld with no spaces."""
        if " " in email or email.count("@") != 1:
            return False
        local, domain = email.split("@")
        return local != "" and "." in domain and not domain.startswith(".") and not domain.endswith(".")

    def get_email(self, prompt):
        """Asks until the input is valid."""
        while True:
            email = self.safe_text(prompt).lower()
            if self.valid_email(email):
                return email
            print("Please enter a valid email address, for example name@example.com.")
            
    def view_events(self, events=None):
        """Displays records."""
        if events is None:
            events = self.events
        print("\n--- EVENTS ---")
        if len(events) == 0:
            print("There are no events yet.")
        else:
            for event in events:
                event.show_details()
        if self.categories:
            print("Categories:", ", ".join(sorted(self.categories)))
            
    def sort_events(self):
        """Sorts / searches events."""
        print("\nSort events by:")
        print("1. Date (earliest first)")
        print("2. Price (cheapest first)")
        print("3. Price (most expensive first)")
        print("4. Name (A to Z)")
        choice = input("Choose: ").strip()

        if choice == "1":
            ordered = sorted(self.events, key=lambda event: event.date)
        elif choice == "2":
            ordered = sorted(self.events, key=lambda event: event.price)
        elif choice == "3":
            ordered = sorted(self.events, key=lambda event: event.price, reverse=True)
        elif choice == "4":
            ordered = sorted(self.events, key=lambda event: event.name.lower())
        else:
            print("Choose from 1 to 4.")
            return
        self.view_events(ordered)
    

    def hash_password(self, password):
        """Creates a salted hash of a password."""
        salt = secrets.token_hex(16)

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            200000
        ).hex()

        return "pbkdf2$" + salt + "$" + password_hash

    def verify_password(self, password, stored_password):
        """Checks a password against its stored value."""
        if not stored_password.startswith("pbkdf2$"):
            return hmac.compare_digest(password, stored_password)

        parts = stored_password.split("$")

        if len(parts) != 3:
            return False

        salt = parts[1]
        saved_hash = parts[2]

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            200000
        ).hex()

        return hmac.compare_digest(password_hash, saved_hash)

            
    def password_is_strong(self, password):
        """Enforces password rules."""
        has_digit = False
        has_letter = False
        for character in password:
            if character.isdigit():
                has_digit = True
            if character.isalpha():
                has_letter = True
        return len(password) >= MIN_PASSWORD_LENGTH and has_digit and has_letter

    def get_new_password(self, prompt):
        """Enforces password rules."""
        while True:
            password = self.safe_text(prompt)
            if self.password_is_strong(password):
                return password
            print("Password must be at least", MIN_PASSWORD_LENGTH,
                "characters and contain at least one letter and one digit.")
            
            
    def view_bookings(self, customer_email=None):
        """Displays records."""
        found = False
        for booking in self.bookings:
            if customer_email is None or booking.email.lower() == customer_email.lower():
                booking.show_details(self.event_name(booking.ticket_details.event_id))
                found = True
        if not found:
            print("No bookings found.")
            
    def sales_report(self):
        """Totals confirmed sales per event."""
        print("\n--- SALES REPORT ---")
        totals = {}
        for booking in self.bookings:
            if booking.status == CONFIRMED:
                event_id = booking.ticket_details.event_id
                if event_id not in totals:
                    totals[event_id] = [0, 0.0]
                totals[event_id][0] += booking.ticket_details.quantity
                totals[event_id][1] += booking.ticket_details.total

        if len(totals) == 0:
            print("No confirmed bookings yet.")
            return

        all_tickets = 0
        all_revenue = 0.0
        for event_id in sorted(totals):
            tickets = totals[event_id][0]
            revenue = totals[event_id][1]
            name = self.event_name(event_id)
            if name is None:
                name = "(event deleted)"
            print(event_id, "|", name, "| Tickets sold:", tickets,
                "| Revenue: Rs.", format(revenue, ".2f"))
            all_tickets += tickets
            all_revenue += revenue

        print("TOTAL | Tickets sold:", all_tickets,
            "| Revenue: Rs.", format(all_revenue, ".2f"))

    def customer_register(self):
        """Creates an account."""
        print("\n=== CUSTOMER REGISTRATION ===")
        name = self.safe_text("Your name: ")
        email = self.get_email("Your email: ")
        password = self.get_new_password("Create a password: ")

        for line in self.read_lines(CUSTOMERS_FILE):
            parts = line.strip().split("|")

            if len(parts) == 3:
                # Check whether the name is already registered
                if parts[0].strip().lower() == name.lower():
                    print("This name is already registered. Please use another name.")
                    return

                # Check whether the email is already registered
                if parts[1].strip().lower() == email:
                    print("An account with this email already exists.")
                    return

        hashed_password = self.hash_password(password)
        
        if self.append_line(CUSTOMERS_FILE, name + "|" + email + "|" + hashed_password):
            print("Registration successful. You can now log in.")


    def search_events(self):
        """Sorts / searches events."""
        search_text = input("Search by event name or category: ").lower().strip()
        found = False
        for event in self.events:
            if search_text in event.name.lower() or search_text in event.category.lower():
                event.show_details()
                found = True
        if not found:
            print("No matching events found.")
    
    def add_event(self):
        """Adds / updates / deletes an event."""
        name = self.safe_text("Event name: ")
        date = self.get_date("Date (YYYY-MM-DD): ")
        venue = self.safe_text("Venue: ")
        category = self.safe_text("Category: ")
        price = self.get_number("Ticket price in rupees: ", 0)
        while price > 1000000:
            print("The price cannot be more than 1000000.")
            price = self.get_number("Ticket price in rupees: ", 0)
        capacity = self.get_number("Ticket capacity: ", 1)
        event_id = self.next_event_id()
        
        event = Event(event_id, name, date, venue, category, price, capacity)
        self.events.append(event)
        if self.save_events():
            self.refresh_data()
            print("Event added. Event ID:", event_id)
        else:
            self.events.remove(event)
            
    
    def book_tickets(self, customer_name=None, customer_email=None):
        """Books tickets without overbooking."""
        self.view_events()
        event = self.find_event(input("Enter event ID: "))

        if event is None:
            print("Event not found.")
            return

        if event.available < 1:
            print("This event is sold out.")
            return

        if customer_name is None or customer_email is None:
            customer = self.safe_text("Customer name: ")
            email = self.safe_text("Customer email: ")
        else:
            customer = customer_name
            email = customer_email

        quantity = self.get_number("Number of tickets: ", 1)
        
         #Reject before changing anything

        if quantity > event.available:
            print("Not enough tickets are available.")
            return

        booking_id = self.next_id(self.bookings, "B", "booking_id")
        total = round(event.price * quantity, 2)
        ticket = TicketDetails(event.event_id, quantity, total)
        booking = Booking(booking_id, customer, email, ticket)

        old_available = event.available
        event.available -= quantity
        self.bookings.append(booking)

        if self.save_bookings() and self.save_events():
            print("Booking confirmed. Reference:", booking_id)
            print("Total cost: Rs.", format(total, ".2f"))
        else:
            # Undo changes if saving fails
            event.available = old_available
            self.bookings.remove(booking)
            self.save_events()
            self.save_bookings()
            print("Booking was not saved. Please try again.")

            
            
    def update_event(self):
        """Adds / updates / deletes an event."""
        event_id = input("Enter event ID to update: ").strip().upper()
        event = self.event_dictionary.get(event_id)
        if event is None:
            print("Event not found.")
            return

        print("Press Enter to keep the current value.")
        name = self.optional_text("Name [" + event.name + "]: ")
        date = self.get_date("Date [" + event.date + "]: ", True)
        venue = self.optional_text("Venue [" + event.venue + "]: ")
        category = self.optional_text("Category [" + event.category + "]: ")
        price_text = input("Price [" + str(event.price) + "]: ").strip()
        
        # Keep a copy for undo

        old_values = (event.name, event.date, event.venue, event.category, event.price)
        try:
            if name:
                event.name = name
            if date:
                event.date = date
            if venue:
                event.venue = venue
            if category:
                event.category = category
            if price_text:
                event.price = float(price_text)
                if not (0 <= event.price <= 1000000):
                    raise ValueError
        except ValueError:
            event.name, event.date, event.venue, event.category, event.price = old_values
            print("Invalid price. No changes were saved.")
            return

        if self.save_events():
            self.refresh_data()
            print("Event updated.")
        else:
            event.name, event.date, event.venue, event.category, event.price = old_values
            self.refresh_data()
            
            
    def delete_event(self):
        """Adds / updates / deletes an event."""
        event_id = input("Enter event ID to delete: ").strip().upper()
        event = self.event_dictionary.get(event_id)
        if event is None:
            print("Event not found.")
            return

        
        # Protect active bookings   
        for booking in self.bookings:
            if booking.ticket_details.event_id == event.event_id and booking.status == CONFIRMED:
                print("Cancel confirmed bookings before deleting this event.")
                return
    
        if input("Type YES to confirm deletion: ") != "YES":
            print("Deletion cancelled.")
            return
        self.events.remove(event)
        if self.save_events():
            self.refresh_data()
            print("Event deleted.")
        else:
            self.events.append(event)
            self.refresh_data()
            
            
    def cancel_booking(self, customer_email=None):
        """Cancel a booking and return its tickets to the event."""
        booking = self.find_booking(input("Booking reference: "))
        if booking is None:
            print("Booking not found.")
            return
        if customer_email is not None and booking.email.lower() != customer_email.lower():
            print("You can only cancel your own bookings.")
            return
        if booking.status != CONFIRMED:
            print("This booking is already cancelled.")
            return

        event = self.find_event(booking.ticket_details.event_id)
        if event is None:
            print("The event for this booking was not found.")
            return

        quantity = booking.ticket_details.quantity
        event.available += quantity
        booking.status = CANCELLED
        if self.save_events() and self.save_bookings():
            print("Booking cancelled and tickets returned.")
            
        else: # Undo changes if saving fails
            event.available -= quantity
            booking.status = CONFIRMED
            self.save_events()
            self.save_bookings()
            print("There was a file error. The cancellation was not saved.")
            
    def add_admin(self):
        """Creates an account."""
        username = self.safe_text("New admin username: ")
        password = self.get_new_password("New admin password: ")

        for line in self.read_lines(ADMINS_FILE):
            parts = line.strip().split("|")
            if len(parts) == 2 and parts[0].lower() == username.lower():
                print("That username already exists.")
                return

        hashed_password = self.hash_password(password)

        if self.append_line(ADMINS_FILE, username + "|" + hashed_password):
            print("New administrator added.")



    def manage_password_requests(self):
        """Allows an admin to review and complete password reset requests."""
        request_lines = self.read_lines(PASSWORD_REQUESTS_FILE)
        pending_requests = []

        for index, line in enumerate(request_lines):
            parts = line.strip().split("|")

            if len(parts) == 2 and parts[1] == "Pending":
                pending_requests.append((index, parts[0]))

        if len(pending_requests) == 0:
            print("There are no pending password reset requests.")
            return

        print("\n=== PENDING PASSWORD RESET REQUESTS ===")

        for number, request in enumerate(pending_requests, start=1):
            print(str(number) + ". " + request[1])

        try:
            choice = int(input("Select a request number (0 to cancel): "))
        except ValueError:
            print("Please enter a valid number.")
            return

        if choice == 0:
            return

        if choice < 1 or choice > len(pending_requests):
            print("Invalid request number.")
            return

        request_index, email = pending_requests[choice - 1]

        customer_lines = self.read_lines(CUSTOMERS_FILE)
        customer_found = False

        for index, line in enumerate(customer_lines):
            parts = line.strip().split("|")

            if len(parts) == 3 and parts[1].lower() == email.lower():
                new_password = self.get_new_password(
                    "Enter the new password for this customer: "
                )

                parts[2] = self.hash_password(new_password)
                customer_lines[index] = "|".join(parts)
                customer_found = True
                break

        if not customer_found:
            print("The customer account could not be found.")
            return

        if not self.write_lines(CUSTOMERS_FILE, customer_lines):
            print("Could not save the new password.")
            return

        # Mark the request as completed.
        request_lines[request_index] = email + "|Completed"

        if self.write_lines(PASSWORD_REQUESTS_FILE, request_lines):
            print("Customer password reset successfully.")
            print("The customer can now log in with the new password.")
        else:
            print("Password changed, but the request status could not be saved.")

        

    def find_customer(self, email, password):
        """	Checks login details."""
        lines = self.read_lines(CUSTOMERS_FILE)

        for index, line in enumerate(lines):
            parts = line.strip().split("|")

            if len(parts) == 3 and parts[1].lower() == email:
                if self.verify_password(password, parts[2]):

                    # Upgrade an old plain-text password.
                    if not parts[2].startswith("pbkdf2$"):
                        parts[2] = self.hash_password(password)
                        lines[index] = "|".join(parts)
                        self.write_lines(CUSTOMERS_FILE, lines)

                    return parts

        return None



    def find_admin(self, username, password):
        """Checks login details."""
        lines = self.read_lines(ADMINS_FILE)

        for index, line in enumerate(lines):
            parts = line.strip().split("|")

            if len(parts) == 2 and parts[0] == username:
                if self.verify_password(password, parts[1]):

                    # Upgrade an old plain-text password.
                    if not parts[1].startswith("pbkdf2$"):
                        parts[1] = self.hash_password(password)
                        lines[index] = "|".join(parts)
                        self.write_lines(ADMINS_FILE, lines)

                    return parts

        return None


    def try_login(self, role, identifier):
        """Gives the user MAX_LOGIN_ATTEMPTS tries. Returns the matching record."""
        for attempt in range(MAX_LOGIN_ATTEMPTS):
            password = input("Password: ")
            if role == "customer":
                result = self.find_customer(identifier, password)
            else:
                result = self.find_admin(identifier, password)

            if result is not None:
                return result

            print("Incorrect password.")
            remaining = MAX_LOGIN_ATTEMPTS - 1 - attempt
            if remaining > 0:
                print("Attempts remaining:", remaining)

        print("Three failed attempts. Program terminated.")
        sys.exit(1)

    def request_password_reset(self, customer_email=None):
        """Allows a customer to request a password reset from an admin."""
        if customer_email is None:
            email = input("Enter your registered email: ").strip().lower()
        else:
            email = customer_email.strip().lower()

        # Check whether the customer account exists.
        customer_found = False

        for line in self.read_lines(CUSTOMERS_FILE):
            parts = line.strip().split("|")

            if len(parts) == 3 and parts[1].lower() == email:
                customer_found = True
                break

        if not customer_found:
            print("No customer account was found with that email.")
            return

        # Check for an existing pending request.
        request_lines = self.read_lines(PASSWORD_REQUESTS_FILE)

        for line in request_lines:
            parts = line.strip().split("|")

            if (
                len(parts) == 2
                and parts[0].lower() == email
                and parts[1] == "Pending"
            ):
                print("You already have a pending password reset request.")
                return

        # Save the new request.
        if self.append_line(PASSWORD_REQUESTS_FILE, email + "|Pending"):
            print("Your password reset request has been sent to the admin.")



    def customer_login(self):
        """Logs the user in."""
        print("\n=== CUSTOMER LOGIN ===")
        email = input("Email: ").strip().lower()
        parts = self.try_login("customer", email)

        print("Welcome,", parts[0])

        user = Customer(parts[0], parts[1])
        user.open_dashboard(self)

    def admin_login(self):
        """Logs the user in."""
        username = input("Admin username: ").strip()
        parts = self.try_login("admin", username)

        print("Welcome,", parts[0])

        user = Admin(parts[0])
        user.open_dashboard(self)

    

    def admin_dashboard(self, username):
        """Runs the role's menu."""
        while True:
            print("\n=== ADMIN DASHBOARD:", username, "===")
            print("1. View events")
            print("2. Sort events")
            print("3. Add event")
            print("4. Update event")
            print("5. Delete event")
            print("6. Sales report")
            print("7. View all bookings")
            print("8. Add another administrator")
            print("9. Manage password reset requests")
            print("10. Log out")

            choice = input("Choose: ").strip()

            if choice == "1":
                self.view_events()
            elif choice == "2":
                self.sort_events()
            elif choice == "3":
                self.add_event()
            elif choice == "4":
                self.update_event()
            elif choice == "5":
                self.delete_event()
            elif choice == "6":
                self.sales_report()
            elif choice == "7":
                self.view_bookings()
            elif choice == "8":
                self.add_admin()
            elif choice == "9":
                self.manage_password_requests()
            elif choice == "10":
                break
            else:
                print("Choose from 1 to 10.")

                
                
    def customer_dashboard(self, customer_name, email):
        """Runs the role's menu."""
        while True:
            print("\n=== CUSTOMER DASHBOARD ===")
            print("1. View events")
            print("2. Sort events")
            print("3. Search events")
            print("4. Book tickets")
            print("5. View my bookings")
            print("6. Cancel a booking")
            print("7. Request password change from admin")
            print("8. Back to main menu")
            choice = input("Choose: ").strip()

            if choice == "1":
                self.view_events()
            elif choice == "2":
                self.sort_events()
            elif choice == "3":
                self.search_events()
            elif choice == "4":
                self.book_tickets(customer_name, email)
            elif choice == "5":
                self.view_bookings(email)
            elif choice == "6":
                self.cancel_booking(email)
            elif choice == "7":
                self.request_password_reset(email)
            elif choice == "8":
                break
            else:
                print("Choose from 1 to 8.")
                
    

    def run(self):
        """Runs the main menu / starts the program."""
        while True:
            print("\n========================================")
            print("EVENT BOOKING AND TICKET RESERVATION SYSTEM")
            print("Welcome! Please choose an option.")
            print("1. Customer Account")
            print("2. Administrator Login")
            print("3. Exit")

            choice = input("Choose: ").strip()

            if choice == "1":
                print("\n=== CUSTOMER ACCOUNT ===")
                print("1. Register")
                print("2. Login")
                print("3. Forgot password / Request reset")
                print("4. Back to main menu")

                account_choice = input("Choose: ").strip()

                if account_choice == "1":
                    self.customer_register()
                elif account_choice == "2":
                    self.customer_login()
                elif account_choice == "3":
                    self.request_password_reset()
                elif account_choice == "4":
                    continue
                else:
                    print("Invalid choice.")

            elif choice == "2":
                self.admin_login()

            elif choice == "3":
                print("Thank you for using the system. Goodbye!")
                break

            else:
                print("Invalid choice. Please choose 1, 2, or 3.")

                
                
def main():
    """Runs the main menu / starts the program."""
    system = EventBookingSystem()
    try:
        system.run()
    except (EOFError, KeyboardInterrupt):
        print("\nInput ended. Goodbye.")
    
if __name__ == "__main__":
    main()