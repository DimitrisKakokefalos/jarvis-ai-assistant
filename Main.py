"""
Main.py
JARVIS Assistant - Main Entry Point
Connects the core logic with the GUI
"""

import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

# Import using actual filename (Jarvis_core with capital J)
from Jarvis_core import JarvisCore
from Jarvis_Gui import JarvisGUI


def main():
    """
    Main entry point for JARVIS Assistant
    Creates core and GUI, then starts the application
    """
    print("=" * 60)
    print("🤖 JARVIS ASSISTANT - MODERN VERSION")
    print("=" * 60)
    print("\nInitializing system...")
    
    # Create core (business logic)
    print("✓ Loading core systems...")
    core = JarvisCore()
    
    # Create GUI (user interface)
    print("✓ Building interface...")
    gui = JarvisGUI(core)
    
    # Display startup info
    print("\n" + "=" * 60)
    print("SYSTEM STATUS")
    print("=" * 60)
    print(f"User: {core.username}")
    print(f"Home: {core.home_dir}")
    print(f"TTS: {'✓ Enabled' if core.tts_available else '✗ Disabled'}")
    
    try:
        from Jarvis_core import OLLAMA_AVAILABLE
        print(f"AI: {'✓ Ollama Ready' if OLLAMA_AVAILABLE else '✗ Ollama Not Found'}")
    except:
        print("AI: ✗ Not Available")
    
    print("\n" + "=" * 60)
    print("✓ JARVIS is ready!")
    print("=" * 60)
    print("\nStarting GUI...\n")
    
    # Start the application
    try:
        gui.run()
    except KeyboardInterrupt:
        print("\n\n🛑 JARVIS shutting down...")
        gui.close()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure all dependencies are installed:")
        print("pip install customtkinter pyttsx3 speechrecognition pyautogui psutil")
        input("\nPress Enter to exit...")


if __name__ == "__main__":
    main()