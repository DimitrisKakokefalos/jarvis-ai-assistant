"""
app.py
Flask Backend for JARVIS Assistant
Provides REST API for frontend communication
"""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import threading
import queue
import time
from Jarvis_core import JarvisCore

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for pywebview

# Initialize JARVIS Core
core = JarvisCore()

# Queue for async operations
command_queue = queue.Queue()
status_queue = queue.Queue()

# Global state
current_status = {
    'text': 'Connected',
    'color': 'success',
    'is_listening': False
}


# ═══════════════════════════════════════════════════════════════
# ROUTES - Main Pages
# ═══════════════════════════════════════════════════════════════

@app.route('/')
def index():
    """Serve the main UI"""
    return render_template('index.html', username=core.username)


# ═══════════════════════════════════════════════════════════════
# API ENDPOINTS - Command Processing
# ═══════════════════════════════════════════════════════════════

@app.route('/api/command', methods=['POST'])
def handle_command():
    """
    Process a text command
    """
    try:
        data = request.json
        command = data.get('command', '').strip()
        
        if not command:
            return jsonify({
                'error': 'No command provided',
                'success': False
            }), 400
        
        # Process command using core
        print(f"\n🔍 Processing command: {command}")  # DEBUG
        response, should_speak = core.handle_command(command)
        print(f"✅ Response: {response[:100]}")  # DEBUG
        
        # Get timestamp
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        return jsonify({
            'response': response,
            'should_speak': should_speak,
            'timestamp': timestamp,
            'success': True
        })
        
    except Exception as e:
        import traceback
        print(f"\n❌ ERROR in handle_command:")  # DEBUG
        print(traceback.format_exc())  # Print full error
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


@app.route('/api/voice/start', methods=['POST'])
def start_voice_recognition():
    """
    Start voice recognition
    Backend handles microphone (Python SpeechRecognition)
    
    Response JSON:
        {
            "status": "listening",
            "message": "Listening..."
        }
    """
    global current_status
    
    try:
        # Update status
        current_status = {
            'text': 'Listening...',
            'color': 'warning',
            'is_listening': True
        }
        
        # Start listening in background thread
        def listen_thread():
            global current_status
            
            success, text, error = core.listen(timeout=5)
            
            # Update status back to connected
            current_status = {
                'text': 'Connected',
                'color': 'success',
                'is_listening': False
            }
            
            # Queue the result
            if success:
                command_queue.put({
                    'type': 'voice_result',
                    'command': text,
                    'success': True
                })
            else:
                command_queue.put({
                    'type': 'voice_error',
                    'error': error or 'Voice recognition failed',
                    'success': False
                })
        
        threading.Thread(target=listen_thread, daemon=True).start()
        
        return jsonify({
            'status': 'listening',
            'message': 'Listening...',
            'success': True
        })
        
    except Exception as e:
        current_status = {
            'text': 'Connected',
            'color': 'success',
            'is_listening': False
        }
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


@app.route('/api/voice/result', methods=['GET'])
def get_voice_result():
    """
    Poll for voice recognition result
    Frontend polls this endpoint while listening
    
    Response JSON:
        {
            "has_result": true,
            "command": "open chrome",
            "success": true
        }
    """
    try:
        # Check if there's a result (non-blocking)
        try:
            result = command_queue.get_nowait()
            return jsonify({
                'has_result': True,
                **result
            })
        except queue.Empty:
            return jsonify({
                'has_result': False
            })
            
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


@app.route('/api/status', methods=['GET'])
def get_status():
    """
    Get current system status
    Frontend polls this for status updates
    
    Response JSON:
        {
            "text": "Connected",
            "color": "success",
            "is_listening": false
        }
    """
    global current_status
    return jsonify(current_status)


@app.route('/api/system/info', methods=['GET'])
def get_system_info():
    """
    Get system information
    
    Response JSON:
        {
            "username": "Dimitris",
            "tts_available": true,
            "ollama_available": true
        }
    """
    try:
        from Jarvis_core import OLLAMA_AVAILABLE
        ollama_status = OLLAMA_AVAILABLE
    except:
        ollama_status = False
    
    return jsonify({
        'username': core.username,
        'home_dir': str(core.home_dir),
        'tts_available': core.tts_available,
        'ollama_available': ollama_status,
        'success': True
    })


@app.route('/api/system/stats', methods=['GET'])
def get_system_stats():
    """
    Get real-time system statistics
    
    Response JSON:
        {
            "cpu_percent": 45.2,
            "ram_percent": 68.5,
            "ram_used": 8192,
            "ram_total": 16384,
            "success": true
        }
    """
    try:
        import psutil
        
        # Get CPU usage
        cpu_percent = psutil.cpu_percent(interval=0.1)
        
        # Get RAM usage
        ram = psutil.virtual_memory()
        ram_percent = ram.percent
        ram_used = ram.used // (1024 * 1024)  # Convert to MB
        ram_total = ram.total // (1024 * 1024)  # Convert to MB
        
        return jsonify({
            'cpu_percent': cpu_percent,
            'ram_percent': ram_percent,
            'ram_used': ram_used,
            'ram_total': ram_total,
            'success': True
        })
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


@app.route('/api/speak', methods=['POST'])
def speak_text():
    """
    Speak text using TTS
    
    Request JSON:
        {
            "text": "Hello world"
        }
    """
    try:
        data = request.json
        text = data.get('text', '')
        
        if text and core.tts_available:
            # Speak in background thread
            threading.Thread(
                target=lambda: core.speak(text),
                daemon=True
            ).start()
            
            return jsonify({
                'success': True,
                'message': 'Speaking...'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'TTS not available'
            })
            
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


# ═══════════════════════════════════════════════════════════════
# ERROR HANDLERS
# ═══════════════════════════════════════════════════════════════

@app.errorhandler(404)
def not_found(e):
    return jsonify({
        'error': 'Endpoint not found',
        'success': False
    }), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({
        'error': 'Internal server error',
        'success': False
    }), 500


# ═══════════════════════════════════════════════════════════════
# MAIN - Run Flask Server
# ═══════════════════════════════════════════════════════════════

def run_flask(host='127.0.0.1', port=5000, debug=False):
    """Run Flask server"""
    app.run(host=host, port=port, debug=debug, threaded=True)


if __name__ == '__main__':
    print("=" * 60)
    print("🚀 JARVIS Flask Backend Starting...")
    print("=" * 60)
    print(f"\nUser: {core.username}")
    print(f"TTS: {'✓' if core.tts_available else '✗'}")
    
    try:
        from Jarvis_core import OLLAMA_AVAILABLE
        print(f"AI: {'✓' if OLLAMA_AVAILABLE else '✗'}")
    except:
        print("AI: ✗")
    
    print("\n" + "=" * 60)
    print("Server: http://127.0.0.1:5000")
    print("=" * 60)
    print("\nPress Ctrl+C to stop\n")
    
    run_flask(debug=True)