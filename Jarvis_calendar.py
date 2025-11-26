import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Any
import threading
import time
import re


class Reminder:
    """Individual reminder with notification capabilities"""
    
    def __init__(self, message: str, when: datetime, reminder_id: str = None):
        self.id = reminder_id or f"rem_{int(datetime.now().timestamp())}"
        self.message = message
        self.when = when
        self.created = datetime.now()
        self.notified = False
        self.snoozed = False
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "message": self.message,
            "when": self.when.isoformat(),
            "created": self.created.isoformat(),
            "notified": self.notified,
            "snoozed": self.snoozed
        }
    
    @staticmethod
    def from_dict(data: Dict) -> 'Reminder':
        reminder = Reminder(
            message=data["message"],
            when=datetime.fromisoformat(data["when"]),
            reminder_id=data["id"]
        )
        reminder.created = datetime.fromisoformat(data["created"])
        reminder.notified = data.get("notified", False)
        reminder.snoozed = data.get("snoozed", False)
        return reminder
    
    def is_due(self) -> bool:
        """Check if reminder is due"""
        return datetime.now() >= self.when and not self.notified
    
    def time_until(self) -> timedelta:
        """Get time until reminder"""
        return self.when - datetime.now()


class CalendarManager:
    """
    Manages calendar events and reminders
    Includes Google Calendar integration (optional)
    """
    
    def __init__(self, storage_file: str = "jarvis_calendar.json"):
        self.storage_file = Path(storage_file)
        self.reminders: List[Reminder] = []
        self.events: List[Dict] = []
        self.notification_callback = None
        self.monitoring_thread = None
        self.running = False
        
        # Google Calendar integration (optional)
        self.gcal_service = None
        self.gcal_available = False
        
        self._load_data()
        self._start_monitoring()
        
        # Auto-connect to Google Calendar if token exists
        token_file = Path("token.pickle")
        if token_file.exists():
            print("🔗 Auto-connecting to Google Calendar...")
            success, message = self.setup_google_calendar()
            if success:
                print(f"✅ {message}")
                # Auto-sync on startup
                try:
                    events = self.sync_google_calendar()
                    print(f"✅ Synced {len(events)} events from Google Calendar")
                except Exception as e:
                    print(f"⚠️ Initial sync failed: {e}")
            else:
                print(f"⚠️ {message}")
    
    # ═══════════════════════════════════════════════════════════════
    # DATA PERSISTENCE
    # ═══════════════════════════════════════════════════════════════
    
    def _load_data(self):
        """Load reminders and events from file"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                # Load reminders
                for rem_data in data.get("reminders", []):
                    reminder = Reminder.from_dict(rem_data)
                    # Only load future reminders
                    if not reminder.notified or reminder.when > datetime.now():
                        self.reminders.append(reminder)
                
                # Load events
                self.events = data.get("events", [])
                
            except Exception as e:
                print(f"⚠️ Failed to load calendar data: {e}")
    
    def _save_data(self):
        """Save reminders and events to file"""
        try:
            data = {
                "reminders": [rem.to_dict() for rem in self.reminders],
                "events": self.events,
                "updated": datetime.now().isoformat()
            }
            
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            print(f"⚠️ Failed to save calendar data: {e}")
    
    # ═══════════════════════════════════════════════════════════════
    # REMINDER MANAGEMENT
    # ═══════════════════════════════════════════════════════════════
    
    def add_reminder(self, message: str, when: datetime) -> Reminder:
        """Add a new reminder"""
        reminder = Reminder(message, when)
        self.reminders.append(reminder)
        self._save_data()
        return reminder
    
    def add_reminder_natural(self, text: str) -> Optional[Reminder]:
        """
        Parse natural language and create reminder
        Examples:
        - "remind me to call mom in 2 hours"
        - "remind me about the meeting at 3pm"
        - "set reminder for tomorrow at 9am to check email"
        """
        try:
            message, when = self._parse_reminder_text(text)
            if message and when:
                return self.add_reminder(message, when)
        except Exception as e:
            print(f"Failed to parse reminder: {e}")
        
        return None
    
    def _parse_reminder_text(self, text: str) -> tuple[Optional[str], Optional[datetime]]:
        """Parse natural language reminder text"""
        text = text.lower().strip()
        
        # Remove common prefixes
        for prefix in ["remind me to", "remind me", "reminder to", "set reminder"]:
            if text.startswith(prefix):
                text = text[len(prefix):].strip()
        
        message = None
        when = None
        
        # Pattern: "MESSAGE in X minutes/hours/days"
        pattern = r"(.+?)\s+in\s+(\d+)\s+(minute|minutes|hour|hours|day|days)"
        match = re.search(pattern, text)
        if match:
            message = match.group(1).strip()
            amount = int(match.group(2))
            unit = match.group(3)
            
            if "minute" in unit:
                when = datetime.now() + timedelta(minutes=amount)
            elif "hour" in unit:
                when = datetime.now() + timedelta(hours=amount)
            elif "day" in unit:
                when = datetime.now() + timedelta(days=amount)
        
        # Pattern: "MESSAGE at HH:MM"
        if not when:
            pattern = r"(.+?)\s+at\s+(\d{1,2}):?(\d{2})?\s*(am|pm)?"
            match = re.search(pattern, text)
            if match:
                message = match.group(1).strip()
                hour = int(match.group(2))
                minute = int(match.group(3)) if match.group(3) else 0
                ampm = match.group(4)
                
                # Convert to 24-hour format
                if ampm:
                    if ampm == "pm" and hour < 12:
                        hour += 12
                    elif ampm == "am" and hour == 12:
                        hour = 0
                
                when = datetime.now().replace(hour=hour, minute=minute, second=0)
                
                # If time has passed today, set for tomorrow
                if when < datetime.now():
                    when += timedelta(days=1)
        
        # Pattern: "MESSAGE tomorrow at HH:MM"
        if not when and "tomorrow" in text:
            pattern = r"(.+?)\s+tomorrow\s+at\s+(\d{1,2}):?(\d{2})?\s*(am|pm)?"
            match = re.search(pattern, text)
            if match:
                message = match.group(1).strip()
                hour = int(match.group(2))
                minute = int(match.group(3)) if match.group(3) else 0
                ampm = match.group(4)
                
                if ampm:
                    if ampm == "pm" and hour < 12:
                        hour += 12
                    elif ampm == "am" and hour == 12:
                        hour = 0
                
                when = (datetime.now() + timedelta(days=1)).replace(
                    hour=hour, minute=minute, second=0
                )
        
        return message, when
    
    def get_upcoming_reminders(self, limit: int = 10) -> List[Reminder]:
        """Get upcoming reminders sorted by time"""
        upcoming = [r for r in self.reminders if not r.notified and r.when > datetime.now()]
        upcoming.sort(key=lambda r: r.when)
        return upcoming[:limit]
    
    def get_due_reminders(self) -> List[Reminder]:
        """Get all due reminders"""
        return [r for r in self.reminders if r.is_due()]
    
    def delete_reminder(self, reminder_id: str) -> bool:
        """Delete a reminder by ID"""
        for i, reminder in enumerate(self.reminders):
            if reminder.id == reminder_id:
                del self.reminders[i]
                self._save_data()
                return True
        return False
    
    def snooze_reminder(self, reminder_id: str, minutes: int = 10) -> bool:
        """Snooze a reminder"""
        for reminder in self.reminders:
            if reminder.id == reminder_id:
                reminder.when = datetime.now() + timedelta(minutes=minutes)
                reminder.notified = False
                reminder.snoozed = True
                self._save_data()
                return True
        return False
    
    # ═══════════════════════════════════════════════════════════════
    # EVENT MANAGEMENT
    # ═══════════════════════════════════════════════════════════════
    
    def add_event(self, title: str, start: datetime, end: datetime = None, 
                  description: str = "", location: str = "") -> Dict:
        """Add a calendar event"""
        if end is None:
            end = start + timedelta(hours=1)
        
        event = {
            "id": f"evt_{int(datetime.now().timestamp())}",
            "title": title,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "description": description,
            "location": location,
            "created": datetime.now().isoformat()
        }
        
        self.events.append(event)
        self._save_data()
        return event
    
    def get_today_events(self) -> List[Dict]:
        """Get today's events"""
        today = datetime.now().date()
        today_events = []
        
        for event in self.events:
            event_date = datetime.fromisoformat(event["start"]).date()
            if event_date == today:
                today_events.append(event)
        
        today_events.sort(key=lambda e: e["start"])
        return today_events
    
    def get_upcoming_events(self, days: int = 7) -> List[Dict]:
        """Get events for the next N days"""
        now = datetime.now()
        future = now + timedelta(days=days)
        
        upcoming = []
        for event in self.events:
            event_time = datetime.fromisoformat(event["start"])
            if now <= event_time <= future:
                upcoming.append(event)
        
        upcoming.sort(key=lambda e: e["start"])
        return upcoming
    
    # ═══════════════════════════════════════════════════════════════
    # MONITORING & NOTIFICATIONS
    # ═══════════════════════════════════════════════════════════════
    
    def set_notification_callback(self, callback):
        """Set callback function for reminder notifications"""
        self.notification_callback = callback
    
    def _start_monitoring(self):
        """Start background thread to monitor reminders"""
        if not self.running:
            self.running = True
            self.monitoring_thread = threading.Thread(
                target=self._monitor_loop,
                daemon=True
            )
            self.monitoring_thread.start()
    
    def _monitor_loop(self):
        """Background loop to check for due reminders"""
        while self.running:
            try:
                due = self.get_due_reminders()
                
                for reminder in due:
                    # Mark as notified
                    reminder.notified = True
                    self._save_data()
                    
                    # Call notification callback
                    if self.notification_callback:
                        self.notification_callback(reminder)
                
                # Check every 30 seconds
                time.sleep(30)
                
            except Exception as e:
                print(f"Reminder monitoring error: {e}")
                time.sleep(30)
    
    def stop_monitoring(self):
        """Stop the monitoring thread"""
        self.running = False
    
    # ═══════════════════════════════════════════════════════════════
    # GOOGLE CALENDAR INTEGRATION (Optional)
    # ═══════════════════════════════════════════════════════════════
    
    def setup_google_calendar(self, credentials_file: str = "credentials.json"):
        
        try:
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build
            import pickle
            
            SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']
            
            creds = None
            token_file = Path("token.pickle")
            
            if token_file.exists():
                with open(token_file, 'rb') as token:
                    creds = pickle.load(token)
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        credentials_file, SCOPES)
                    creds = flow.run_local_server(port=0)
                
                with open(token_file, 'wb') as token:
                    pickle.dump(creds, token)
            
            self.gcal_service = build('calendar', 'v3', credentials=creds)
            self.gcal_available = True
            
            return True, "Google Calendar connected!"
            
        except ImportError:
            return False, "Google Calendar libraries not installed. Run: pip install google-auth google-auth-oauthlib google-api-python-client"
        except Exception as e:
            return False, f"Google Calendar setup failed: {e}"
    
    def sync_google_calendar(self) -> List[Dict]:
        """Sync events from Google Calendar"""
        if not self.gcal_available:
            return []
        
        try:
            now = datetime.utcnow().isoformat() + 'Z'
            events_result = self.gcal_service.events().list(
                calendarId='primary',
                timeMin=now,
                maxResults=50,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            return events_result.get('items', [])
            
        except Exception as e:
            print(f"Google Calendar sync error: {e}")
            return []
    
    # ═══════════════════════════════════════════════════════════════
    # UTILITY FUNCTIONS
    # ═══════════════════════════════════════════════════════════════
    
    def format_reminders(self) -> str:
        """Format upcoming reminders for display"""
        upcoming = self.get_upcoming_reminders(5)
        
        if not upcoming:
            return "📅 No upcoming reminders"
        
        output = "📅 UPCOMING REMINDERS:\n"
        output += "═" * 50 + "\n"
        
        for reminder in upcoming:
            time_str = reminder.when.strftime("%Y-%m-%d %H:%M")
            time_until = reminder.time_until()
            
            if time_until.days > 0:
                time_desc = f"in {time_until.days} days"
            elif time_until.seconds > 3600:
                hours = time_until.seconds // 3600
                time_desc = f"in {hours} hours"
            else:
                minutes = time_until.seconds // 60
                time_desc = f"in {minutes} minutes"
            
            output += f"\n🔔 {reminder.message}\n"
            output += f"   {time_str} ({time_desc})\n"
        
        return output
    
    def format_today_schedule(self) -> str:
        """Format today's schedule"""
        events = self.get_today_events()
        reminders = [r for r in self.get_upcoming_reminders() 
                     if r.when.date() == datetime.now().date()]
        
        output = f"📆 TODAY'S SCHEDULE - {datetime.now().strftime('%B %d, %Y')}\n"
        output += "═" * 50 + "\n"
        
        if not events and not reminders:
            output += "\nNo events or reminders scheduled for today."
            return output
        
        # Combine and sort by time
        items = []
        
        for event in events:
            items.append({
                "time": datetime.fromisoformat(event["start"]),
                "type": "event",
                "content": event["title"]
            })
        
        for reminder in reminders:
            items.append({
                "time": reminder.when,
                "type": "reminder",
                "content": reminder.message
            })
        
        items.sort(key=lambda x: x["time"])
        
        for item in items:
            time_str = item["time"].strftime("%H:%M")
            icon = "📌" if item["type"] == "event" else "🔔"
            output += f"\n{icon} {time_str} - {item['content']}"
        
        return output


# ═══════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("📅 JARVIS CALENDAR & REMINDER SYSTEM - TEST")
    print("=" * 60)
    
    def test_notification(reminder: Reminder):
        print(f"\n🔔 REMINDER: {reminder.message}")
    
    calendar = CalendarManager("test_calendar.json")
    calendar.set_notification_callback(test_notification)
    
    # Test natural language reminders
    print("\n📝 Testing natural language reminders...")
    
    test_phrases = [
        "remind me to call mom in 2 hours",
        "remind me about the meeting at 3pm",
        "take a break in 30 minutes",
        "check email tomorrow at 9am"
    ]
    
    for phrase in test_phrases:
        reminder = calendar.add_reminder_natural(phrase)
        if reminder:
            print(f"✓ Created: {reminder.message} at {reminder.when.strftime('%H:%M')}")
        else:
            print(f"✗ Failed to parse: {phrase}")
    
    # Test events
    print("\n📌 Adding test events...")
    calendar.add_event(
        "Team Meeting",
        datetime.now().replace(hour=14, minute=0),
        description="Weekly sync"
    )
    
    # Display schedule
    print("\n" + "=" * 60)
    print(calendar.format_today_schedule())
    print("=" * 60)
    
    print("\n✅ Calendar system test complete!")
    
    # Keep running to test notifications
    print("\nMonitoring reminders (Ctrl+C to stop)...")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        calendar.stop_monitoring()
        print("\n👋 Stopped monitoring")