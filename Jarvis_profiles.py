"""
jarvis_profiles.py
Automation Profiles for JARVIS
One-command workflows and automation sequences
"""

import json
from pathlib import Path
from typing import List, Dict, Optional, Callable, Any
import time
from datetime import datetime


class AutomationProfile:
    """Single automation profile with commands and settings"""
    
    def __init__(self, name: str, commands: List[str], description: str = "", 
                 delay_between_commands: float = 1.0, settings: Dict = None):
        self.name = name
        self.commands = commands
        self.description = description
        self.delay = delay_between_commands
        self.settings = settings or {}
        self.created = datetime.now().isoformat()
        self.last_used = None
        self.use_count = 0
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for storage"""
        return {
            "name": self.name,
            "commands": self.commands,
            "description": self.description,
            "delay": self.delay,
            "settings": self.settings,
            "created": self.created,
            "last_used": self.last_used,
            "use_count": self.use_count
        }
    
    @staticmethod
    def from_dict(data: Dict) -> 'AutomationProfile':
        """Load from dictionary"""
        profile = AutomationProfile(
            name=data["name"],
            commands=data["commands"],
            description=data.get("description", ""),
            delay_between_commands=data.get("delay", 1.0),
            settings=data.get("settings", {})
        )
        profile.created = data.get("created", datetime.now().isoformat())
        profile.last_used = data.get("last_used")
        profile.use_count = data.get("use_count", 0)
        return profile


class ProfileManager:
    """
    Manages automation profiles and workflows
    One command to execute multiple actions
    """
    
    def __init__(self, storage_file: str = "jarvis_profiles.json"):
        self.storage_file = Path(storage_file)
        self.profiles: Dict[str, AutomationProfile] = {}
        self.command_executor: Optional[Callable] = None
        
        # Load profiles
        self._load_profiles()
        
        # Initialize default profiles
        if not self.profiles:
            self._create_default_profiles()
    
    # ═══════════════════════════════════════════════════════════════
    # DATA PERSISTENCE
    # ═══════════════════════════════════════════════════════════════
    
    def _load_profiles(self):
        """Load profiles from file"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                for profile_data in data.get("profiles", []):
                    profile = AutomationProfile.from_dict(profile_data)
                    self.profiles[profile.name.lower()] = profile
                    
            except Exception as e:
                print(f"⚠️ Failed to load profiles: {e}")
    
    def _save_profiles(self):
        """Save profiles to file"""
        try:
            data = {
                "profiles": [p.to_dict() for p in self.profiles.values()],
                "updated": datetime.now().isoformat()
            }
            
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            print(f"⚠️ Failed to save profiles: {e}")
    
    # ═══════════════════════════════════════════════════════════════
    # DEFAULT PROFILES
    # ═══════════════════════════════════════════════════════════════
    
    def _create_default_profiles(self):
        """Create default automation profiles"""
        
        # Work Mode - Start your workday
        self.add_profile(
            name="work",
            commands=[
                "open vscode",
                "open chrome",
                "open discord",
                "open task manager"
            ],
            description="Start work environment: VS Code, Chrome, Discord, Task Manager"
        )
        
        # Focus Mode - Minimize distractions
        self.add_profile(
            name="focus",
            commands=[
                "mute",
                "open vscode"
            ],
            description="Focus mode: Mute sound, open VS Code",
            settings={"do_not_disturb": True}
        )
        
        # Gaming Mode - Prepare for gaming
        self.add_profile(
            name="gaming",
            commands=[
                "open task manager",
                "volume up",
                "volume up",
                "volume up"
            ],
            description="Gaming mode: Open task manager, increase volume"
        )
        
        # Study Mode - Learning environment
        self.add_profile(
            name="study",
            commands=[
                "open chrome",
                "open notepad",
                "volume down"
            ],
            description="Study mode: Browser, notepad, low volume"
        )
        
        # Presentation Mode - Prepare for presenting
        self.add_profile(
            name="presentation",
            commands=[
                "volume down",
                "volume down",
                "open task manager"
            ],
            description="Presentation mode: Lower volume, open task manager",
            settings={"do_not_disturb": True, "hide_notifications": True}
        )
        
        # Dev Setup - Full development environment
        self.add_profile(
            name="dev",
            commands=[
                "open vscode",
                "open chrome",
                "open task manager",
                "open downloads"
            ],
            description="Development setup: VS Code, Browser, Task Manager, Downloads"
        )
        
        # Cleanup - End of day cleanup
        self.add_profile(
            name="cleanup",
            commands=[
                "open downloads",
                "open desktop",
                "system info"
            ],
            description="Cleanup mode: Review downloads and desktop"
        )
        
        # Research Mode - For deep research
        self.add_profile(
            name="research",
            commands=[
                "open chrome",
                "open notepad",
                "open downloads"
            ],
            description="Research mode: Browser, notepad, downloads folder"
        )
        
        self._save_profiles()
    
    # ═══════════════════════════════════════════════════════════════
    # PROFILE MANAGEMENT
    # ═══════════════════════════════════════════════════════════════
    
    def add_profile(self, name: str, commands: List[str], description: str = "",
                   delay: float = 1.0, settings: Dict = None) -> AutomationProfile:
        """Add a new automation profile"""
        profile = AutomationProfile(name, commands, description, delay, settings)
        self.profiles[name.lower()] = profile
        self._save_profiles()
        return profile
    
    def get_profile(self, name: str) -> Optional[AutomationProfile]:
        """Get a profile by name"""
        return self.profiles.get(name.lower())
    
    def list_profiles(self) -> List[AutomationProfile]:
        """Get all profiles"""
        return list(self.profiles.values())
    
    def delete_profile(self, name: str) -> bool:
        """Delete a profile"""
        name_lower = name.lower()
        if name_lower in self.profiles:
            del self.profiles[name_lower]
            self._save_profiles()
            return True
        return False
    
    def update_profile(self, name: str, commands: List[str] = None, 
                      description: str = None, delay: float = None,
                      settings: Dict = None) -> bool:
        """Update an existing profile"""
        profile = self.get_profile(name)
        if not profile:
            return False
        
        if commands is not None:
            profile.commands = commands
        if description is not None:
            profile.description = description
        if delay is not None:
            profile.delay = delay
        if settings is not None:
            profile.settings = settings
        
        self._save_profiles()
        return True
    
    # ═══════════════════════════════════════════════════════════════
    # PROFILE EXECUTION
    # ═══════════════════════════════════════════════════════════════
    
    def set_command_executor(self, executor: Callable):
        """
        Set the function to execute commands
        Should accept (command: str) and return (response: str, success: bool)
        """
        self.command_executor = executor
    
    def execute_profile(self, name: str, callback: Optional[Callable] = None) -> tuple[bool, List[str], Optional[str]]:
        """
        Execute an automation profile
        Returns: (success, responses, error)
        """
        profile = self.get_profile(name)
        
        if not profile:
            return False, [], f"Profile '{name}' not found"
        
        if not self.command_executor:
            return False, [], "No command executor set"
        
        responses = []
        
        try:
            # Update usage stats
            profile.use_count += 1
            profile.last_used = datetime.now().isoformat()
            self._save_profiles()
            
            # Execute each command
            for i, command in enumerate(profile.commands):
                # Call callback for progress
                if callback:
                    callback(f"Executing: {command}", i + 1, len(profile.commands))
                
                # Execute command
                try:
                    response, success = self.command_executor(command)
                    responses.append(f"✓ {command}: {response}")
                except Exception as e:
                    responses.append(f"✗ {command}: {str(e)}")
                
                # Delay between commands (except last one)
                if i < len(profile.commands) - 1:
                    time.sleep(profile.delay)
            
            return True, responses, None
            
        except Exception as e:
            return False, responses, f"Profile execution failed: {e}"
    
    # ═══════════════════════════════════════════════════════════════
    # UTILITY FUNCTIONS
    # ═══════════════════════════════════════════════════════════════
    
    def format_profile_list(self) -> str:
        """Format profile list for display"""
        if not self.profiles:
            return "📋 No profiles available"
        
        output = "📋 AUTOMATION PROFILES\n"
        output += "═" * 60 + "\n\n"
        
        # Sort by use count (most used first)
        sorted_profiles = sorted(
            self.profiles.values(),
            key=lambda p: p.use_count,
            reverse=True
        )
        
        for profile in sorted_profiles:
            output += f"🔹 {profile.name.upper()}\n"
            output += f"   {profile.description}\n"
            output += f"   Commands: {len(profile.commands)}"
            
            if profile.use_count > 0:
                output += f" | Used: {profile.use_count} times"
            
            output += "\n\n"
        
        return output
    
    def format_profile_details(self, name: str) -> str:
        """Format detailed profile information"""
        profile = self.get_profile(name)
        
        if not profile:
            return f"❌ Profile '{name}' not found"
        
        output = f"📋 PROFILE: {profile.name.upper()}\n"
        output += "═" * 60 + "\n\n"
        output += f"Description: {profile.description}\n"
        output += f"Commands: {len(profile.commands)}\n"
        output += f"Delay: {profile.delay}s between commands\n"
        output += f"Used: {profile.use_count} times\n"
        
        if profile.last_used:
            last_used_dt = datetime.fromisoformat(profile.last_used)
            output += f"Last used: {last_used_dt.strftime('%Y-%m-%d %H:%M')}\n"
        
        output += "\n📝 Command Sequence:\n"
        for i, cmd in enumerate(profile.commands, 1):
            output += f"  {i}. {cmd}\n"
        
        if profile.settings:
            output += "\n⚙️ Settings:\n"
            for key, value in profile.settings.items():
                output += f"  • {key}: {value}\n"
        
        return output
    
    def get_popular_profiles(self, limit: int = 5) -> List[AutomationProfile]:
        """Get most used profiles"""
        sorted_profiles = sorted(
            self.profiles.values(),
            key=lambda p: p.use_count,
            reverse=True
        )
        return sorted_profiles[:limit]
    
    def search_profiles(self, query: str) -> List[AutomationProfile]:
        """Search profiles by name or description"""
        query = query.lower()
        results = []
        
        for profile in self.profiles.values():
            if (query in profile.name.lower() or 
                query in profile.description.lower() or
                any(query in cmd.lower() for cmd in profile.commands)):
                results.append(profile)
        
        return results
    
    # ═══════════════════════════════════════════════════════════════
    # QUICK ACTIONS
    # ═══════════════════════════════════════════════════════════════
    
    def create_quick_profile(self, name: str, *commands: str) -> AutomationProfile:
        """Quick profile creation with variable args"""
        return self.add_profile(
            name=name,
            commands=list(commands),
            description=f"Quick profile: {', '.join(commands[:3])}"
        )
    
    def clone_profile(self, source_name: str, new_name: str) -> Optional[AutomationProfile]:
        """Clone an existing profile with a new name"""
        source = self.get_profile(source_name)
        if not source:
            return None
        
        return self.add_profile(
            name=new_name,
            commands=source.commands.copy(),
            description=f"Cloned from {source_name}: {source.description}",
            delay=source.delay,
            settings=source.settings.copy()
        )


# ═══════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("🤖 JARVIS AUTOMATION PROFILES - TEST")
    print("=" * 60)
    
    # Mock command executor for testing
    def mock_executor(command: str) -> tuple[str, bool]:
        return f"Executed: {command}", True
    
    manager = ProfileManager("test_profiles.json")
    manager.set_command_executor(mock_executor)
    
    # Display all profiles
    print("\n" + manager.format_profile_list())
    
    # Show specific profile details
    print(manager.format_profile_details("work"))
    
    # Test profile execution
    print("\n" + "=" * 60)
    print("🚀 Testing Profile Execution: WORK MODE")
    print("=" * 60)
    
    def progress_callback(message: str, current: int, total: int):
        print(f"[{current}/{total}] {message}")
    
    success, responses, error = manager.execute_profile("work", progress_callback)
    
    if success:
        print("\n✅ Profile executed successfully!")
        for response in responses:
            print(f"  {response}")
    else:
        print(f"\n❌ Profile execution failed: {error}")
    
    # Show popular profiles
    print("\n" + "=" * 60)
    print("🔥 MOST USED PROFILES:")
    print("=" * 60)
    for profile in manager.get_popular_profiles(3):
        print(f"  • {profile.name}: {profile.use_count} times")
    
    print("\n✅ Profile manager test complete!")