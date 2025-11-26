"""
Jarvis_ai_memory.py
Advanced AI Memory System with Semantic Search
Remembers conversations and provides context-aware responses
"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    EMBEDDINGS_AVAILABLE = False
    print("⚠️  sentence-transformers not installed. Run: pip install sentence-transformers")


class ConversationalMemory:
    """
    Advanced memory system that remembers conversations and provides context
    Uses semantic search to find relevant past interactions
    """
    
    def __init__(self, storage_file: str = "jarvis_ai_memory.json"):
        self.storage_file = Path(storage_file)
        self.conversations: List[Dict] = []
        self.embeddings: List[np.ndarray] = []
        
        # Initialize embedding model (lightweight, runs on CPU)
        if EMBEDDINGS_AVAILABLE:
            print("🧠 Loading AI memory model...")
            self.embedder = SentenceTransformer('all-MiniLM-L6-v2')  # 80MB, fast
            self.embedding_dim = 384
            print("✓ AI memory model loaded")
        else:
            self.embedder = None
            self.embedding_dim = 0
        
        # Load existing memory
        self._load_memory()
        
        # Current conversation context
        self.current_context: List[Dict] = []
        self.max_context_length = 10
    
    def _load_memory(self):
        """Load conversation history from disk"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.conversations = data.get('conversations', [])
                    
                    # Rebuild embeddings
                    if EMBEDDINGS_AVAILABLE and self.conversations:
                        print("📚 Rebuilding memory embeddings...")
                        queries = [c['user_query'] for c in self.conversations]
                        self.embeddings = self.embedder.encode(queries, show_progress_bar=False)
                        print(f"✓ Loaded {len(self.conversations)} past conversations")
            except Exception as e:
                print(f"⚠️  Could not load AI memory: {e}")
                self.conversations = []
                self.embeddings = []
    
    def _save_memory(self):
        """Save conversation history to disk"""
        try:
            from datetime import datetime
            # Don't save embeddings (too large), we'll rebuild on load
            data = {
                'conversations': self.conversations,
                'last_updated': datetime.now().isoformat()
            }
            with open(str(self.storage_file), 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️  Could not save AI memory: {e}")
    
    def add_conversation(self, user_query: str, assistant_response: str, metadata: Optional[Dict] = None):
        """
        Store a conversation turn with semantic embedding
        
        Args:
            user_query: What the user said
            assistant_response: How JARVIS responded
            metadata: Optional metadata (intent, entities, etc.)
        """
        conversation = {
            'timestamp': datetime.now().isoformat(),
            'user_query': user_query,
            'assistant_response': assistant_response,
            'metadata': metadata or {}
        }
        
        self.conversations.append(conversation)
        
        # Add to current context
        self.current_context.append({
            'role': 'user',
            'content': user_query
        })
        self.current_context.append({
            'role': 'assistant',
            'content': assistant_response
        })
        
        # Keep context limited
        if len(self.current_context) > self.max_context_length * 2:
            self.current_context = self.current_context[-(self.max_context_length * 2):]
        
        # Create embedding for semantic search
        if EMBEDDINGS_AVAILABLE:
            embedding = self.embedder.encode(user_query, show_progress_bar=False)
            if isinstance(self.embeddings, list):
                self.embeddings.append(embedding)
            else:
                self.embeddings = np.vstack([self.embeddings, embedding])
        
        # Save periodically (every 10 conversations)
        if len(self.conversations) % 10 == 0:
            self._save_memory()
    
    def find_similar_conversations(self, query: str, top_k: int = 3) -> List[Dict]:
        """
        Find similar past conversations using semantic search
        
        Args:
            query: Current user query
            top_k: Number of similar conversations to return
            
        Returns:
            List of similar conversations with similarity scores
        """
        if not EMBEDDINGS_AVAILABLE or len(self.conversations) == 0:
            return []
        
        try:
            # Encode the query
            query_embedding = self.embedder.encode(query, show_progress_bar=False)
            
            # Compute cosine similarity with all past conversations
            if isinstance(self.embeddings, list):
                embeddings_array = np.array(self.embeddings)
            else:
                embeddings_array = self.embeddings
            
            similarities = np.dot(embeddings_array, query_embedding) / (
                np.linalg.norm(embeddings_array, axis=1) * np.linalg.norm(query_embedding)
            )
            
            # Get top-k most similar
            top_indices = np.argsort(similarities)[-top_k:][::-1]
            
            results = []
            for idx in top_indices:
                if similarities[idx] > 0.3:  # Similarity threshold
                    results.append({
                        'conversation': self.conversations[idx],
                        'similarity': float(similarities[idx])
                    })
            
            return results
        
        except Exception as e:
            print(f"⚠️  Similarity search failed: {e}")
            return []
    
    def get_context_for_llm(self, include_similar: bool = True, current_query: str = "") -> List[Dict]:
        """
        Get conversation context formatted for LLM
        
        Args:
            include_similar: Include semantically similar past conversations
            current_query: Current user query for finding similar conversations
            
        Returns:
            List of message dicts for LLM context
        """
        context = []
        
        # Add similar past conversations if requested
        if include_similar and current_query and EMBEDDINGS_AVAILABLE:
            similar = self.find_similar_conversations(current_query, top_k=2)
            
            if similar:
                context.append({
                    'role': 'system',
                    'content': 'Relevant past conversations:\n' + '\n'.join([
                        f"User: {s['conversation']['user_query']}\nAssistant: {s['conversation']['assistant_response']}"
                        for s in similar
                    ])
                })
        
        # Add current conversation context
        context.extend(self.current_context)
        
        return context
    
    def clear_context(self):
        """Clear current conversation context (start fresh conversation)"""
        self.current_context = []
    
    def get_last_user_query(self) -> Optional[str]:
        """Get the last thing the user said"""
        for msg in reversed(self.current_context):
            if msg['role'] == 'user':
                return msg['content']
        return None
    
    def get_last_assistant_response(self) -> Optional[str]:
        """Get JARVIS's last response"""
        for msg in reversed(self.current_context):
            if msg['role'] == 'assistant':
                return msg['content']
        return None
    
    def detect_reference(self, query: str) -> Optional[Tuple[str, str]]:
        """
        Detect if query references previous conversation
        
        Args:
            query: User's current query
            
        Returns:
            Tuple of (reference_type, referenced_content) if detected, None otherwise
        """
        query_lower = query.lower()
        
        # Reference to previous action
        if any(phrase in query_lower for phrase in ['do that again', 'repeat that', 'same thing', 'do it again']):
            last_query = self.get_last_user_query()
            if last_query:
                return ('repeat_action', last_query)
        
        # Reference to previous response
        if any(phrase in query_lower for phrase in ['what did you say', 'repeat what you said', 'what was that']):
            last_response = self.get_last_assistant_response()
            if last_response:
                return ('repeat_response', last_response)
        
        # Pronoun references
        if any(phrase in query_lower for phrase in ['do it', 'open it', 'close it', 'that one']):
            # Find what "it" refers to from context
            for msg in reversed(self.current_context[-6:]):  # Check last 3 exchanges
                if msg['role'] == 'user':
                    return ('pronoun_reference', msg['content'])
        
        return None
    
    def get_statistics(self) -> Dict:
        """Get memory statistics"""
        return {
            'total_conversations': len(self.conversations),
            'current_context_length': len(self.current_context) // 2,
            'embeddings_available': EMBEDDINGS_AVAILABLE,
            'memory_size_mb': len(str(self.conversations).encode('utf-8')) / (1024 * 1024) if self.conversations else 0
        }
    
    def __del__(self):
        """Save memory when object is destroyed"""
        self._save_memory()


# ═══════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 70)
    print("🧠 JARVIS AI MEMORY SYSTEM - TEST")
    print("=" * 70)
    
    # Initialize memory
    memory = ConversationalMemory("test_ai_memory.json")
    
    # Test 1: Add conversations
    print("\n📝 Test 1: Adding conversations...")
    memory.add_conversation(
        "open chrome",
        "Opening Chrome browser",
        {'intent': 'open_app', 'app': 'chrome'}
    )
    memory.add_conversation(
        "what's the weather",
        "The weather is sunny, 22°C",
        {'intent': 'weather'}
    )
    memory.add_conversation(
        "launch chrome browser",
        "Opening Chrome",
        {'intent': 'open_app', 'app': 'chrome'}
    )
    print("✓ Added 3 conversations")
    
    # Test 2: Semantic search
    print("\n🔍 Test 2: Semantic search...")
    if EMBEDDINGS_AVAILABLE:
        similar = memory.find_similar_conversations("start chrome")
        print(f"Found {len(similar)} similar conversations for 'start chrome':")
        for s in similar:
            print(f"  - Similarity: {s['similarity']:.2f}")
            print(f"    Query: {s['conversation']['user_query']}")
            print(f"    Response: {s['conversation']['assistant_response']}")
    else:
        print("⚠️  Embeddings not available, skipping semantic search test")
    
    # Test 3: Context tracking
    print("\n💬 Test 3: Context tracking...")
    memory.add_conversation("open discord", "Opening Discord")
    memory.add_conversation("do that again", "Opening Discord again")
    
    reference = memory.detect_reference("do that again")
    if reference:
        ref_type, ref_content = reference
        print(f"✓ Detected reference: {ref_type}")
        print(f"  Referenced: {ref_content}")
    
    # Test 4: Statistics
    print("\n📊 Test 4: Memory statistics...")
    stats = memory.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n" + "=" * 70)
    print("✅ AI MEMORY SYSTEM TEST COMPLETE")
    print("=" * 70)