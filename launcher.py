"""
launcher.py
JARVIS Desktop Launcher with pywebview
Combines Flask backend with native window
"""

import webview
import threading
import time
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app import run_flask, core


class JarvisDesktopApp:
    """
    Desktop application wrapper for JARVIS
    Combines Flask backend with pywebview frontend
    """
    
    def __init__(self):
        self.flask_thread = None
        self.window = None
        
    def start_flask(self):
        """Start Flask server in background thread"""
        print("Starting Flask backend...")
        run_flask(host='127.0.0.1', port=5000, debug=False)
    
    def create_window(self):
        """Create and configure the desktop window"""
        
        # Window configuration - Fixed size for JARVIS CMD
        window_config = {
            'title': 'JARVIS CMD',
            'url': 'http://127.0.0.1:5000',
            'width': 1100,
            'height': 700,
            'resizable': False,  # Lock the size - this is enough!
            'frameless': False,
            'background_color': '#f9fafb',
            'text_select': False
        }
        
        # Create window
        self.window = webview.create_window(**window_config)
        
        return self.window
    
    def run(self):
        """Start the application"""
        print("=" * 60)
        print("🤖 JARVIS ASSISTANT - DESKTOP VERSION")
        print("=" * 60)
        print("\nInitializing...")
        
        # Display system info
        print(f"\nUser: {core.username}")
        print(f"Home: {core.home_dir}")
        print(f"TTS: {'✓ Enabled' if core.tts_available else '✗ Disabled'}")
        
        try:
            from Jarvis_core import OLLAMA_AVAILABLE
            print(f"AI: {'✓ Ollama Ready' if OLLAMA_AVAILABLE else '✗ Ollama Not Found'}")
        except:
            print("AI: ✗ Not Available")
        
        print("\n" + "=" * 60)
        
        # Start Flask in background
        self.flask_thread = threading.Thread(target=self.start_flask, daemon=True)
        self.flask_thread.start()
        
        # Wait for Flask to start
        print("Waiting for backend to start...")
        time.sleep(2)
        
        print("✓ Backend ready!")
        print("Opening window...")
        print("=" * 60 + "\n")
        
        # Create and show window
        window = self.create_window()
        
        # Start the GUI (blocking)
        webview.start(debug=False)
        
        print("\n🛑 JARVIS shutting down...")


# ═══════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════

def main():
    """Main entry point"""
    try:
        app = JarvisDesktopApp()
        app.run()
    except KeyboardInterrupt:
        print("\n\n🛑 Interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure all dependencies are installed:")
        print("pip install flask flask-cors pywebview")
        input("\nPress Enter to exit...")


if __name__ == '__main__':
    main()