"""
jarvis_gui.py
Modern GUI for JARVIS Assistant - Web-inspired design
Pure UI layer - delegates all logic to jarvis_core
"""

import customtkinter as ctk
import threading
import queue
import datetime
from tkinter import scrolledtext


class JarvisGUI:
    """
    Modern GUI for JARVIS - handles all visual elements
    No business logic - just UI and event handling
    """
    
    def __init__(self, core):
        """
        Initialize GUI with reference to core
        Args:
            core: JarvisCore instance for handling commands
        """
        self.core = core
        
        # Create main window
        self.window = ctk.CTk()
        self.window.title("JARVIS Assistant")
        self.window.geometry("450x800")
        
        # ═══════════════════════════════════════════════════════════
        # COLOR SCHEME - Web-inspired design
        # ═══════════════════════════════════════════════════════════
        self.colors = {
            'bg_dark': "#111827",        # Main background (Gray 900)
            'bg_light': "#1f2937",       # Header/Footer (Gray 800)
            'primary': "#2563eb",        # Blue for user messages
            'success': "#10b981",        # Green for JARVIS
            'warning': "#f59e0b",        # Yellow for system
            'error': "#ef4444",          # Red for errors
            'text_primary': "#f3f4f6",   # Main text
            'text_secondary': "#9ca3af", # Timestamps
            'button_bg': "#374151",      # Button background
            'button_hover': "#4b5563"    # Button hover
        }
        
        self.window.configure(fg_color=self.colors['bg_dark'])
        
        # Command queue for thread-safe communication
        self.command_queue = queue.Queue()
        
        # Status flags
        self.is_listening = False
        
        # Setup GUI
        self.setup_gui()
        
        # Start command processor
        self.start_command_processor()
        
    # ═══════════════════════════════════════════════════════════════
    # GUI SETUP
    # ═══════════════════════════════════════════════════════════════
    
    def setup_gui(self):
        """Setup all GUI components"""
        self.setup_header()
        self.setup_chat_area()
        self.setup_footer()
        self.show_welcome_message()
    
    def setup_header(self):
        """Create header with title and status"""
        header_frame = ctk.CTkFrame(
            self.window,
            fg_color=self.colors['bg_light'],
            corner_radius=0,
            height=70
        )
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)
        
        # Content container
        content = ctk.CTkFrame(header_frame, fg_color="transparent")
        content.pack(fill="both", padx=20, pady=15)
        
        # Title
        title = ctk.CTkLabel(
            content,
            text="JARVIS",
            font=("Orbitron", 24, "bold"),
            text_color=self.colors['text_primary']
        )
        title.pack(side="left")
        
        # Status
        status_frame = ctk.CTkFrame(content, fg_color="transparent")
        status_frame.pack(side="right")
        
        self.status_dot = ctk.CTkLabel(
            status_frame,
            text="●",
            font=("Arial", 16),
            text_color=self.colors['success']
        )
        self.status_dot.pack(side="left", padx=(0, 8))
        
        self.status_text = ctk.CTkLabel(
            status_frame,
            text="Connected",
            font=("Arial", 12),
            text_color=self.colors['text_secondary']
        )
        self.status_text.pack(side="left")
    
    def setup_chat_area(self):
        """Create main chat display area"""
        chat_frame = ctk.CTkFrame(
            self.window,
            fg_color=self.colors['bg_dark'],
            corner_radius=0
        )
        chat_frame.pack(fill="both", expand=True)
        
        # Chat display
        self.chat_display = scrolledtext.ScrolledText(
            chat_frame,
            wrap="word",
            width=50,
            height=25,
            bg=self.colors['bg_dark'],
            fg=self.colors['text_primary'],
            font=("Consolas", 10),
            insertbackground=self.colors['primary'],
            selectbackground=self.colors['primary'],
            selectforeground="white",
            relief="flat",
            borderwidth=0,
            padx=20,
            pady=20
        )
        self.chat_display.pack(fill="both", expand=True)
        
        # Configure text tags for different message types
        self.chat_display.tag_config("timestamp", foreground=self.colors['text_secondary'])
        self.chat_display.tag_config("jarvis", foreground=self.colors['success'])
        self.chat_display.tag_config("user", foreground=self.colors['primary'])
        self.chat_display.tag_config("system", foreground=self.colors['warning'])
        self.chat_display.tag_config("error", foreground=self.colors['error'])
    
    def setup_footer(self):
        """Create footer with buttons and input"""
        footer = ctk.CTkFrame(
            self.window,
            fg_color=self.colors['bg_light'],
            corner_radius=0
        )
        footer.pack(fill="x")
        
        # Quick buttons
        self.setup_quick_buttons(footer)
        
        # Input area
        self.setup_input_area(footer)
    
    def setup_quick_buttons(self, parent):
        """Create quick action buttons"""
        button_container = ctk.CTkFrame(parent, fg_color="transparent")
        button_container.pack(fill="x", padx=20, pady=(15, 10))
        
        buttons = [
            ("📁", "Files", "open files"),
            ("📥", "Downloads", "open downloads"),
            ("🖥️", "Task Mgr", "open task manager"),
            ("💬", "Discord", "open discord"),
            ("🌐", "Chrome", "open chrome"),
            ("💻", "VS Code", "open vscode"),
            ("ℹ️", "System", "system info"),
        ]
        
        for emoji, text, command in buttons:
            btn = ctk.CTkButton(
                button_container,
                text=f"{emoji} {text}",
                width=90,
                height=36,
                corner_radius=18,
                fg_color=self.colors['button_bg'],
                hover_color=self.colors['button_hover'],
                text_color=self.colors['text_primary'],
                font=("Arial", 11),
                command=lambda cmd=command: self.execute_command(cmd)
            )
            btn.pack(side="left", padx=4)
    
    def setup_input_area(self, parent):
        """Create input field with mic and send buttons"""
        input_container = ctk.CTkFrame(parent, fg_color="transparent")
        input_container.pack(fill="x", padx=20, pady=(0, 20))
        
        # Input frame
        input_frame = ctk.CTkFrame(input_container, fg_color="transparent")
        input_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        # Text input
        self.text_input = ctk.CTkEntry(
            input_frame,
            placeholder_text="Type a command...",
            height=48,
            corner_radius=24,
            border_width=1,
            border_color="#374151",
            fg_color=self.colors['bg_light'],
            text_color=self.colors['text_primary']
        )
        self.text_input.pack(side="left", fill="x", expand=True)
        self.text_input.bind("<Return>", self.send_text_command)
        
        # Mic button (overlaid on input)
        self.mic_btn = ctk.CTkButton(
            input_frame,
            text="🎤",
            width=40,
            height=40,
            corner_radius=20,
            fg_color="transparent",
            hover_color="#374151",
            text_color=self.colors['text_secondary'],
            command=self.listen_voice
        )
        self.mic_btn.place(in_=self.text_input, relx=0.95, rely=0.5, anchor="center")
        
        # Send button
        self.send_btn = ctk.CTkButton(
            input_container,
            text="↑",
            width=48,
            height=48,
            corner_radius=24,
            fg_color=self.colors['primary'],
            hover_color="#1d4ed8",
            font=("Arial", 20, "bold"),
            command=self.send_text_command
        )
        self.send_btn.pack(side="right")
    
    # ═══════════════════════════════════════════════════════════════
    # MESSAGE DISPLAY
    # ═══════════════════════════════════════════════════════════════
    
    def show_welcome_message(self):
        """Display welcome message"""
        welcome = f"""
╔═══════════════════════════════════════╗
║     JARVIS ASSISTANT v2.0 - READY    ║
╚═══════════════════════════════════════╝

Welcome, {self.core.username}!

Type a command or click a quick action button.
Use 🎤 for voice commands.

Available commands:
• "open [app/folder]"  • "what time is it"
• "system info"        • "take screenshot"
• "search [query]"     • "and more..."

Ready for your commands! 🚀
"""
        self.chat_display.insert("end", welcome, "jarvis")
        self.chat_display.see("end")
    
    def add_message(self, message, sender="User"):
        """
        Add message to chat display
        Args:
            message: Message text
            sender: "User", "JARVIS", "System", or "Error"
        """
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        
        # Insert timestamp
        self.chat_display.insert("end", f"\n[{timestamp}] ", "timestamp")
        
        # Insert message with appropriate styling
        if sender == "JARVIS":
            self.chat_display.insert("end", "JARVIS: ", "jarvis")
            self.chat_display.insert("end", message, "jarvis")
        elif sender == "System":
            self.chat_display.insert("end", "System: ", "system")
            self.chat_display.insert("end", message, "system")
        elif sender == "Error":
            self.chat_display.insert("end", "Error: ", "error")
            self.chat_display.insert("end", message, "error")
        else:  # User
            self.chat_display.insert("end", "USER: ", "user")
            self.chat_display.insert("end", message, "user")
        
        self.chat_display.see("end")
    
    # ═══════════════════════════════════════════════════════════════
    # STATUS UPDATES
    # ═══════════════════════════════════════════════════════════════
    
    def set_status(self, text, color=None):
        """
        Update status indicator
        Args:
            text: Status text (e.g., "Listening...", "Connected")
            color: Color for status dot (uses self.colors keys)
        """
        self.status_text.configure(text=text)
        if color:
            self.status_dot.configure(text_color=self.colors.get(color, self.colors['success']))
    
    # ═══════════════════════════════════════════════════════════════
    # USER INPUT HANDLERS
    # ═══════════════════════════════════════════════════════════════
    
    def send_text_command(self, event=None):
        """Handle text input submission"""
        text = self.text_input.get().strip()
        if text:
            self.add_message(text, "User")
            self.text_input.delete(0, "end")
            self.command_queue.put(text)
    
    def execute_command(self, command):
        """Execute command from quick buttons"""
        self.command_queue.put(command)
    
    def listen_voice(self):
        """Handle voice input"""
        if self.is_listening:
            return
        
        self.is_listening = True
        self.set_status("Listening...", "warning")
        self.mic_btn.configure(state="disabled")
        
        def listen_thread():
            success, text, error = self.core.listen()
            
            # Update UI in main thread
            self.window.after(0, lambda: self._handle_voice_result(success, text, error))
        
        threading.Thread(target=listen_thread, daemon=True).start()
    
    def _handle_voice_result(self, success, text, error):
        """Handle voice recognition result (called in main thread)"""
        self.is_listening = False
        self.set_status("Connected", "success")
        self.mic_btn.configure(state="normal")
        
        if success:
            self.add_message(text, "User")
            self.command_queue.put(text)
        else:
            self.add_message(error or "Voice recognition failed", "System")
    
    # ═══════════════════════════════════════════════════════════════
    # COMMAND PROCESSING
    # ═══════════════════════════════════════════════════════════════
    
    def start_command_processor(self):
        """Start background thread to process commands"""
        def process_loop():
            while True:
                try:
                    command = self.command_queue.get(timeout=1)
                    self._process_command(command)
                except queue.Empty:
                    continue
                except Exception as e:
                    self.window.after(0, lambda: self.add_message(
                        f"Processing error: {e}", "Error"
                    ))
        
        threading.Thread(target=process_loop, daemon=True).start()
    
    def _process_command(self, command):
        """
        Process command using core and update UI
        Runs in background thread
        """
        try:
            # Get response from core
            response, should_speak = self.core.handle_command(command)
            
            # Update UI in main thread
            self.window.after(0, lambda: self.add_message(response, "JARVIS"))
            
            # Speak response if appropriate
            if should_speak and self.core.tts_available:
                threading.Thread(
                    target=lambda: self.core.speak(response),
                    daemon=True
                ).start()
                
        except Exception as e:
            self.window.after(0, lambda: self.add_message(
                f"Command error: {e}", "Error"
            ))
    
    # ═══════════════════════════════════════════════════════════════
    # CUSTOMIZATION HELPERS
    # ═══════════════════════════════════════════════════════════════
    
    def set_color_scheme(self, colors):
        """
        Update color scheme
        Args:
            colors: Dict with color keys (bg_dark, primary, success, etc.)
        """
        self.colors.update(colors)
        # Re-apply colors to existing elements
        self.window.configure(fg_color=self.colors['bg_dark'])
        # Update other elements as needed
    
    def add_quick_button(self, emoji, text, command):
        """
        Add a custom quick button
        Args:
            emoji: Button emoji
            text: Button text
            command: Command to execute
        """
        # Implementation would add button to quick buttons area
        pass
    
    # ═══════════════════════════════════════════════════════════════
    # WINDOW CONTROL
    # ═══════════════════════════════════════════════════════════════
    
    def run(self):
        """Start the GUI main loop"""
        self.window.mainloop()
    
    def close(self):
        """Close the window"""
        self.window.destroy()


# ═══════════════════════════════════════════════════════════════════
# STANDALONE TEST (for GUI development)
# ═══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("⚠️  Running GUI in standalone mode (no core)")
    print("Import and use main.py for full functionality")
    
    # Create mock core for testing GUI
    class MockCore:
        def __init__(self):
            self.username = "Developer"
            self.tts_available = False
        
        def handle_command(self, command):
            return f"Mock response to: {command}", False
        
        def listen(self):
            return False, None, "No mic in test mode"
        
        def speak(self, text):
            pass
    
    mock = MockCore()
    gui = JarvisGUI(mock)
    gui.run()