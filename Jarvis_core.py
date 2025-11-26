"""
jarvis_core_enhanced.py
Enhanced Core AI Assistant Logic with Advanced Memory System & Notes Integration
Features: Persistent memory, context awareness, preference learning, smart retrieval, Notion notes
"""

import datetime
import webbrowser
import subprocess
import os
import platform
import psutil
import pyautogui
from pathlib import Path
import pyttsx3
import speech_recognition as sr
import json
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    print("⚠️  Ollama not installed. AI features will be limited.")

# Notes system import
try:
    from Jarvis_notes import NotionNotesManager, parse_note_command
    NOTES_AVAILABLE = True
except ImportError:
    NOTES_AVAILABLE = False
    print("⚠️  Notes system not available. Place Jarvis_notes.py in the same directory.")


class AIMemorySystem:
    """
    Advanced memory system for JARVIS
    Handles conversation history, user preferences, and context management
    """
    
    def __init__(self, memory_file: str = "jarvis_memory.json"):
        self.memory_file = Path(memory_file)
        self.memory = self._load_memory()
        
        # Memory categories
        self.conversations = self.memory.get("conversations", [])
        self.user_preferences = self.memory.get("user_preferences", {})
        self.user_facts = self.memory.get("user_facts", {})
        self.command_patterns = self.memory.get("command_patterns", defaultdict(int))
        self.app_usage = self.memory.get("app_usage", defaultdict(int))
        self.topics_discussed = self.memory.get("topics_discussed", defaultdict(int))
        
        # Session tracking
        self.current_session = {
            "start_time": datetime.datetime.now().isoformat(),
            "interactions": [],
            "topics": set()
        }
        
    def _load_memory(self) -> Dict:
        """Load memory from JSON file"""
        if self.memory_file.exists():
            try:
                with open(self.memory_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️  Could not load memory: {e}")
                return self._create_empty_memory()
        return self._create_empty_memory()
    
    def _create_empty_memory(self) -> Dict:
        """Create empty memory structure"""
        return {
            "conversations": [],
            "user_preferences": {},
            "user_facts": {},
            "command_patterns": {},
            "app_usage": {},
            "topics_discussed": {},
            "created_at": datetime.datetime.now().isoformat(),
            "last_updated": datetime.datetime.now().isoformat()
        }
    
    def save_memory(self):
        """Save memory to JSON file"""
        try:
            self.memory["conversations"] = self.conversations[-100:]  # Keep last 100 conversations
            self.memory["user_preferences"] = dict(self.user_preferences)
            self.memory["user_facts"] = dict(self.user_facts)
            self.memory["command_patterns"] = dict(self.command_patterns)
            self.memory["app_usage"] = dict(self.app_usage)
            self.memory["topics_discussed"] = dict(self.topics_discussed)
            self.memory["last_updated"] = datetime.datetime.now().isoformat()
            
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(self.memory, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️  Could not save memory: {e}")
    
    def add_interaction(self, command: str, response: str, context: Dict = None):
        """Add interaction to conversation history"""
        interaction = {
            "timestamp": datetime.datetime.now().isoformat(),
            "command": command,
            "response": response,
            "context": context or {}
        }
        
        self.conversations.append(interaction)
        self.current_session["interactions"].append(interaction)
        
        # Auto-save every 5 interactions
        if len(self.conversations) % 5 == 0:
            self.save_memory()
    
    def learn_from_command(self, command: str):
        """Learn patterns from user commands"""
        # Track command patterns
        command_lower = command.lower()
        
        # Count app launches
        if "open" in command_lower:
            apps = ["chrome", "discord", "vscode", "notepad", "files"]
            for app in apps:
                if app in command_lower:
                    self.app_usage[app] = self.app_usage.get(app, 0) + 1
        
        # Track search habits
        if "search" in command_lower or "google" in command_lower:
            self.command_patterns["search"] = self.command_patterns.get("search", 0) + 1
        
        # Track system commands
        if "system info" in command_lower:
            self.command_patterns["system_info"] = self.command_patterns.get("system_info", 0) + 1
    
    def extract_user_facts(self, command: str, response: str):
        """Extract and store user facts from conversations"""
        command_lower = command.lower()
        
        # Example fact extraction patterns
        if "my name is" in command_lower:
            name = command_lower.split("my name is")[1].strip().split()[0]
            self.user_facts["name"] = name
            
        if "i like" in command_lower:
            preference = command_lower.split("i like")[1].strip()
            if "preferences" not in self.user_preferences:
                self.user_preferences["preferences"] = []
            self.user_preferences["preferences"].append({
                "type": "like",
                "value": preference,
                "timestamp": datetime.datetime.now().isoformat()
            })
        
        if "i work" in command_lower or "i'm a" in command_lower:
            # Extract occupation/role
            if "occupation" not in self.user_facts:
                self.user_facts["occupation_mentioned"] = datetime.datetime.now().isoformat()
    
    def get_relevant_context(self, command: str, max_items: int = 5) -> List[Dict]:
        """Retrieve relevant past conversations for context"""
        if not self.conversations:
            return []
        
        command_lower = command.lower()
        relevant = []
        
        # Get recent conversations
        recent = self.conversations[-10:]
        
        # Search for keyword matches
        keywords = set(command_lower.split())
        
        for conv in reversed(self.conversations[-50:]):
            conv_text = (conv.get("command", "") + " " + conv.get("response", "")).lower()
            matches = sum(1 for word in keywords if word in conv_text and len(word) > 3)
            
            if matches > 0:
                relevant.append({
                    "conversation": conv,
                    "relevance": matches
                })
        
        # Sort by relevance and return top matches
        relevant.sort(key=lambda x: x["relevance"], reverse=True)
        return [item["conversation"] for item in relevant[:max_items]]
    
    def get_user_summary(self) -> str:
        """Generate summary of what JARVIS knows about the user"""
        summary_parts = []
        
        if self.user_facts:
            summary_parts.append(f"User facts: {len(self.user_facts)} known")
        
        if self.app_usage:
            most_used = max(self.app_usage.items(), key=lambda x: x[1])
            summary_parts.append(f"Most used app: {most_used[0]} ({most_used[1]} times)")
        
        if self.conversations:
            summary_parts.append(f"Total conversations: {len(self.conversations)}")
        
        return " | ".join(summary_parts) if summary_parts else "No data yet"
    
    def build_ai_context(self, command: str, username: str) -> str:
        """Build enriched context for AI responses"""
        context_parts = [
            f"You are JARVIS, an AI assistant for {username}.",
            "You are helpful, concise, and friendly.",
        ]
        
        # Add user facts if available
        if self.user_facts:
            facts_str = ", ".join([f"{k}: {v}" for k, v in self.user_facts.items()])
            context_parts.append(f"User info: {facts_str}")
        
        # Add usage patterns
        if self.app_usage:
            apps = ", ".join([k for k in sorted(self.app_usage.keys(), key=self.app_usage.get, reverse=True)[:3]])
            context_parts.append(f"User frequently uses: {apps}")
        
        return " ".join(context_parts)


class JarvisCore:
    """
    Core JARVIS Assistant Logic with Enhanced AI Memory & Notes System
    """
    
    def __init__(self):
        # User info
        self.username = os.getlogin()
        self.home_dir = str(Path.home())
        
        # Initialize AI Memory System
        self.memory = AIMemorySystem()
        
        # Initialize Notes System
        if NOTES_AVAILABLE:
            self.notes_manager = NotionNotesManager()
            print("✓ Notes system initialized")
        else:
            self.notes_manager = None
        
        # Text-to-speech
        try:
            self.engine = pyttsx3.init()
            self.tts_available = True
        except:
            self.tts_available = False
        
        # Common paths
        self.paths = {
            'downloads': str(Path.home() / 'Downloads'),
            'documents': str(Path.home() / 'Documents'),
            'desktop': str(Path.home() / 'Desktop'),
            'pictures': str(Path.home() / 'Pictures'),
        }
        
        # App paths (Windows)
        self.app_paths = {
            'chrome': r'C:\Program Files\Google\Chrome\Application\chrome.exe',
            'notepad': 'notepad.exe',
            'calculator': 'calc.exe',
            'paint': 'mspaint.exe',
        }
    
    def speak(self, text):
        """Text to speech"""
        if self.tts_available:
            try:
                self.engine.say(text)
                self.engine.runAndWait()
            except:
                pass
    
    # ═══════════════════════════════════════════════════════════════
    # NOTES SYSTEM INTEGRATION
    # ═══════════════════════════════════════════════════════════════
    
    def handle_note_creation(self, command: str) -> Tuple[str, bool]:
        """Handle note creation commands"""
        if not self.notes_manager:
            return "Notes system not available. Please install Jarvis_notes.py", False
        
        # Parse the command
        content, title, tags = parse_note_command(command)
        
        if not content:
            return "I didn't catch what you want to note. Please try again.", True
        
        # Create the note
        success, message = self.notes_manager.create_note(
            content=content,
            title=title,
            tags=tags
        )
        
        # Add to memory
        self.memory.add_interaction(command, message, {"action": "note_created"})
        
        return message, True
    
    def handle_note_search(self, query: str) -> Tuple[str, bool]:
        """Handle note search commands"""
        if not self.notes_manager:
            return "Notes system not available", False
        
        results = self.notes_manager.search_notes(query)
        
        if not results:
            return f"No notes found for '{query}'", True
        
        # Format results
        response = f"Found {len(results)} note(s):\n\n"
        for i, note in enumerate(results[:5], 1):
            response += f"{i}. {note['title']}\n"
            # Show snippet
            content_snippet = note['content'][:100]
            if len(note['content']) > 100:
                content_snippet += "..."
            response += f"   {content_snippet}\n"
            response += f"   Tags: {', '.join(note['tags'])}\n\n"
        
        # Don't speak long results
        should_speak = len(results) <= 2
        return response, should_speak
    
    def handle_recent_notes(self, limit: int = 5) -> Tuple[str, bool]:
        """Show recent notes"""
        if not self.notes_manager:
            return "Notes system not available", False
        
        notes = self.notes_manager.get_recent_notes(limit)
        
        if not notes:
            return "No notes found", True
        
        response = f"Your {len(notes)} most recent note(s):\n\n"
        for i, note in enumerate(notes, 1):
            response += f"{i}. {note['title']}\n"
            # Parse the date nicely
            created_date = note['created'][:10]
            response += f"   Created: {created_date}\n"
            response += f"   Tags: {', '.join(note['tags'])}\n\n"
        
        return response, False
    
    def handle_notes_by_tag(self, tag: str) -> Tuple[str, bool]:
        """Get notes by tag"""
        if not self.notes_manager:
            return "Notes system not available", False
        
        notes = self.notes_manager.get_notes_by_tag(tag)
        
        if not notes:
            return f"No notes found with tag '{tag}'", True
        
        response = f"Found {len(notes)} note(s) tagged '{tag}':\n\n"
        for i, note in enumerate(notes[:5], 1):
            response += f"{i}. {note['title']}\n"
            response += f"   {note['content'][:80]}...\n\n"
        
        return response, False
    
    def handle_notes_stats(self) -> Tuple[str, bool]:
        """Get notes statistics"""
        if not self.notes_manager:
            return "Notes system not available", False
        
        stats = self.notes_manager.get_stats()
        
        response = f"""Notes Statistics:
• Total notes: {stats['total_notes']}
• Total tags: {stats['total_tags']}
• Recent notes (7 days): {stats['recent_notes']}
• Notion sync: {'Enabled' if stats['notion_enabled'] else 'Disabled'}"""
        
        return response, False
    
    def configure_notion(self, token: str, database_id: str) -> Tuple[str, bool]:
        """Configure Notion integration"""
        if not self.notes_manager:
            return "Notes system not available", False
        
        success, message = self.notes_manager.save_notion_config(token, database_id)
        return message, True
    
    # ═══════════════════════════════════════════════════════════════
    # COMMAND PROCESSING (Enhanced)
    # ═══════════════════════════════════════════════════════════════
    
    def handle_command(self, command):
        """
        Main command handler with Notes system integration
        Returns: (response_text, should_speak)
        """
        if not command:
            return "I didn't catch that. Please try again.", True
        
        command_lower = command.lower().strip()
        
        # Learn from the command
        self.memory.learn_from_command(command)
        
        # ═══════════════════════════════════════════════════════
        # NOTES COMMANDS
        # ═══════════════════════════════════════════════════════
        
        # Note creation
        if any(phrase in command_lower for phrase in 
               ['take a note', 'take note', 'note:', 'remember to', 'write down', 'jot down']):
            response, should_speak = self.handle_note_creation(command)
            self.memory.add_interaction(command, response)
            return response, should_speak
        
        # Note search
        elif 'search notes' in command_lower or 'find notes' in command_lower:
            query = command_lower.replace('search notes for', '').replace('search notes', '').replace('find notes about', '').replace('find notes', '').strip()
            if not query:
                return "What would you like to search for?", True
            response, should_speak = self.handle_note_search(query)
            return response, should_speak
        
        # Recent notes
        elif 'recent notes' in command_lower or 'latest notes' in command_lower or 'show notes' in command_lower:
            response, should_speak = self.handle_recent_notes()
            return response, should_speak
        
        # Notes by tag
        elif 'notes tagged' in command_lower:
            tag = command_lower.split('notes tagged')[-1].strip()
            if not tag:
                return "Which tag would you like to search for?", True
            response, should_speak = self.handle_notes_by_tag(tag)
            return response, should_speak
        
        # Notes statistics
        elif 'notes stats' in command_lower or 'note statistics' in command_lower:
            response, should_speak = self.handle_notes_stats()
            return response, should_speak
        
        # Notion configuration
        elif 'configure notion' in command_lower or 'setup notion' in command_lower:
            return "Please provide your Notion token and database ID. You can configure it manually in notion_config.json", False
        
        # ═══════════════════════════════════════════════════════
        # EXISTING COMMANDS
        # ═══════════════════════════════════════════════════════
        
        # Memory commands
        elif 'remember that' in command_lower:
            fact = command_lower.replace('remember that', '').strip()
            self.memory.user_facts[fact] = datetime.datetime.now().isoformat()
            self.memory.save_memory()
            response = f"I'll remember: {fact}"
            self.memory.add_interaction(command, response)
            return response, True
        
        elif 'what do you remember' in command_lower or 'what do you know about me' in command_lower:
            if self.memory.user_facts:
                facts = "\n".join([f"• {fact}" for fact in self.memory.user_facts.keys()])
                response = f"Here's what I remember:\n{facts}"
            else:
                response = "I don't have any stored facts yet. You can tell me things to remember by saying 'remember that...'"
            return response, False
        
        elif 'forget everything' in command_lower:
            self.memory.memory = self.memory._create_empty_memory()
            self.memory.save_memory()
            response = "Memory cleared"
            return response, True
        
        # Time and Date
        elif 'time' in command_lower:
            return self.get_time()
        elif 'date' in command_lower:
            return self.get_date()
        
        # File Management
        elif 'open files' in command_lower or 'file explorer' in command_lower:
            return self.open_file_explorer()
        elif 'open downloads' in command_lower:
            return self.open_folder('downloads')
        elif 'open documents' in command_lower:
            return self.open_folder('documents')
        elif 'open desktop' in command_lower:
            return self.open_folder('desktop')
        
        # Applications
        elif 'open chrome' in command_lower:
            return self.open_chrome()
        elif 'open notepad' in command_lower:
            return self.open_notepad()
        elif 'calculator' in command_lower:
            return self.open_calculator()
        elif 'paint' in command_lower:
            return self.open_paint()
        elif 'task manager' in command_lower:
            return self.open_task_manager()
        
        # System Info
        elif 'system info' in command_lower or 'system information' in command_lower:
            return self.get_system_info()
        elif 'screenshot' in command_lower:
            return self.take_screenshot()
        
        # Web Search
        elif 'search' in command_lower and 'google' in command_lower:
            return self.web_search(command)
        elif 'youtube' in command_lower:
            return self.youtube_search(command)
        
        # Volume Control
        elif 'volume up' in command_lower:
            return self.volume_up()
        elif 'volume down' in command_lower:
            return self.volume_down()
        elif 'mute' in command_lower:
            return self.mute()
        
        # Help
        elif 'help' in command_lower or 'what can you do' in command_lower:
            return self.get_help()
        
        # System Control Warnings
        elif 'shutdown' in command_lower:
            return self.shutdown_warning()
        elif 'restart' in command_lower:
            return self.restart_warning()
        
        # Default: AI Response with Memory Context
        else:
            response, should_speak = self.ai_response(command)
            self.memory.add_interaction(command, response)
            self.memory.extract_user_facts(command, response)
            return response, should_speak
    
    # ═══════════════════════════════════════════════════════════════
    # FILE MANAGEMENT
    # ═══════════════════════════════════════════════════════════════
    
    def open_file_explorer(self):
        """Open File Explorer"""
        try:
            if platform.system() == "Windows":
                subprocess.Popen(['explorer'])
            return "Opening File Explorer", True
        except Exception as e:
            return f"Error: {e}", False
    
    def open_folder(self, folder_name):
        """Open specific folder"""
        try:
            path = self.paths.get(folder_name)
            if path and os.path.exists(path):
                if platform.system() == "Windows":
                    os.startfile(path)
                return f"Opening {folder_name}", True
            return f"Folder not found: {folder_name}", False
        except Exception as e:
            return f"Error: {e}", False
    
    # ═══════════════════════════════════════════════════════════════
    # APPLICATIONS
    # ═══════════════════════════════════════════════════════════════
    
    def open_chrome(self):
        """Open Google Chrome"""
        try:
            chrome_path = self.app_paths.get('chrome')
            if chrome_path and os.path.exists(chrome_path):
                subprocess.Popen([chrome_path])
                return "Opening Chrome", True
            # Try default
            webbrowser.open('http://google.com')
            return "Opening browser", True
        except Exception as e:
            return f"Error: {e}", False
    
    def open_notepad(self):
        """Open Notepad"""
        try:
            subprocess.Popen(['notepad.exe'])
            return "Opening Notepad", True
        except Exception as e:
            return f"Error: {e}", False
    
    def open_calculator(self):
        """Open Calculator"""
        try:
            subprocess.Popen(['calc.exe'])
            return "Opening Calculator", True
        except Exception as e:
            return f"Error: {e}", False
    
    def open_paint(self):
        """Open Paint"""
        try:
            subprocess.Popen(['mspaint.exe'])
            return "Opening Paint", True
        except Exception as e:
            return f"Error: {e}", False
    
    def open_task_manager(self):
        """Open Task Manager"""
        try:
            subprocess.Popen(['taskmgr.exe'])
            return "Opening Task Manager", True
        except Exception as e:
            return f"Error: {e}", False
    
    # ═══════════════════════════════════════════════════════════════
    # SYSTEM INFORMATION
    # ═══════════════════════════════════════════════════════════════
    
    def get_system_info(self):
        """Get system information"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            info = f"""System Information:
• CPU Usage: {cpu_percent}%
• Memory: {memory.percent}% used ({memory.used / (1024**3):.1f}GB / {memory.total / (1024**3):.1f}GB)
• Disk: {disk.percent}% used ({disk.used / (1024**3):.1f}GB / {disk.total / (1024**3):.1f}GB)
• OS: {platform.system()} {platform.release()}"""
            return info, False
        except Exception as e:
            return f"Error getting system info: {e}", False
    
    def take_screenshot(self):
        """Take a screenshot"""
        try:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
            filepath = os.path.join(self.paths['pictures'], filename)
            
            screenshot = pyautogui.screenshot()
            screenshot.save(filepath)
            
            return f"Screenshot saved to {filepath}", True
        except Exception as e:
            return f"Screenshot failed: {e}", False
    
    # ═══════════════════════════════════════════════════════════════
    # TIME & DATE
    # ═══════════════════════════════════════════════════════════════
    
    def get_time(self):
        """Get current time"""
        current_time = datetime.datetime.now().strftime("%I:%M %p")
        return f"It's {current_time}", True
    
    def get_date(self):
        """Get current date"""
        current_date = datetime.datetime.now().strftime("%B %d, %Y")
        return f"Today is {current_date}", True
    
    # ═══════════════════════════════════════════════════════════════
    # WEB SEARCH
    # ═══════════════════════════════════════════════════════════════
    
    def web_search(self, command):
        """Search Google"""
        query = command.replace("search", "").replace("google", "").replace("for", "").strip()
        if query:
            try:
                url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
                webbrowser.open(url)
                return f"Searching Google for: {query}", True
            except Exception as e:
                return f"Search failed: {e}", False
        return "What would you like me to search?", True
    
    def youtube_search(self, command):
        """Search YouTube"""
        query = command.replace("youtube", "").replace("search", "").strip()
        if query:
            try:
                url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
                webbrowser.open(url)
                return f"Searching YouTube for: {query}", True
            except Exception as e:
                return f"YouTube search failed: {e}", False
        try:
            webbrowser.open("https://www.youtube.com")
            return "Opening YouTube", True
        except Exception as e:
            return f"Error: {e}", False
    
    # ═══════════════════════════════════════════════════════════════
    # SYSTEM CONTROL
    # ═══════════════════════════════════════════════════════════════
    
    def shutdown_warning(self):
        """Shutdown warning"""
        return "Shutdown command requires confirmation. Say 'confirm shutdown' to proceed.", True
    
    def restart_warning(self):
        """Restart warning"""
        return "Restart command requires confirmation. Say 'confirm restart' to proceed.", True
    
    def volume_up(self):
        """Increase volume"""
        try:
            pyautogui.press("volumeup")
            return "Volume increased", True
        except Exception as e:
            return f"Error: {e}", False
    
    def volume_down(self):
        """Decrease volume"""
        try:
            pyautogui.press("volumedown")
            return "Volume decreased", True
        except Exception as e:
            return f"Error: {e}", False
    
    def mute(self):
        """Mute/unmute volume"""
        try:
            pyautogui.press("volumemute")
            return "Volume muted", True
        except Exception as e:
            return f"Error: {e}", False
    
    # ═══════════════════════════════════════════════════════════════
    # HELP & INFO
    # ═══════════════════════════════════════════════════════════════
    
    def get_help(self):
        """Return help information"""
        help_text = """Available Commands:

📝 NOTES:
• take a note: [content]
• search notes for [query]
• show recent notes
• notes tagged [tag]
• notes stats

📁 FILE MANAGEMENT:
• open files/downloads/desktop/documents

📱 APPS:
• open chrome/notepad/calculator/paint
• task manager

🖥️  SYSTEM:
• system info
• screenshot

⏰ TIME:
• what time is it
• what's the date

🔍 SEARCH:
• search [query]
• youtube [query]

🎵 CONTROLS:
• volume up/down/mute

🧠 MEMORY:
• remember that [fact]
• what do you remember

❓ HELP:
• help - show this message

Ask me anything!"""
        return help_text, False
    
    # ═══════════════════════════════════════════════════════════════
    # AI RESPONSE (Enhanced with Memory Context)
    # ═══════════════════════════════════════════════════════════════
    
    def ai_response(self, command):
        """
        AI-powered response using Ollama with enhanced memory context
        """
        if not OLLAMA_AVAILABLE:
            return "I'm not sure how to handle that command. Type 'help' for available commands.", False
        
        try:
            # Build enriched context from memory
            context = self.memory.build_ai_context(command, self.username)
            
            messages = [
                {
                    'role': 'system', 
                    'content': context
                }
            ]
            
            # Add relevant past conversations
            relevant_context = self.memory.get_relevant_context(command, max_items=3)
            for conv in relevant_context:
                messages.append({
                    'role': 'user',
                    'content': conv['command']
                })
                messages.append({
                    'role': 'assistant',
                    'content': conv['response']
                })
            
            # Add current command
            messages.append({
                'role': 'user',
                'content': command
            })
            
            response = ollama.chat(model='llama3.2:3b', messages=messages)
            ai_text = response['message']['content']
            
            # Only speak if response is short
            should_speak = len(ai_text) < 100
            
            return ai_text, should_speak
            
        except Exception as e:
            return f"AI error: {str(e)}. Type 'help' for available commands.", False
    
    def __del__(self):
        """Cleanup - save memory on exit"""
        try:
            self.memory.save_memory()
            print("\n💾 Memory saved successfully")
        except:
            pass


# ═══════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 60)
    print("🤖 JARVIS CORE - Enhanced with AI Memory & Notes")
    print("=" * 60)
    
    jarvis = JarvisCore()
    
    print(f"\nUser: {jarvis.username}")
    print(f"Home: {jarvis.home_dir}")
    print(f"TTS: {'✓' if jarvis.tts_available else '✗'}")
    print(f"Ollama: {'✓' if OLLAMA_AVAILABLE else '✗'}")
    print(f"Notes: {'✓' if NOTES_AVAILABLE else '✗'}")
    print(f"Memory: {jarvis.memory.get_user_summary()}")
    
    print("\n" + "=" * 60)
    print("Testing enhanced commands...")
    print("=" * 60)
    
    test_commands = [
        "what time is it",
        "take a note: Test JARVIS notes integration",
        "search notes for test",
        "show recent notes",
        "remember that I love Python programming",
        "what do you remember about me"
    ]
    
    for cmd in test_commands:
        print(f"\n> {cmd}")
        response, should_speak = jarvis.handle_command(cmd)
        print(f"Response: {response}")
        print(f"Should speak: {should_speak}")
    
    print("\n" + "=" * 60)
    print("Memory Status:")
    print(jarvis.memory.get_user_summary())
    print("=" * 60)