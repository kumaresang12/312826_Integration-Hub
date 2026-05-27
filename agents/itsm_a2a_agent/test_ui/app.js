// ITSM A2A Agent Test UI JavaScript

const AGENT_URL = 'http://localhost:8082';
let currentTaskId = null;
let pollingInterval = null;

// DOM Elements
const conversationDiv = document.getElementById('conversation');
const messageInput = document.getElementById('message-input');
const btnSend = document.getElementById('btn-send');
const btnNewTask = document.getElementById('btn-new-task');
const approvalPanel = document.getElementById('approval-panel');
const approvalPrompt = document.getElementById('approval-prompt');
const commentSection = document.getElementById('comment-section');
const approvalComment = document.getElementById('approval-comment');
const btnApprove = document.getElementById('btn-approve');
const btnReject = document.getElementById('btn-reject');
const btnRequestChanges = document.getElementById('btn-request-changes');
const btnSubmitComment = document.getElementById('btn-submit-comment');
const btnCancelComment = document.getElementById('btn-cancel-comment');
const timelineDiv = document.getElementById('timeline');
const apiLogsDiv = document.getElementById('api-logs');
const agentStatus = document.getElementById('agent-status');
const taskCount = document.getElementById('task-count');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkAgentHealth();
    setupEventListeners();
    loadTaskCount();
});

function setupEventListeners() {
    btnSend.addEventListener('click', sendMessage);
    btnNewTask.addEventListener('click', startNewTask);
    btnApprove.addEventListener('click', () => handleApproval('approved'));
    btnReject.addEventListener('click', () => handleApproval('rejected'));
    btnRequestChanges.addEventListener('click', showCommentSection);
    btnSubmitComment.addEventListener('click', submitChangesRequest);
    btnCancelComment.addEventListener('click', hideCommentSection);
    
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && e.ctrlKey) {
            sendMessage();
        }
    });
}

async function checkAgentHealth() {
    try {
        const response = await fetch(`${AGENT_URL}/health`);
        if (response.ok) {
            const data = await response.json();
            agentStatus.textContent = '● Connected';
            agentStatus.style.background = 'var(--success-color)';
            taskCount.textContent = `Tasks: ${data.tasks_count || 0}`;
        } else {
            throw new Error('Health check failed');
        }
    } catch (error) {
        agentStatus.textContent = '● Disconnected';
        agentStatus.style.background = 'var(--danger-color)';
        console.error('Agent health check failed:', error);
    }
}

async function loadTaskCount() {
    try {
        const response = await fetch(`${AGENT_URL}/tasks`);
        if (response.ok) {
            const data = await response.json();
            taskCount.textContent = `Tasks: ${data.count || 0}`;
        }
    } catch (error) {
        console.error('Failed to load task count:', error);
    }
}

async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message) return;
    
    btnSend.disabled = true;
    messageInput.disabled = true;
    
    // Add user message to UI
    addMessageToUI('user', message);
    messageInput.value = '';
    
    try {
        const payload = {
            jsonrpc: '2.0',
            id: Date.now().toString(),
            method: 'message/send',
            params: {
                taskId: currentTaskId,
                message: {
                    role: 'user',
                    parts: [
                        { type: 'text', text: message }
                    ]
                }
            }
        };
        
        const response = await fetch(`${AGENT_URL}/a2a`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload)
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        const result = data.result;
        
        // Update current task ID
        if (result.taskId) {
            currentTaskId = result.taskId;
        }
        
        // Extract response text from artifacts
        const responseText = extractTextFromArtifacts(result.artifacts);
        if (responseText) {
            addMessageToUI('assistant', responseText);
        }
        
        // Update UI based on state
        updateUIFromResult(result);
        
        // Start polling for updates
        startPolling();
        
    } catch (error) {
        console.error('Error sending message:', error);
        addMessageToUI('assistant', `Error: ${error.message}`);
    } finally {
        btnSend.disabled = false;
        messageInput.disabled = false;
        messageInput.focus();
    }
}

function extractTextFromArtifacts(artifacts) {
    if (!artifacts || artifacts.length === 0) return '';
    
    let text = '';
    for (const artifact of artifacts) {
        if (artifact.parts) {
            for (const part of artifact.parts) {
                if (part.type === 'text' && part.text) {
                    text += part.text + '\n';
                }
            }
        }
    }
    return text.trim();
}

function addMessageToUI(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    const strongElem = document.createElement('strong');
    strongElem.textContent = role === 'user' ? 'You' : 'Agent';
    
    const contentElem = document.createElement('div');
    contentElem.innerHTML = formatMessageContent(content);
    
    messageDiv.appendChild(strongElem);
    messageDiv.appendChild(contentElem);
    
    // Remove welcome message if present
    const welcome = conversationDiv.querySelector('.welcome-message');
    if (welcome) {
        welcome.remove();
    }
    
    conversationDiv.appendChild(messageDiv);
    conversationDiv.scrollTop = conversationDiv.scrollHeight;
}

function formatMessageContent(content) {
    // Convert markdown-style formatting
    content = content.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    content = content.replace(/\n/g, '<br>');
    return content;
}

function updateUIFromResult(result) {
    const state = result.state;
    const status = result.status;
    
    // Update timeline
    updateTimeline(state);
    
    // Show/hide approval panel
    if (state === 'input-required') {
        showApprovalPanel(status.message || 'Approval required');
    } else {
        hideApprovalPanel();
    }
    
    // Load API logs
    if (currentTaskId) {
        loadAPILogs(currentTaskId);
    }
}

function updateTimeline(state) {
    // State progression
    const states = [
        { key: 'submitted', label: 'Submitted' },
        { key: 'working', label: 'Working' },
        { key: 'input-required', label: 'Input Required' },
        { key: 'completed', label: 'Completed' },
        { key: 'failed', label: 'Failed' }
    ];
    
    timelineDiv.innerHTML = '';
    
    const currentStateIndex = states.findIndex(s => s.key === state);
    
    states.forEach((s, index) => {
        if (index > 0) {
            const arrow = document.createElement('span');
            arrow.className = 'timeline-arrow';
            arrow.textContent = '→';
            timelineDiv.appendChild(arrow);
        }
        
        const step = document.createElement('div');
        step.className = 'timeline-step';
        
        if (s.key === state) {
            step.classList.add('active');
            if (state === 'input-required') {
                step.classList.add('input-required');
            }
        } else if (index < currentStateIndex) {
            step.classList.add('completed');
        } else if (state === 'failed' && s.key === 'failed') {
            step.classList.add('failed');
        } else if (state === 'completed' && s.key === 'completed') {
            step.classList.add('completed');
        }
        
        step.textContent = s.label;
        timelineDiv.appendChild(step);
    });
}

function showApprovalPanel(promptText) {
    approvalPrompt.textContent = promptText;
    approvalPanel.style.display = 'block';
    hideCommentSection();
}

function hideApprovalPanel() {
    approvalPanel.style.display = 'none';
    hideCommentSection();
}

function showCommentSection() {
    commentSection.style.display = 'block';
    approvalComment.focus();
}

function hideCommentSection() {
    commentSection.style.display = 'none';
    approvalComment.value = '';
}

async function handleApproval(decision) {
    if (!currentTaskId) {
        alert('No active task');
        return;
    }
    
    try {
        const response = await fetch(`${AGENT_URL}/hitl/approve`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                taskId: currentTaskId,
                decision: decision,
                decidedBy: 'user'
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Approval failed');
        }
        
        const result = await response.json();
        
        addMessageToUI('user', `${decision === 'approved' ? '✓ Approved' : '✗ Rejected'}`);
        
        // Refresh task state
        await refreshTask();
        
    } catch (error) {
        console.error('Approval error:', error);
        alert(`Approval failed: ${error.message}`);
    }
}

async function submitChangesRequest() {
    const comment = approvalComment.value.trim();
    if (!comment) {
        alert('Please provide a comment explaining the changes needed');
        return;
    }
    
    if (!currentTaskId) {
        alert('No active task');
        return;
    }
    
    try {
        const response = await fetch(`${AGENT_URL}/hitl/approve`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                taskId: currentTaskId,
                decision: 'request_changes',
                comment: comment,
                decidedBy: 'user'
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Request changes failed');
        }
        
        addMessageToUI('user', `↻ Request Changes: ${comment}`);
        
        // Refresh task state
        await refreshTask();
        
        hideCommentSection();
        
    } catch (error) {
        console.error('Request changes error:', error);
        alert(`Request changes failed: ${error.message}`);
    }
}

async function refreshTask() {
    if (!currentTaskId) return;
    
    try {
        const response = await fetch(`${AGENT_URL}/tasks/${currentTaskId}`);
        if (!response.ok) {
            throw new Error('Failed to refresh task');
        }
        
        const task = await response.json();
        
        // Update timeline
        updateTimeline(task.state);
        
        // Check for new assistant messages
        if (task.messages && task.messages.length > 0) {
            const lastMessage = task.messages[task.messages.length - 1];
            if (lastMessage.role === 'assistant') {
                // Check if we already displayed this message
                const messages = conversationDiv.querySelectorAll('.message.assistant');
                const lastDisplayed = messages[messages.length - 1];
                if (!lastDisplayed || !lastDisplayed.textContent.includes(lastMessage.content.substring(0, 50))) {
                    addMessageToUI('assistant', lastMessage.content);
                }
            }
        }
        
        // Update approval panel
        if (task.state === 'input-required' && task.hitlContext) {
            showApprovalPanel(task.hitlContext.prompt);
        } else {
            hideApprovalPanel();
        }
        
        // Update API logs
        loadAPILogs(currentTaskId);
        
    } catch (error) {
        console.error('Error refreshing task:', error);
    }
}

async function loadAPILogs(taskId) {
    try {
        const response = await fetch(`${AGENT_URL}/api/logs/${taskId}`);
        if (!response.ok) return;
        
        const data = await response.json();
        const logs = data.logs || [];
        
        if (logs.length === 0) {
            apiLogsDiv.innerHTML = '<div class="logs-placeholder">No API calls yet</div>';
            return;
        }
        
        apiLogsDiv.innerHTML = '';
        
        logs.forEach(log => {
            const logEntry = document.createElement('div');
            logEntry.className = log.statusCode >= 200 && log.statusCode < 300 ? 'log-entry success' : 'log-entry error';
            
            const time = new Date(log.timestamp).toLocaleTimeString();
            const statusClass = log.statusCode >= 200 && log.statusCode < 300 ? '' : 'error';
            
            logEntry.innerHTML = `
                <span class="log-time">${time}</span>
                <span class="log-method">${log.method}</span>
                <span class="log-endpoint">${log.endpoint}</span>
                →
                <span class="log-status ${statusClass}">${log.statusCode}</span>
                <span class="log-duration">(${log.durationMs.toFixed(0)}ms)</span>
                ${log.error ? `<br><span style="color: var(--danger-color);">Error: ${log.error}</span>` : ''}
            `;
            
            apiLogsDiv.appendChild(logEntry);
        });
        
        // Scroll to bottom
        apiLogsDiv.scrollTop = apiLogsDiv.scrollHeight;
        
    } catch (error) {
        console.error('Error loading API logs:', error);
    }
}

function startPolling() {
    if (pollingInterval) return; // Already polling
    
    pollingInterval = setInterval(async () => {
        if (currentTaskId) {
            await refreshTask();
        } else {
            stopPolling();
        }
    }, 2000); // Poll every 2 seconds
}

function stopPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
}

function startNewTask() {
    currentTaskId = null;
    stopPolling();
    
    // Clear UI
    conversationDiv.innerHTML = `
        <div class="welcome-message">
            <h2>Welcome to ITSM A2A Agent</h2>
            <p>Send a message to analyze a ServiceNow incident. Example:</p>
            <code>Analyze incident INC0010001</code>
        </div>
    `;
    
    timelineDiv.innerHTML = '<div class="timeline-placeholder">No active task</div>';
    apiLogsDiv.innerHTML = '<div class="logs-placeholder">No API calls yet</div>';
    hideApprovalPanel();
    messageInput.value = '';
    messageInput.focus();
    
    loadTaskCount();
}

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    stopPolling();
});
