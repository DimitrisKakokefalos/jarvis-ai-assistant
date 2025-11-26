"""
Jarvis_notes.py
Smart Notes System with Notion Integration
Voice-to-note, smart tagging, search, and Notion sync
"""

import json
import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import re

try:
    from notion_client import Client
    NOTION_AVAILABLE = True
except ImportError:
    NOTION_AVAILABLE = False
    print("⚠️  Notion SDK not installed. Run: pip install notion-client")

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False


class NotionNotesManager:
    """
    Smart Notes System with Notion Integration
    Features:
    - Voice-to-note with AI enhancement
    - Automatic tagging and categorization
    - Search notes (local cache + Notion)
    - Quick note retrieval
    - Notion sync for cross-device access
    """
    
    def __init__(self, 
                 notion_token: Optional[str] = None,
                 notion_database_id: Optional[str] = None,
                 local_cache_file: str = "jarvis_notes.json"):
        """
        Initialize Notes Manager
        
        Args:
            notion_token: Notion API token (get from https://www.notion.so/my-integrations)
            notion_database_id: Your Notion database ID for notes
            local_cache_file: Local JSON file for offline notes and caching
        """
        self.local_cache_file = Path(local_cache_file)
        self.cache = self._load_cache()
        
        # Notion setup
        self.notion_token = notion_token or self._load_notion_config().get('token')
        self.database_id = notion_database_id or self._load_notion_config().get('database_id')
        
        if self.notion_token and NOTION_AVAILABLE:
            try:
                self.notion = Client(auth=self.notion_token)
                self.notion_enabled = True
                print("✓ Notion connected")
            except Exception as e:
                print(f"⚠️  Notion connection failed: {e}")
                self.notion_enabled = False
        else:
            self.notion = None
            self.notion_enabled = False
            if not NOTION_AVAILABLE:
                print("💡 Install Notion: pip install notion-client")
    
    def _load_cache(self) -> Dict:
        """Load local notes cache"""
        if self.local_cache_file.exists():
            try:
                with open(self.local_cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {"notes": [], "tags": {}, "last_sync": None}
        return {"notes": [], "tags": {}, "last_sync": None}
    
    def _save_cache(self):
        """Save local notes cache"""
        with open(self.local_cache_file, 'w', encoding='utf-8') as f:
            json.dump(self.cache, f, indent=2, ensure_ascii=False)
    
    def _load_notion_config(self) -> Dict:
        """Load Notion configuration from file"""
        config_file = Path("notion_config.json")
        if config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def save_notion_config(self, token: str, database_id: str):
        """Save Notion configuration for future use"""
        config = {
            "token": token,
            "database_id": database_id,
            "created": datetime.datetime.now().isoformat()
        }
        with open("notion_config.json", 'w') as f:
            json.dump(config, f, indent=2)
        
        # Reinitialize Notion client
        self.notion_token = token
        self.database_id = database_id
        if NOTION_AVAILABLE:
            try:
                self.notion = Client(auth=token)
                self.notion_enabled = True
                return True, "Notion configured successfully"
            except Exception as e:
                return False, f"Failed to connect: {e}"
        return False, "Notion SDK not installed"
    
    # ═══════════════════════════════════════════════════════════════
    # NOTE CREATION
    # ═══════════════════════════════════════════════════════════════
    
    def create_note(self, 
                   content: str, 
                   title: Optional[str] = None,
                   tags: Optional[List[str]] = None,
                   sync_to_notion: bool = True) -> Tuple[bool, str]:
        """
        Create a new note
        
        Args:
            content: Note content
            title: Optional title (auto-generated if not provided)
            tags: Optional list of tags
            sync_to_notion: Whether to sync to Notion
        
        Returns:
            (success, message)
        """
        # Generate title if not provided
        if not title:
            title = self._generate_title(content)
        
        # Auto-generate tags if not provided
        if not tags:
            tags = self._auto_tag(content)
        
        # Create note object
        note = {
            "id": self._generate_id(),
            "title": title,
            "content": content,
            "tags": tags,
            "created": datetime.datetime.now().isoformat(),
            "modified": datetime.datetime.now().isoformat(),
            "notion_id": None
        }
        
        # Save locally
        self.cache["notes"].append(note)
        
        # Update tags index
        for tag in tags:
            if tag not in self.cache["tags"]:
                self.cache["tags"][tag] = []
            self.cache["tags"][tag].append(note["id"])
        
        self._save_cache()
        
        # Sync to Notion if enabled
        if sync_to_notion and self.notion_enabled and self.database_id:
            success, notion_id = self._sync_to_notion(note)
            if success:
                note["notion_id"] = notion_id
                self._save_cache()
                return True, f"Note '{title}' created and synced to Notion"
        
        return True, f"Note '{title}' created locally"
    
    def _generate_title(self, content: str) -> str:
        """Generate a title from content"""
        # Use first sentence or first 50 chars
        first_sentence = content.split('.')[0].split('\n')[0]
        if len(first_sentence) > 50:
            return first_sentence[:47] + "..."
        return first_sentence
    
    def _generate_id(self) -> str:
        """Generate unique note ID"""
        timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S%f")
        return f"note_{timestamp}"
    
    def _auto_tag(self, content: str) -> List[str]:
        """Auto-generate tags using AI or keyword extraction"""
        tags = []
        
        # Use AI if available
        if OLLAMA_AVAILABLE:
            try:
                prompt = f"""Analyze this note and generate 2-4 relevant tags (single words or short phrases).
Return ONLY the tags as a comma-separated list, nothing else.

Note: {content[:500]}

Tags:"""
                
                response = ollama.generate(
                    model='llama3.2:3b',
                    prompt=prompt
                )
                
                # Parse tags
                tags_text = response['response'].strip()
                tags = [tag.strip() for tag in tags_text.split(',')]
                tags = [tag for tag in tags if tag and len(tag) < 20][:4]
                
            except Exception as e:
                print(f"AI tagging failed: {e}")
        
        # Fallback: keyword extraction
        if not tags:
            tags = self._extract_keywords(content)
        
        # Always add timestamp-based tags
        now = datetime.datetime.now()
        tags.append(now.strftime("%Y-%m"))  # e.g., "2024-11"
        
        return tags
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Simple keyword extraction (fallback method)"""
        # Common words to ignore
        stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 
                    'to', 'for', 'of', 'with', 'by', 'from', 'as', 'is', 'was',
                    'are', 'were', 'be', 'been', 'being', 'have', 'has', 'had',
                    'do', 'does', 'did', 'will', 'would', 'should', 'could', 'may',
                    'might', 'can', 'this', 'that', 'these', 'those', 'i', 'you',
                    'he', 'she', 'it', 'we', 'they', 'what', 'which', 'who', 'when',
                    'where', 'why', 'how'}
        
        # Extract words
        words = re.findall(r'\b[a-z]{4,}\b', text.lower())
        
        # Count frequency
        word_freq = {}
        for word in words:
            if word not in stopwords:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Get top 3 keywords
        keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:3]
        return [word for word, _ in keywords]
    
    # ═══════════════════════════════════════════════════════════════
    # NOTION SYNC
    # ═══════════════════════════════════════════════════════════════
    
    def _sync_to_notion(self, note: Dict) -> Tuple[bool, Optional[str]]:
        """Sync note to Notion"""
        if not self.notion_enabled or not self.database_id:
            return False, None
        
        try:
            # Create page in Notion
            new_page = self.notion.pages.create(
                parent={"database_id": self.database_id},
                properties={
                    "Name": {
                        "title": [
                            {
                                "text": {
                                    "content": note["title"]
                                }
                            }
                        ]
                    },
                    "Tags": {
                        "multi_select": [{"name": tag} for tag in note["tags"]]
                    },
                    "Created": {
                        "date": {
                            "start": note["created"]
                        }
                    }
                },
                children=[
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [
                                {
                                    "type": "text",
                                    "text": {
                                        "content": note["content"]
                                    }
                                }
                            ]
                        }
                    }
                ]
            )
            
            return True, new_page["id"]
            
        except Exception as e:
            print(f"Notion sync error: {e}")
            return False, None
    
    # ═══════════════════════════════════════════════════════════════
    # SEARCH & RETRIEVAL
    # ═══════════════════════════════════════════════════════════════
    
    def search_notes(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Search notes by content, title, or tags
        
        Args:
            query: Search query
            limit: Max results to return
        
        Returns:
            List of matching notes
        """
        query_lower = query.lower()
        results = []
        
        for note in self.cache["notes"]:
            score = 0
            
            # Check title
            if query_lower in note["title"].lower():
                score += 10
            
            # Check content
            if query_lower in note["content"].lower():
                score += 5
            
            # Check tags
            for tag in note["tags"]:
                if query_lower in tag.lower():
                    score += 7
            
            if score > 0:
                note_copy = note.copy()
                note_copy["relevance_score"] = score
                results.append(note_copy)
        
        # Sort by relevance
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        return results[:limit]
    
    def get_notes_by_tag(self, tag: str) -> List[Dict]:
        """Get all notes with a specific tag"""
        tag_lower = tag.lower()
        results = []
        
        for note in self.cache["notes"]:
            if any(tag_lower in t.lower() for t in note["tags"]):
                results.append(note)
        
        return results
    
    def get_recent_notes(self, limit: int = 10) -> List[Dict]:
        """Get most recent notes"""
        sorted_notes = sorted(
            self.cache["notes"],
            key=lambda x: x["modified"],
            reverse=True
        )
        return sorted_notes[:limit]
    
    def get_note_by_id(self, note_id: str) -> Optional[Dict]:
        """Get specific note by ID"""
        for note in self.cache["notes"]:
            if note["id"] == note_id:
                return note
        return None
    
    # ═══════════════════════════════════════════════════════════════
    # NOTE MANAGEMENT
    # ═══════════════════════════════════════════════════════════════
    
    def update_note(self, note_id: str, 
                   content: Optional[str] = None,
                   title: Optional[str] = None,
                   tags: Optional[List[str]] = None) -> Tuple[bool, str]:
        """Update an existing note"""
        note = self.get_note_by_id(note_id)
        
        if not note:
            return False, "Note not found"
        
        # Update fields
        if content:
            note["content"] = content
        if title:
            note["title"] = title
        if tags:
            note["tags"] = tags
        
        note["modified"] = datetime.datetime.now().isoformat()
        
        self._save_cache()
        return True, "Note updated"
    
    def delete_note(self, note_id: str) -> Tuple[bool, str]:
        """Delete a note"""
        note = self.get_note_by_id(note_id)
        
        if not note:
            return False, "Note not found"
        
        self.cache["notes"] = [n for n in self.cache["notes"] if n["id"] != note_id]
        self._save_cache()
        
        return True, f"Note '{note['title']}' deleted"
    
    def get_all_tags(self) -> List[str]:
        """Get all unique tags"""
        all_tags = set()
        for note in self.cache["notes"]:
            all_tags.update(note["tags"])
        return sorted(list(all_tags))
    
    def get_stats(self) -> Dict:
        """Get notes statistics"""
        return {
            "total_notes": len(self.cache["notes"]),
            "total_tags": len(self.get_all_tags()),
            "notion_enabled": self.notion_enabled,
            "last_sync": self.cache.get("last_sync"),
            "recent_notes": len([n for n in self.cache["notes"] 
                                if (datetime.datetime.now() - 
                                    datetime.datetime.fromisoformat(n["created"])).days <= 7])
        }


# ═══════════════════════════════════════════════════════════════
# VOICE INTEGRATION HELPERS
# ═══════════════════════════════════════════════════════════════

def parse_note_command(command: str) -> Tuple[str, Optional[str], Optional[List[str]]]:
    """
    Parse voice command for note creation
    
    Examples:
        "take a note buy groceries tomorrow"
        "note meeting with john about python project"
        "remember to call mom tagged family"
    
    Returns:
        (content, title, tags)
    """
    command_lower = command.lower()
    
    # Remove trigger phrases
    triggers = ['take a note', 'note', 'remember', 'write down', 'jot down']
    content = command
    for trigger in triggers:
        if command_lower.startswith(trigger):
            content = command[len(trigger):].strip()
            break
    
    # Extract title if specified (e.g., "titled: Project Ideas")
    title = None
    if 'titled:' in content.lower() or 'title:' in content.lower():
        parts = re.split(r'titled?:', content, flags=re.IGNORECASE)
        if len(parts) == 2:
            title = parts[1].strip()
            content = parts[0].strip()
    
    # Extract tags if specified (e.g., "tagged work, important")
    tags = None
    if 'tagged' in content.lower() or 'tags:' in content.lower():
        parts = re.split(r'tagged?:?', content, flags=re.IGNORECASE)
        if len(parts) == 2:
            tags_str = parts[1].strip()
            tags = [t.strip() for t in tags_str.split(',')]
            content = parts[0].strip()
    
    return content, title, tags


# ═══════════════════════════════════════════════════════════════
# EXAMPLE USAGE
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    # Initialize (works without Notion too!)
    notes = NotionNotesManager()
    
    # Create a note
    success, msg = notes.create_note(
        content="Remember to review the Python calendar integration code tomorrow",
        tags=["python", "todo"]
    )
    print(msg)
    
    # Search notes
    results = notes.search_notes("python")
    print(f"\nFound {len(results)} notes about Python")
    
    # Get stats
    stats = notes.get_stats()
    print(f"\nStats: {stats}")