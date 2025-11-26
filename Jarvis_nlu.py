"""
Jarvis_nlu.py
Natural Language Understanding with Intent Detection & Entity Extraction
Makes JARVIS understand commands more naturally
"""

import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json

try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    print("⚠️  spaCy not installed. Run: pip install spacy && python -m spacy download en_core_web_sm")


class NaturalLanguageProcessor:
    """
    Advanced NLU for understanding user commands
    Detects intents and extracts entities (apps, times, dates, etc.)
    """
    
    def __init__(self):
        # Load spaCy model
        if SPACY_AVAILABLE:
            try:
                print("🧠 Loading NLU model...")
                self.nlp = spacy.load("en_core_web_sm")
                print("✓ NLU model loaded")
            except OSError:
                print("⚠️  spaCy model not found. Run: python -m spacy download en_core_web_sm")
                self.nlp = None
        else:
            self.nlp = None
        
        # Define intent patterns (keywords and phrases)
        self.intent_patterns = {
            'open_app': [
                'open', 'launch', 'start', 'run', 'execute',
                'open up', 'fire up', 'boot up'
            ],
            'close_app': [
                'close', 'quit', 'exit', 'kill', 'stop',
                'shut down', 'terminate'
            ],
            'calendar_add': [
                'remind', 'reminder', 'put on calendar', 'add to calendar',
                'schedule', 'add event', 'calendar event', 'create reminder',
                'set reminder', 'add appointment'
            ],
            'calendar_view': [
                'schedule', 'calendar', 'what\'s on', 'show calendar',
                'today\'s schedule', 'upcoming', 'my events', 'my schedule',
                'what do i have', 'any meetings'
            ],
            'web_search': [
                'search', 'google', 'look up', 'find information',
                'search for', 'google for', 'look for'
            ],
            'youtube': [
                'youtube', 'play video', 'watch', 'show me video'
            ],
            'system_info': [
                'system info', 'system information', 'system stats',
                'how is my system', 'computer stats'
            ],
            'time': [
                'what time', 'current time', 'time is it',
                'what\'s the time', 'tell me the time'
            ],
            'date': [
                'what date', 'today\'s date', 'what day',
                'what\'s today', 'current date'
            ],
            'weather': [
                'weather', 'temperature', 'how hot', 'how cold',
                'is it raining', 'forecast'
            ],
            'email': [
                'email', 'send email', 'check email', 'read email',
                'unread emails', 'mail'
            ],
            'file_operation': [
                'find file', 'search file', 'locate file', 'open file',
                'delete file', 'move file', 'copy file'
            ],
            'automation': [
                'work mode', 'focus mode', 'gaming mode', 'meeting mode',
                'end of day', 'morning routine'
            ],
            'screenshot': [
                'screenshot', 'screen capture', 'capture screen',
                'take screenshot', 'snap screen'
            ],
            'volume': [
                'volume', 'sound', 'mute', 'unmute',
                'louder', 'quieter', 'volume up', 'volume down'
            ]
        }
        
        # Common application names
        self.app_names = {
            'chrome': ['chrome', 'google chrome', 'browser'],
            'discord': ['discord'],
            'vscode': ['vscode', 'vs code', 'visual studio code', 'code'],
            'notepad': ['notepad'],
            'spotify': ['spotify', 'music'],
            'excel': ['excel', 'spreadsheet'],
            'word': ['word', 'document'],
            'calculator': ['calculator', 'calc'],
            'task manager': ['task manager', 'taskmgr'],
            'file explorer': ['file explorer', 'explorer', 'files'],
        }
    
    def parse_command(self, command: str) -> Dict:
        """
        Parse a command and extract intent + entities
        
        Args:
            command: User's natural language command
            
        Returns:
            Dict with intent, entities, and confidence
        """
        command_lower = command.lower().strip()
        
        result = {
            'original': command,
            'normalized': command_lower,
            'intent': None,
            'confidence': 0.0,
            'entities': {},
            'parameters': {}
        }
        
        # Detect intent
        intent, confidence = self._detect_intent(command_lower)
        result['intent'] = intent
        result['confidence'] = confidence
        
        # Extract entities using spaCy (if available)
        if self.nlp:
            result['entities'] = self._extract_entities_spacy(command)
        
        # Extract specific entities based on intent
        result['entities'].update(self._extract_custom_entities(command_lower, intent))
        
        # Extract parameters
        result['parameters'] = self._extract_parameters(command_lower, intent)
        
        return result
    
    def _detect_intent(self, command: str) -> Tuple[str, float]:
        """
        Detect the intent of a command
        
        Returns:
            Tuple of (intent, confidence_score)
        """
        max_confidence = 0.0
        detected_intent = 'unknown'
        
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if pattern in command:
                    # Calculate confidence based on pattern length
                    confidence = len(pattern.split()) / len(command.split())
                    confidence = min(confidence, 1.0)
                    
                    if confidence > max_confidence:
                        max_confidence = confidence
                        detected_intent = intent
        
        return detected_intent, max_confidence
    
    def _extract_entities_spacy(self, text: str) -> Dict:
        """Extract named entities using spaCy"""
        entities = {
            'PERSON': [],
            'ORG': [],
            'GPE': [],  # Geopolitical entity (city, country)
            'TIME': [],
            'DATE': [],
            'MONEY': [],
            'QUANTITY': []
        }
        
        try:
            doc = self.nlp(text)
            for ent in doc.ents:
                if ent.label_ in entities:
                    entities[ent.label_].append(ent.text)
        except:
            pass
        
        # Remove empty lists
        return {k: v for k, v in entities.items() if v}
    
    def _extract_custom_entities(self, command: str, intent: str) -> Dict:
        """Extract custom entities specific to JARVIS"""
        entities = {}
        
        # Extract application name
        if intent in ['open_app', 'close_app']:
            for app, patterns in self.app_names.items():
                for pattern in patterns:
                    if pattern in command:
                        entities['app_name'] = app
                        break
                if 'app_name' in entities:
                    break
        
        # Extract time expressions
        time_match = self._extract_time(command)
        if time_match:
            entities['time'] = time_match
        
        # Extract date expressions
        date_match = self._extract_date(command)
        if date_match:
            entities['date'] = date_match
        
        return entities
    
    def _extract_time(self, text: str) -> Optional[str]:
        """Extract time from text (e.g., '2pm', '14:30', '2:30 PM')"""
        # Pattern: HH:MM AM/PM or HH AM/PM or HHMM
        time_patterns = [
            r'(\d{1,2}):(\d{2})\s*(am|pm|AM|PM)',
            r'(\d{1,2})\s*(am|pm|AM|PM)',
            r'(\d{1,2}):(\d{2})',
            r'at\s+(\d{1,2})'
        ]
        
        for pattern in time_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        
        return None
    
    def _extract_date(self, text: str) -> Optional[str]:
        """Extract date from text"""
        text_lower = text.lower()
        
        # Relative dates
        if 'today' in text_lower:
            return 'today'
        if 'tomorrow' in text_lower:
            return 'tomorrow'
        if 'yesterday' in text_lower:
            return 'yesterday'
        
        # Weekdays
        weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        for day in weekdays:
            if day in text_lower:
                return day
        
        # Specific dates (e.g., "November 15", "15th", "the 20th")
        date_pattern = r'(\d{1,2})(st|nd|rd|th)?'
        match = re.search(date_pattern, text)
        if match:
            return match.group(0)
        
        return None
    
    def _extract_parameters(self, command: str, intent: str) -> Dict:
        """Extract additional parameters based on intent"""
        params = {}
        
        # For search/google queries
        if intent in ['web_search', 'youtube']:
            # Remove the trigger words to get the query
            for trigger in self.intent_patterns[intent]:
                command = command.replace(trigger, '')
            command = command.replace('for', '').strip()
            if command:
                params['query'] = command
        
        # For calendar commands, extract the message
        if intent == 'calendar_add':
            # Try to extract the reminder message
            # Pattern: "remind me to X" or "put on calendar Y"
            patterns = [
                r'remind me to (.+)',
                r'reminder to (.+)',
                r'put on calendar (.+)',
                r'add to calendar (.+)',
                r'schedule (.+)',
                r'add event (.+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, command)
                if match:
                    params['reminder_text'] = match.group(1).strip()
                    break
        
        return params
    
    def improve_command(self, command: str, context: Optional[str] = None) -> str:
        """
        Improve/normalize a command for better understanding
        Handles pronouns, references, etc.
        
        Args:
            command: User's command
            context: Previous context (e.g., last command)
            
        Returns:
            Improved command
        """
        command_lower = command.lower().strip()
        
        # Handle "do that again" / "repeat" references
        if context and any(phrase in command_lower for phrase in ['do that again', 'repeat that', 'same thing', 'again']):
            return context
        
        # Handle pronoun references
        if context and any(word in command_lower for word in ['it', 'that', 'this']):
            # Try to resolve "open it" → "open [app from context]"
            if 'open' in command_lower and 'open' in context.lower():
                return context
        
        return command
    
    def get_suggestions(self, partial_command: str) -> List[str]:
        """
        Get command suggestions based on partial input
        
        Args:
            partial_command: Incomplete command
            
        Returns:
            List of suggested completions
        """
        suggestions = []
        partial_lower = partial_command.lower()
        
        # Match against common patterns
        common_commands = [
            "open chrome",
            "open discord",
            "open vscode",
            "today's schedule",
            "what time is it",
            "system info",
            "take screenshot",
            "remind me to",
            "put on calendar",
            "search for",
            "work mode",
            "focus mode"
        ]
        
        for cmd in common_commands:
            if cmd.startswith(partial_lower):
                suggestions.append(cmd)
        
        return suggestions[:5]  # Return top 5


# ═══════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 70)
    print("🧠 JARVIS NLU SYSTEM - TEST")
    print("=" * 70)
    
    nlu = NaturalLanguageProcessor()
    
    # Test commands
    test_commands = [
        "open chrome",
        "Could you please launch Discord for me?",
        "remind me to call mom at 3pm tomorrow",
        "what's on my calendar today",
        "search for best laptops 2024",
        "tell me the time",
        "take a screenshot",
        "put on calendar: dentist appointment at 2pm"
    ]
    
    print("\n🧪 Testing intent detection and entity extraction:\n")
    
    for cmd in test_commands:
        print(f"Command: '{cmd}'")
        result = nlu.parse_command(cmd)
        print(f"  Intent: {result['intent']} (confidence: {result['confidence']:.2f})")
        if result['entities']:
            print(f"  Entities: {result['entities']}")
        if result['parameters']:
            print(f"  Parameters: {result['parameters']}")
        print()
    
    # Test command improvement
    print("\n🔄 Testing context-aware command improvement:")
    context = "open chrome"
    improved = nlu.improve_command("do that again", context)
    print(f"Original: 'do that again'")
    print(f"Context: '{context}'")
    print(f"Improved: '{improved}'")
    
    # Test suggestions
    print("\n💡 Testing command suggestions:")
    suggestions = nlu.get_suggestions("open")
    print(f"Partial: 'open'")
    print(f"Suggestions: {suggestions}")
    
    print("\n" + "=" * 70)
    print("✅ NLU SYSTEM TEST COMPLETE")
    print("=" * 70)