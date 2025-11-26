/**
 * jarvis.js - JARVIS CMD Interface
 * Modern command center with system stats
 */

// ═══════════════════════════════════════════════════════════════
// CONFIGURATION
// ═══════════════════════════════════════════════════════════════

const API_BASE = '';
const STATS_POLL_INTERVAL = 1000;  // Update stats every 1 second
const VOICE_POLL_INTERVAL = 500;

// State
let isListening = false;
let voicePollInterval = null;
let statsPollInterval = null;

// ═══════════════════════════════════════════════════════════════
// INITIALIZATION
// ═══════════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
    console.log('🚀 JARVIS CMD initializing...');
    
    showWelcomeMessage();
    startStatsPolling();
    
    console.log('✓ JARVIS CMD ready!');
});

// ═══════════════════════════════════════════════════════════════
// MESSAGE DISPLAY
// ═══════════════════════════════════════════════════════════════

function addMessage(message, sender = 'USER', isError = false) {
    const chatContainer = document.getElementById('chat-container');
    const timestamp = getCurrentTimestamp();
    
    const messageDiv = document.createElement('div');
    messageDiv.className = 'flex items-start space-x-2';
    
    let color, prefix;
    if (sender === 'JARVIS') {
        color = 'text-green-600';
        prefix = 'JARVIS:';
    } else if (sender === 'System' || isError) {
        color = 'text-red-600';
        prefix = 'System:';
    } else {
        color = 'text-blue-600';
        prefix = 'USER:';
    }
    
    messageDiv.innerHTML = `
        <span class="text-xs text-gray-400 font-mono">[${timestamp}]</span>
        <div class="flex-1">
            <span class="${color} font-medium text-sm">${prefix}</span>
            <span class="text-gray-700 text-sm ml-1">${escapeHtml(message)}</span>
        </div>
    `;
    
    chatContainer.appendChild(messageDiv);
    scrollToBottom();
}

function showWelcomeMessage() {
    const chatContainer = document.getElementById('chat-container');
    
    const welcomeDiv = document.createElement('div');
    welcomeDiv.className = 'bg-green-50 border border-green-200 rounded-lg p-4';
    welcomeDiv.innerHTML = `
        <div class="text-green-800 font-semibold text-sm mb-2">
            ✓ JARVIS CMD - Ready
        </div>
        <div class="text-gray-600 text-xs leading-relaxed">
            System initialized successfully. Voice and text commands available.<br>
            Type a command or use quick actions.
        </div>
    `;
    
    chatContainer.appendChild(welcomeDiv);
}

function scrollToBottom() {
    const chatContainer = document.getElementById('chat-container');
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// ═══════════════════════════════════════════════════════════════
// COMMAND HANDLING
// ═══════════════════════════════════════════════════════════════

async function sendCommand(command) {
    if (!command || command.trim() === '') return;
    
    addMessage(command, 'USER');
    
    try {
        const response = await fetch(`${API_BASE}/api/command`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ command: command })
        });
        
        const data = await response.json();
        
        if (data.success) {
            addMessage(data.response, 'JARVIS');
            
            if (data.should_speak) {
                speak(data.response);
            }
        } else {
            addMessage(data.error || 'Command failed', 'System', true);
        }
        
    } catch (error) {
        console.error('Command error:', error);
        addMessage('Failed to send command: ' + error.message, 'System', true);
    }
}

function sendTextCommand() {
    const input = document.getElementById('command-input');
    const command = input.value.trim();
    
    if (command) {
        sendCommand(command);
        input.value = '';
    }
}

function handleKeyPress(event) {
    if (event.key === 'Enter') {
        sendTextCommand();
    }
}

// ═══════════════════════════════════════════════════════════════
// VOICE RECOGNITION
// ═══════════════════════════════════════════════════════════════

async function startVoiceRecognition() {
    if (isListening) return;
    
    isListening = true;
    updateMicButton(true);
    updateStatus('Listening...', 'warning');
    
    try {
        const response = await fetch(`${API_BASE}/api/voice/start`, {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (data.success) {
            startVoicePolling();
        } else {
            throw new Error(data.error || 'Failed to start voice recognition');
        }
        
    } catch (error) {
        console.error('Voice error:', error);
        addMessage('Voice recognition failed: ' + error.message, 'System', true);
        isListening = false;
        updateMicButton(false);
        updateStatus('Online', 'success');
    }
}

function startVoicePolling() {
    voicePollInterval = setInterval(async () => {
        try {
            const response = await fetch(`${API_BASE}/api/voice/result`);
            const data = await response.json();
            
            if (data.has_result) {
                stopVoicePolling();
                
                if (data.success && data.command) {
                    sendCommand(data.command);
                } else {
                    addMessage(data.error || 'Voice recognition failed', 'System', true);
                }
                
                isListening = false;
                updateMicButton(false);
                updateStatus('Online', 'success');
            }
            
        } catch (error) {
            console.error('Voice poll error:', error);
            stopVoicePolling();
            isListening = false;
            updateMicButton(false);
            updateStatus('Online', 'success');
        }
    }, VOICE_POLL_INTERVAL);
}

function stopVoicePolling() {
    if (voicePollInterval) {
        clearInterval(voicePollInterval);
        voicePollInterval = null;
    }
}

function updateMicButton(listening) {
    const micButton = document.getElementById('mic-button');
    if (listening) {
        micButton.classList.add('pulse-slow', 'text-yellow-500');
        micButton.classList.remove('text-gray-600');
    } else {
        micButton.classList.remove('pulse-slow', 'text-yellow-500');
        micButton.classList.add('text-gray-600');
    }
}

// ═══════════════════════════════════════════════════════════════
// SYSTEM STATS
// ═══════════════════════════════════════════════════════════════

async function updateSystemStats() {
    try {
        const response = await fetch(`${API_BASE}/api/system/stats`);
        const data = await response.json();
        
        if (data.success) {
            // Update CPU
            const cpuPercent = Math.round(data.cpu_percent);
            document.getElementById('cpu-value').textContent = `${cpuPercent}%`;
            document.getElementById('cpu-percent').textContent = `${cpuPercent}%`;
            document.getElementById('cpu-bar').style.width = `${cpuPercent}%`;
            
            // Update RAM
            const ramPercent = Math.round(data.ram_percent);
            const ramUsed = (data.ram_used / 1024).toFixed(1); // Convert to GB
            document.getElementById('ram-value').textContent = `${ramUsed}GB`;
            document.getElementById('ram-percent').textContent = `${ramPercent}%`;
            document.getElementById('ram-bar').style.width = `${ramPercent}%`;
            
            // Update Network (mock for now)
            const netSpeed = Math.random() * 100;
            document.getElementById('net-value').textContent = `${Math.round(netSpeed)}Mbps`;
            document.getElementById('net-speed').textContent = `${Math.round(netSpeed)}`;
            document.getElementById('net-bar').style.width = `${netSpeed}%`;
        }
        
    } catch (error) {
        console.error('Stats update error:', error);
    }
}

function startStatsPolling() {
    // Initial update
    updateSystemStats();
    
    // Poll every second
    statsPollInterval = setInterval(updateSystemStats, STATS_POLL_INTERVAL);
}

// ═══════════════════════════════════════════════════════════════
// STATUS UPDATES
// ═══════════════════════════════════════════════════════════════

function updateStatus(text, color) {
    const statusText = document.getElementById('status-text');
    const statusDot = document.getElementById('status-dot');
    
    statusText.textContent = text;
    
    statusDot.classList.remove('bg-green-500', 'bg-yellow-500', 'bg-red-500');
    
    if (color === 'success') {
        statusDot.classList.add('bg-green-500');
    } else if (color === 'warning') {
        statusDot.classList.add('bg-yellow-500');
    } else if (color === 'error') {
        statusDot.classList.add('bg-red-500');
    }
}

// ═══════════════════════════════════════════════════════════════
// TEXT-TO-SPEECH
// ═══════════════════════════════════════════════════════════════

async function speak(text) {
    try {
        await fetch(`${API_BASE}/api/speak`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ text: text })
        });
    } catch (error) {
        console.error('TTS error:', error);
    }
}

// ═══════════════════════════════════════════════════════════════
// UTILITY FUNCTIONS
// ═══════════════════════════════════════════════════════════════

function getCurrentTimestamp() {
    const now = new Date();
    return now.toTimeString().slice(0, 8);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ═══════════════════════════════════════════════════════════════
// CLEANUP
// ═══════════════════════════════════════════════════════════════

window.addEventListener('beforeunload', () => {
    if (statsPollInterval) clearInterval(statsPollInterval);
    if (voicePollInterval) clearInterval(voicePollInterval);
});