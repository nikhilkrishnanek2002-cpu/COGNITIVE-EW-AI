/* ============================================================================
   TACTICAL DASHBOARD - JAVASCRIPT LOGIC
   ============================================================================ */

const API_BASE = '/api';
let currentSelectedRec = null;
let dashboardRefreshInterval = null;

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard initialized');
    
    // Initialize event listeners
    initializeEventListeners();
    
    // Load initial dashboard state
    refreshDashboard();
    
    // Set up auto-refresh every 2 seconds
    dashboardRefreshInterval = setInterval(refreshDashboard, 2000);
    
    // Update timestamp
    updateTimestamp();
    setInterval(updateTimestamp, 1000);
});

function initializeEventListeners() {
    // Tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            switchTab(this.dataset.tab);
        });
    });
    
    // Control buttons
    document.getElementById('autoApproveBtn').addEventListener('click', autoApproveAll);
    document.getElementById('refreshBtn').addEventListener('click', refreshDashboard);
    document.getElementById('simulateRadarBtn').addEventListener('click', showRadarModal);
    document.getElementById('clearDashboardBtn').addEventListener('click', clearDashboard);
    
    // Threshold slider
    document.getElementById('thresholdSlider').addEventListener('change', updateThreshold);
    
    // Modal close buttons
    document.querySelectorAll('.modal-close, .modal-cancel').forEach(btn => {
        btn.addEventListener('click', function() {
            const modal = this.closest('.modal');
            if (modal) modal.classList.remove('active');
        });
    });
    
    // Radar form
    document.getElementById('radarForm').addEventListener('submit', function(e) {
        e.preventDefault();
        submitRadarDetection();
    });
    
    // Close modal on background click
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', function(e) {
            if (e.target === this) {
                this.classList.remove('active');
            }
        });
    });
}

// ============================================================================
// DASHBOARD REFRESH
// ============================================================================

async function refreshDashboard() {
    try {
        const response = await fetch(`${API_BASE}/dashboard`);
        const state = await response.json();
        
        updateDashboardUI(state);
    } catch (error) {
        console.error('Error refreshing dashboard:', error);
    }
}

function updateDashboardUI(state) {
    // Update timestamp
    updateTimestamp();
    
    // Update statistics
    updateStatistics(state.statistics);
    
    // Update threat levels
    updateThreatLevels(state.statistics.threat_levels);
    
    // Update technique usage
    updateTechniqueUsage(state.statistics.technique_usage);
    
    // Update tab counts
    document.getElementById('pendingCount').textContent = 
        state.pending_detections.length;
    document.getElementById('recCount').textContent = 
        state.recommended_actions.length;
    document.getElementById('execCount').textContent = 
        state.executed_actions.length;
    
    // Render lists
    renderPendingDetections(state.pending_detections);
    renderRecommendations(state.recommended_actions);
    renderExecutedActions(state.executed_actions);
    renderEventLog(state.event_log);
}

function updateTimestamp() {
    const now = new Date();
    const timeString = now.toLocaleTimeString('en-US', { 
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
    document.getElementById('timestamp').textContent = timeString;
}

function updateStatistics(stats) {
    document.getElementById('statDetections').textContent = stats.total_detections;
    document.getElementById('statRecommendations').textContent = stats.total_recommendations;
    document.getElementById('statActions').textContent = stats.total_actions;
    document.getElementById('statConfidence').textContent = 
        Math.round(stats.average_confidence) + '%';
}

function updateThreatLevels(threats) {
    const total = Object.values(threats).reduce((a, b) => a + b, 0) || 1;
    
    const levels = ['critical', 'high', 'medium', 'low'];
    levels.forEach(level => {
        const count = threats[level] || 0;
        const percentage = (count / total) * 100;
        
        const fillElement = document.getElementById(`threat${level.charAt(0).toUpperCase() + level.slice(1)}`);
        const countElement = document.getElementById(`threat${level.charAt(0).toUpperCase() + level.slice(1)}Count`);
        
        if (fillElement) {
            fillElement.style.width = percentage + '%';
        }
        if (countElement) {
            countElement.textContent = count;
        }
    });
}

function updateTechniqueUsage(techniques) {
    const techniqueList = document.getElementById('techniqueList');
    
    if (Object.keys(techniques).length === 0) {
        techniqueList.innerHTML = '<div class="empty-state"><p>No techniques used yet</p></div>';
        return;
    }
    
    const items = Object.entries(techniques)
        .sort((a, b) => b[1] - a[1])
        .map(([technique, count]) => `
            <div class="technique-item">
                <span class="technique-name">${technique}</span>
                <span class="technique-count">${count}</span>
            </div>
        `).join('');
    
    techniqueList.innerHTML = items;
}

// ============================================================================
// RENDER FUNCTIONS
// ============================================================================

function renderPendingDetections(detections) {
    const container = document.getElementById('pendingList');
    
    if (detections.length === 0) {
        container.innerHTML = '<div class="empty-state"><p>No pending detections</p></div>';
        return;
    }
    
    const html = detections.map(detection => `
        <div class="detection-card" onclick="viewDetectionDetails('${detection.detection_id}')">
            <div class="detection-header">
                <span class="detection-id">${detection.detection_id}</span>
                <span class="detection-threat ${detection.threat_level}">
                    ${detection.threat_level.toUpperCase()}
                </span>
            </div>
            <div class="detection-properties">
                <div class="detection-prop">
                    <strong>Frequency:</strong>
                    <span>${detection.frequency_band}</span>
                </div>
                <div class="detection-prop">
                    <strong>Pulse Width:</strong>
                    <span>${detection.pulse_width}</span>
                </div>
                <div class="detection-prop">
                    <strong>Bandwidth:</strong>
                    <span>${detection.bandwidth}</span>
                </div>
                <div class="detection-prop">
                    <strong>Power:</strong>
                    <span>${detection.power_level}</span>
                </div>
            </div>
            <div class="detection-confidence">
                Detection confidence: <strong>${detection.confidence.toFixed(1)}%</strong>
                ${detection.is_tracking ? '<strong style="color: #ff6666;"> (TRACKING)</strong>' : ''}
            </div>
        </div>
    `).join('');
    
    container.innerHTML = html;
}

function renderRecommendations(recommendations) {
    const container = document.getElementById('recommendationsList');
    
    if (recommendations.length === 0) {
        container.innerHTML = '<div class="empty-state"><p>No pending recommendations</p></div>';
        return;
    }
    
    const html = recommendations.map(item => {
        const rec = item.recommendation;
        const confidence = parseFloat(rec.confidence);
        const confidenceLevel = confidence >= 80 ? 'high' : 
                               confidence >= 50 ? 'medium' : 'low';
        
        const qValuesHtml = rec.q_values.slice(0, 4).map(qv => `
            <div class="qvalue-bar">
                <div class="qvalue-label">${qv.technique}</div>
                <div class="qvalue-meter">
                    <div class="qvalue-fill" style="width: ${Math.min((qv.value / 100) * 100, 100)}%"></div>
                </div>
            </div>
        `).join('');
        
        return `
            <div class="recommendation-card ${confidenceLevel}-confidence" 
                 onclick="selectRecommendation('${rec.recommendation_id}')">
                <div class="recommendation-header">
                    <span class="recommendation-technique">${rec.technique}</span>
                    <span class="confidence-badge ${confidenceLevel}">${rec.confidence}%</span>
                </div>
                <div class="recommendation-reasoning">
                    "${rec.reasoning}"
                </div>
                <div class="recommendation-qvalues">
                    ${qValuesHtml}
                </div>
                <div class="recommendation-actions">
                    <button class="btn btn-small btn-approve" onclick="approveAction('${rec.recommendation_id}', event)">
                        ✓ Approve
                    </button>
                    <button class="btn btn-small btn-details" onclick="viewRecommendationDetails('${rec.recommendation_id}', event)">
                        📋 Details
                    </button>
                    <button class="btn btn-small btn-reject" onclick="rejectAction('${rec.recommendation_id}', event)">
                        ✗ Reject
                    </button>
                </div>
            </div>
        `;
    }).join('');
    
    container.innerHTML = html;
}

function renderExecutedActions(actions) {
    const container = document.getElementById('executedList');
    
    if (actions.length === 0) {
        container.innerHTML = '<div class="empty-state"><p>No executed actions yet</p></div>';
        return;
    }
    
    const html = actions.reverse().map(item => {
        const action = item.action;
        const effectiveness = action.effectiveness !== 'N/A' ? 
            parseFloat(action.effectiveness) : 0;
        
        return `
            <div class="action-card">
                <div class="action-header">
                    <span class="action-id">${action.action_id}</span>
                    <span class="action-status ${action.status.toLowerCase()}">
                        ${action.status}
                    </span>
                </div>
                <div class="action-properties">
                    <div class="action-prop">
                        <strong>Technique:</strong>
                        <span>${action.technique}</span>
                    </div>
                    <div class="action-prop">
                        <strong>Power:</strong>
                        <span>${action.power_dbm} dBm</span>
                    </div>
                    <div class="action-prop">
                        <strong>Approved by:</strong>
                        <span>${action.approved_by}</span>
                    </div>
                    <div class="action-prop">
                        <strong>Duration:</strong>
                        <span>${action.duration_us} μs</span>
                    </div>
                </div>
                ${action.effectiveness !== 'N/A' ? `
                    <div>
                        <div style="font-size: 0.85em; color: var(--text-secondary); margin-bottom: 5px;">
                            Effectiveness: <strong>${action.effectiveness}</strong>
                        </div>
                        <div class="effectiveness-bar">
                            <div class="effectiveness-fill" style="width: ${effectiveness}%"></div>
                        </div>
                    </div>
                ` : ''}
            </div>
        `;
    }).join('');
    
    container.innerHTML = html;
}

function renderEventLog(events) {
    const container = document.getElementById('eventLog');
    
    if (events.length === 0) {
        container.innerHTML = '<div class="empty-state"><p>No events recorded</p></div>';
        return;
    }
    
    const html = events.reverse().map(event => {
        const time = new Date(event.timestamp).toLocaleTimeString();
        const detailsStr = JSON.stringify(event.details)
            .substring(0, 100)
            .replace(/"/g, '');
        
        return `
            <div class="event-item">
                <span class="event-time">${time}</span>
                <span class="event-type">${event.type}</span>
                <span class="event-details">${detailsStr}...</span>
            </div>
        `;
    }).join('');
    
    container.innerHTML = html;
}

// ============================================================================
// TAB NAVIGATION
// ============================================================================

function switchTab(tabName) {
    // Remove active class from all tabs and panes
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelectorAll('.tab-pane').forEach(pane => {
        pane.classList.remove('active');
    });
    
    // Add active class to selected tab
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
    document.getElementById(`tab-${tabName}`).classList.add('active');
}

// ============================================================================
// ACTIONS
// ============================================================================

async function approveAction(recId, event) {
    event.stopPropagation();
    
    try {
        const response = await fetch(`${API_BASE}/action/approve`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                recommendation_id: recId,
                approver: 'HUMAN'
            })
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            showNotification('Action approved and executing', 'success');
            refreshDashboard();
        } else {
            showNotification('Error approving action', 'error');
        }
    } catch (error) {
        console.error('Error approving action:', error);
        showNotification('Error approving action', 'error');
    }
}

async function rejectAction(recId, event) {
    event.stopPropagation();
    
    try {
        const response = await fetch(`${API_BASE}/action/reject`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                recommendation_id: recId,
                reason: 'Rejected by operator'
            })
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            showNotification('Recommendation rejected', 'warning');
            refreshDashboard();
        }
    } catch (error) {
        console.error('Error rejecting action:', error);
    }
}

async function autoApproveAll() {
    try {
        const response = await fetch(`${API_BASE}/action/auto-approve`, {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            showNotification(
                `Auto-approved ${result.actions_approved} action(s)`,
                'success'
            );
            refreshDashboard();
        }
    } catch (error) {
        console.error('Error auto-approving:', error);
    }
}

// ============================================================================
// MODALS AND DETAILS
// ============================================================================

function showRadarModal() {
    document.getElementById('radarModal').classList.add('active');
}

async function submitRadarDetection() {
    const form = document.getElementById('radarForm');
    const formData = new FormData(form);
    
    const data = {
        frequency_band: formData.get('frequency_band'),
        pulse_width: formData.get('pulse_width'),
        bandwidth: formData.get('bandwidth'),
        power_level: formData.get('power_level'),
        snr_level: formData.get('snr_level'),
        is_tracking: formData.get('is_tracking') === 'on',
        confidence: 95.0
    };
    
    try {
        const response = await fetch(`${API_BASE}/radar/detect`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            showNotification('Radar detected and analyzed', 'success');
            document.getElementById('radarModal').classList.remove('active');
            form.reset();
            refreshDashboard();
        }
    } catch (error) {
        console.error('Error detecting radar:', error);
        showNotification('Error detecting radar', 'error');
    }
}

function selectRecommendation(recId) {
    currentSelectedRec = recId;
    showRecommendationExplanation(recId);
}

async function showRecommendationExplanation(recId) {
    try {
        const response = await fetch(`${API_BASE}/recommendation/${recId}`);
        const data = await response.json();
        const rec = data.recommendation;
        
        const html = `
            <div class="explanation-card">
                <div class="explanation-section">
                    <div class="explanation-label">Recommended Technique</div>
                    <div class="explanation-value" style="font-size: 1.3em; color: #00ccff;">
                        ${rec.technique}
                    </div>
                </div>
                
                <div class="explanation-section">
                    <div class="explanation-label">AI Confidence</div>
                    <div class="explanation-value">${rec.confidence}%</div>
                </div>
                
                <div class="explanation-section">
                    <div class="explanation-label">Reasoning</div>
                    <div class="explanation-value" style="font-style: italic;">
                        "${rec.reasoning}"
                    </div>
                </div>
                
                <div class="explanation-section">
                    <div class="explanation-label">Q-Values (Expected Reward)</div>
                    <div class="explanation-qvalues">
                        ${rec.q_values.map(qv => `
                            <div class="qvalue-item">
                                <span class="qvalue-technique">${qv.technique}</span>
                                <span class="qvalue-score">${qv.value}</span>
                            </div>
                        `).join('')}
                    </div>
                </div>
                
                ${rec.alternatives.length > 0 ? `
                    <div class="explanation-section">
                        <div class="explanation-label">Alternative Options</div>
                        <div class="explanation-qvalues">
                            ${rec.alternatives.map(alt => `
                                <div class="qvalue-item">
                                    <span class="qvalue-technique">${alt.technique}</span>
                                    <span class="qvalue-score">${alt.q_value}</span>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                ` : ''}
            </div>
        `;
        
        document.getElementById('explanationContent').innerHTML = html;
    } catch (error) {
        console.error('Error loading explanation:', error);
    }
}

function viewRecommendationDetails(recId, event) {
    event.stopPropagation();
    // Could open a modal with full details
}

function viewDetectionDetails(detectionId) {
    // Could open a modal with detection details
}

async function updateThreshold() {
    const threshold = document.getElementById('thresholdSlider').value;
    document.getElementById('thresholdValue').textContent = threshold + '%';
    
    try {
        await fetch(`${API_BASE}/settings/auto-approve-threshold`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ threshold: parseFloat(threshold) })
        });
    } catch (error) {
        console.error('Error updating threshold:', error);
    }
}

function clearDashboard() {
    if (confirm('Clear all dashboard data? This cannot be undone.')) {
        location.reload();
    }
}

// ============================================================================
// UTILITIES
// ============================================================================

function showNotification(message, type = 'info') {
    // Create a temporary notification element
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        background: ${type === 'success' ? '#00cc00' : type === 'error' ? '#ff3333' : type === 'warning' ? '#ffaa00' : '#0066ff'};
        color: ${type === 'warning' ? '#000' : '#fff'};
        border-radius: 6px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
        z-index: 2000;
        animation: slideInRight 0.3s ease;
        font-weight: 600;
    `;
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Add animation styles
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(400px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOutRight {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(400px);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
