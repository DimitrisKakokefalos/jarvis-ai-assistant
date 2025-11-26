"""
jarvis_memory_system.py
Smart Memory System for JARVIS
Learns from user interactions, stores preferences, and provides context
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import hashlib


class SmartMemory:
    """
    Advanced memory system that learns from user behavior
    Stores preferences, command history, and contextual information
    """
    
    def __init__(self, memory_file: str = "jarvis_memory.json"):
        self.memory_file = Path(memory_file)
        self.memory = self._load_memory()
        
    def _load_memory(self) -> Dict:
        """Load memory from JSON file"""
        if self.memory_file.exists():
            try:
                with open(self.memory_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        
        # Default memory structure
        return {
            "preferences": {},
            "command_history": [],
            "frequent_commands": {},
            "habits": {},
            "context": {},
            "learned_shortcuts": {},
            "user_info": {},
            "command_patterns": {}
        }
    
    def save(self):
        """Save memory to file"""
        try:
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(self.memory, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ Failed to save memory: {e}")
    
    # ═══════════════════════════════════════════════════════════════
    # COMMAND LEARNING
    # ═══════════════════════════════════════════════════════════════
    
    def record_command(self, command: str, response: str, success: bool = True):
        """Record a command execution for learning"""
        timestamp = datetime.now().isoformat()
        hour = datetime.now().hour
        
        # Add to history (keep last 1000)
        self.memory["command_history"].append({
            "command": command,
            "response": response,
            "success": success,
            "timestamp": timestamp,
            "hour": hour
        })
        
        if len(self.memory["command_history"]) > 1000:
            self.memory["command_history"] = self.memory["command_history"][-1000:]
        
        # Track frequency
        cmd_lower = command.lower().strip()
        if cmd_lower not in self.memory["frequent_commands"]:
            self.memory["frequent_commands"][cmd_lower] = {
                "count": 0,
                "last_used": timestamp,
                "success_rate": []
            }
        
        self.memory["frequent_commands"][cmd_lower]["count"] += 1
        self.memory["frequent_commands"][cmd_lower]["last_used"] = timestamp
        self.memory["frequent_commands"][cmd_lower]["success_rate"].append(success)
        
        # Keep only last 50 success/fail records
        if len(self.memory["frequent_commands"][cmd_lower]["success_rate"]) > 50:
            self.memory["frequent_commands"][cmd_lower]["success_rate"] = \
                self.memory["frequent_commands"][cmd_lower]["success_rate"][-50:]
        
        # Learn time-based habits
        self._learn_habits(cmd_lower, hour)
        
        self.save()
    
    def _learn_habits(self, command: str, hour: int):
        """Learn time-based command patterns"""
        if command not in self.memory["habits"]:
            self.memory["habits"][command] = {
                "hours": [0] * 24,
                "days": [0] * 7,
                "preferred_time": None
            }
        
        self.memory["habits"][command]["hours"][hour] += 1
        
        # Determine preferred time
        hour_counts = self.memory["habits"][command]["hours"]
        max_hour = hour_counts.index(max(hour_counts))
        self.memory["habits"][command]["preferred_time"] = max_hour
    
    def get_frequent_commands(self, top_n: int = 10) -> List[Dict]:
        """Get most frequently used commands"""
        commands = []
        for cmd, data in self.memory["frequent_commands"].items():
            success_rate = sum(data["success_rate"]) / len(data["success_rate"]) if data["success_rate"] else 0
            commands.append({
                "command": cmd,
                "count": data["count"],
                "success_rate": success_rate,
                "last_used": data["last_used"]
            })
        
        commands.sort(key=lambda x: x["count"], reverse=True)
        return commands[:top_n]
    
    def suggest_command(self) -> Optional[str]:
        """Suggest a command based on current time and habits"""
        current_hour = datetime.now().hour
        
        # Find commands commonly used at this hour
        suggestions = []
        for cmd, habit in self.memory["habits"].items():
            if habit["hours"][current_hour] > 5:  # Used at least 5 times at this hour
                suggestions.append({
                    "command": cmd,
                    "frequency": habit["hours"][current_hour]
                })
        
        if suggestions:
            suggestions.sort(key=lambda x: x["frequency"], reverse=True)
            return suggestions[0]["command"]
        
        return None
    
    # ═══════════════════════════════════════════════════════════════
    # PREFERENCES
    # ═══════════════════════════════════════════════════════════════
    
    def set_preference(self, key: str, value: Any):
        """Store a user preference"""
        self.memory["preferences"][key] = {
            "value": value,
            "updated": datetime.now().isoformat()
        }
        self.save()
    
    def get_preference(self, key: str, default: Any = None) -> Any:
        """Get a user preference"""
        if key in self.memory["preferences"]:
            return self.memory["preferences"][key]["value"]
        return default
    
    def set_preferences_batch(self, preferences: Dict[str, Any]):
        """Set multiple preferences at once"""
        for key, value in preferences.items():
            self.set_preference(key, value)
    
    # ═══════════════════════════════════════════════════════════════
    # USER INFORMATION
    # ═══════════════════════════════════════════════════════════════
    
    def set_user_info(self, key: str, value: Any):
        """Store user information"""
        self.memory["user_info"][key] = value
        self.save()
    
    def get_user_info(self, key: str, default: Any = None) -> Any:
        """Get user information"""
        return self.memory["user_info"].get(key, default)
    
    # ═══════════════════════════════════════════════════════════════
    # CONTEXT MANAGEMENT
    # ═══════════════════════════════════════════════════════════════
    
    def set_context(self, key: str, value: Any, ttl_minutes: int = 60):
        """Set contextual information with TTL"""
        expires = (datetime.now() + timedelta(minutes=ttl_minutes)).isoformat()
        self.memory["context"][key] = {
            "value": value,
            "expires": expires,
            "created": datetime.now().isoformat()
        }
        self.save()
    
    def get_context(self, key: str, default: Any = None) -> Any:
        """Get contextual information if not expired"""
        if key in self.memory["context"]:
            ctx = self.memory["context"][key]
            expires = datetime.fromisoformat(ctx["expires"])
            if datetime.now() < expires:
                return ctx["value"]
            else:
                # Remove expired context
                del self.memory["context"][key]
                self.save()
        return default
    
    def clear_expired_context(self):
        """Remove all expired context"""
        now = datetime.now()
        expired_keys = []
        
        for key, ctx in self.memory["context"].items():
            expires = datetime.fromisoformat(ctx["expires"])
            if now >= expires:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.memory["context"][key]
        
        if expired_keys:
            self.save()
    
    # ═══════════════════════════════════════════════════════════════
    # SHORTCUTS & ALIASES
    # ═══════════════════════════════════════════════════════════════
    
    def learn_shortcut(self, shortcut: str, full_command: str):
        """Learn a user-defined shortcut"""
        self.memory["learned_shortcuts"][shortcut.lower()] = {
            "command": full_command,
            "created": datetime.now().isoformat(),
            "use_count": 0
        }
        self.save()
    
    def get_shortcut(self, shortcut: str) -> Optional[str]:
        """Get the full command for a shortcut"""
        shortcut = shortcut.lower()
        if shortcut in self.memory["learned_shortcuts"]:
            self.memory["learned_shortcuts"][shortcut]["use_count"] += 1
            self.save()
            return self.memory["learned_shortcuts"][shortcut]["command"]
        return None
    
    def list_shortcuts(self) -> Dict[str, str]:
        """List all learned shortcuts"""
        return {
            shortcut: data["command"] 
            for shortcut, data in self.memory["learned_shortcuts"].items()
        }
    
    # ═══════════════════════════════════════════════════════════════
    # ANALYTICS & INSIGHTS
    # ═══════════════════════════════════════════════════════════════
    
    def get_stats(self) -> Dict[str, Any]:
        """Get usage statistics"""
        total_commands = len(self.memory["command_history"])
        
        # Calculate success rate
        if total_commands > 0:
            successes = sum(1 for cmd in self.memory["command_history"] if cmd.get("success", True))
            success_rate = (successes / total_commands) * 100
        else:
            success_rate = 0
        
        # Get most active hours
        hour_activity = [0] * 24
        for cmd in self.memory["command_history"]:
            if "hour" in cmd:
                hour_activity[cmd["hour"]] += 1
        
        most_active_hour = hour_activity.index(max(hour_activity)) if max(hour_activity) > 0 else None
        
        return {
            "total_commands": total_commands,
            "success_rate": round(success_rate, 2),
            "total_preferences": len(self.memory["preferences"]),
            "shortcuts_learned": len(self.memory["learned_shortcuts"]),
            "most_active_hour": most_active_hour,
            "context_items": len(self.memory["context"])
        }
    
    def get_command_history(self, limit: int = 50) -> List[Dict]:
        """Get recent command history"""
        return self.memory["command_history"][-limit:]
    
    def search_history(self, query: str, limit: int = 20) -> List[Dict]:
        """Search command history"""
        query = query.lower()
        results = []
        
        for cmd in reversed(self.memory["command_history"]):
            if query in cmd["command"].lower() or query in cmd["response"].lower():
                results.append(cmd)
                if len(results) >= limit:
                    break
        
        return results
    
    # ═══════════════════════════════════════════════════════════════
    # PATTERN RECOGNITION
    # ═══════════════════════════════════════════════════════════════
    
    def detect_patterns(self) -> List[str]:
        """Detect patterns in user behavior"""
        patterns = []
        
        # Check for time-based patterns
        suggestion = self.suggest_command()
        if suggestion:
            patterns.append(f"You often use '{suggestion}' around this time")
        
        # Check for frequent command sequences
        recent = self.memory["command_history"][-10:]
        if len(recent) >= 3:
            last_three = " -> ".join([cmd["command"][:20] for cmd in recent[-3:]])
            patterns.append(f"Recent sequence: {last_three}")
        
        return patterns


# ═══════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def format_memory_stats(memory: SmartMemory) -> str:
    """Format memory statistics for display"""
    stats = memory.get_stats()
    freq_cmds = memory.get_frequent_commands(5)
    
    output = "📊 MEMORY STATISTICS\n"
    output += "═" * 50 + "\n\n"
    output += f"Total Commands: {stats['total_commands']}\n"
    output += f"Success Rate: {stats['success_rate']}%\n"
    output += f"Shortcuts Learned: {stats['shortcuts_learned']}\n"
    output += f"Preferences Stored: {stats['total_preferences']}\n"
    
    if stats['most_active_hour'] is not None:
        output += f"Most Active Hour: {stats['most_active_hour']}:00\n"
    
    output += "\n🔥 TOP 5 COMMANDS:\n"
    for i, cmd in enumerate(freq_cmds, 1):
        output += f"  {i}. {cmd['command'][:30]} (×{cmd['count']})\n"
    
    return output


# ═══════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("🧠 JARVIS SMART MEMORY SYSTEM - TEST")
    print("=" * 60)
    
    memory = SmartMemory("test_memory.json")
    
    # Test command recording
    print("\n📝 Recording test commands...")
    memory.record_command("open chrome", "Opening Chrome", True)
    memory.record_command("what time is it", "It's 3:45 PM", True)
    memory.record_command("open chrome", "Opening Chrome", True)
    memory.record_command("system info", "CPU: 45%...", True)
    
    # Test preferences
    print("\n⚙️ Setting preferences...")
    memory.set_preference("favorite_browser", "Chrome")
    memory.set_preference("voice_speed", 150)
    memory.set_preference("theme", "dark")
    
    # Test shortcuts
    print("\n🔗 Learning shortcuts...")
    memory.learn_shortcut("gc", "open chrome")
    memory.learn_shortcut("si", "system info")
    
    # Test context
    print("\n🎯 Setting context...")
    memory.set_context("last_search", "Python tutorials", ttl_minutes=30)
    
    # Display stats
    print("\n" + "=" * 60)
    print(format_memory_stats(memory))
    print("=" * 60)
    
    # Test retrieval
    print("\n🔍 Testing retrieval...")
    print(f"Favorite browser: {memory.get_preference('favorite_browser')}")
    print(f"Shortcut 'gc': {memory.get_shortcut('gc')}")
    print(f"Context 'last_search': {memory.get_context('last_search')}")
    
    print("\n✅ Memory system test complete!")