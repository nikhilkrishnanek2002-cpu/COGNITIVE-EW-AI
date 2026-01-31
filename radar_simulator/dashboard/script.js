/* ============================================================================
   TACTICAL DASHBOARD - JAVASCRIPT LOGIC
   ============================================================================ */

const API_BASE = '/api';
let currentSelectedRec = null;
let dashboardRefreshInterval = null;
let isDebugModeActive = false;

// Tactical Visualizers
let radarScanner = null;
let waterfallPlot = null;

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', function () {
    console.log('Dashboard initialized');

    // Initialize Tactical Visualizers
    initializeVisualizers();

    // Initialize event listeners
    initializeEventListeners();

    // Load initial dashboard state
    refreshDashboard();

    // Set up auto-refresh every 500ms (Live Binding)
    dashboardRefreshInterval = setInterval(refreshDashboard, 500);

    // Update timestamp
    updateTimestamp();
    setInterval(updateTimestamp, 1000);
});

function initializeVisualizers() {
    radarScanner = new RadarScanner('radarCanvas');
    waterfallPlot = new WaterfallPlot('waterfallCanvas');

    // Start rendering loops
    requestAnimationFrame(renderLoop);
}

function renderLoop(timestamp) {
    if (radarScanner) radarScanner.update(timestamp);
    if (waterfallPlot) waterfallPlot.update(timestamp);
    requestAnimationFrame(renderLoop);
}

// Global state
let autoModeInterval = null;
let isAutoMode = false;

function initializeEventListeners() {
    // Tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', function () {
            switchTab(this.dataset.tab);
        });
    });

    // Control buttons
    // Removed old autoApproveBtn listener as it is replaced by toggle
    const autoApproveBtn = document.getElementById('autoApproveBtn');
    if (autoApproveBtn) autoApproveBtn.addEventListener('click', autoApproveAll);

    document.getElementById('refreshBtn').addEventListener('click', refreshDashboard);
    document.getElementById('simulateRadarBtn').addEventListener('click', showRadarModal);
    document.getElementById('clearDashboardBtn').addEventListener('click', clearDashboard);

    // New Control Listeners
    const emergencyBtn = document.getElementById('emergencyStopBtn');
    if (emergencyBtn) emergencyBtn.addEventListener('click', emergencyStop);

    const autoToggle = document.getElementById('autoModeToggle');
    if (autoToggle) autoToggle.addEventListener('change', (e) => toggleAutoMode(e.target.checked));

    const thresholdInput = document.getElementById('confidenceThreshold');
    if (thresholdInput) {
        thresholdInput.addEventListener('input', (e) => {
            document.getElementById('thresholdValue').textContent = e.target.value + '%';
        });
        thresholdInput.addEventListener('change', (e) => updateThreshold(e.target.value));
    }

    // Modal close buttons
    document.querySelectorAll('.modal-close, .modal-cancel').forEach(btn => {
        btn.addEventListener('click', function () {
            const modal = this.closest('.modal');
            if (modal) modal.classList.remove('active');
        });
    });

    // Radar form
    document.getElementById('radarForm').addEventListener('submit', function (e) {
        e.preventDefault();
        submitRadarDetection();
    });

    // Close modal on background click
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', function (e) {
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

        // Update Debug Overlay (Phase 11: Live Visibility)
        const debugOverlay = document.getElementById('debugOverlay');
        if (debugOverlay) {
            debugOverlay.textContent = JSON.stringify(state, null, 2);
        }

        // Handle Debug Mode synchronization (Phase 13)
        handleDebugModeSync(state.debug_mode);

        updateDashboardUI(state);
    } catch (error) {
        console.error('Error refreshing dashboard:', error);
    }
}

function handleDebugModeSync(apiDebugMode) {
    const debugIndicator = document.getElementById('debugIndicator');

    // Toggle indicator
    if (apiDebugMode) {
        debugIndicator.classList.remove('hidden');
    } else {
        debugIndicator.classList.add('hidden');
    }

    // Adjust refresh rate if it changed
    if (apiDebugMode !== isDebugModeActive) {
        console.log(`Debug mode changed: ${apiDebugMode}. Adjusting refresh rate.`);
        isDebugModeActive = apiDebugMode;

        clearInterval(dashboardRefreshInterval);
        const newInterval = isDebugModeActive ? 1000 : 500;
        dashboardRefreshInterval = setInterval(refreshDashboard, newInterval);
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

    // Update Engagement Status label
    const statusLabel = document.getElementById('engagementStatus');
    if (statusLabel) {
        if (state.executed_actions.length > 0) {
            statusLabel.textContent = 'ENGAGEMENT ACTIVE - RADIATING';
            statusLabel.style.color = 'var(--danger)';
        } else if (state.recommended_actions.length > 0) {
            statusLabel.textContent = 'DECISION PENDING - COGNITIVE SELECTION COMPLETE';
            statusLabel.style.color = 'var(--primary)';
        } else if (state.pending_detections.length > 0) {
            statusLabel.textContent = 'THREAT IDENTIFIED - RUNNING ARCHITECTURAL MATCH';
            statusLabel.style.color = 'var(--warning)';
        } else {
            statusLabel.textContent = 'SYSTEM READY - MONITORING SPECTRUM';
            statusLabel.style.color = 'var(--success)';
        }
    }

    // Update Visualizers
    if (radarScanner) {
        // Combine all detections across categories for the radar map
        const allDetections = [
            ...state.pending_detections,
            ...state.recommended_actions.map(r => r.detection),
            ...state.executed_actions.map(e => e.detection)
        ];
        radarScanner.setTargets(allDetections);

        // Update Radar Mode Label
        const radarModeLabel = document.getElementById('radarModeLabel');
        if (radarModeLabel) {
            const isTracking = allDetections.some(d => d.is_tracking);
            if (isTracking) {
                radarModeLabel.textContent = 'LOCK-ON DETECTED';
                radarModeLabel.className = 'radar-mode-badge pulse';
                radarModeLabel.style.color = 'var(--critical)';
                radarModeLabel.style.borderColor = 'var(--critical)';
            } else if (allDetections.length > 0) {
                radarModeLabel.textContent = 'SCANNING THREAT';
                radarModeLabel.className = 'radar-mode-badge';
                radarModeLabel.style.color = 'var(--warning)';
                radarModeLabel.style.borderColor = 'var(--warning)';
            } else {
                radarModeLabel.textContent = 'SEARCH / SCAN';
                radarModeLabel.className = 'radar-mode-badge';
                radarModeLabel.style.color = 'var(--primary)';
                radarModeLabel.style.borderColor = 'var(--primary)';
            }
        }

        // Update Tactical Flow steps
        const steps = {
            'step-intercept': allDetections.length > 0,
            'step-classify': state.pending_detections.length > 0 || state.recommended_actions.length > 0 || state.executed_actions.length > 0,
            'step-decide': state.recommended_actions.length > 0 || state.executed_actions.length > 0,
            'step-engage': state.executed_actions.length > 0
        };

        Object.entries(steps).forEach(([id, isActive]) => {
            const el = document.getElementById(id);
            if (el) {
                el.classList.toggle('active', isActive);
                // Also mark previous steps as complete if the current one is active but "passed"
                if (id === 'step-engage' && isActive) {
                    ['step-intercept', 'step-classify', 'step-decide'].forEach(pid =>
                        document.getElementById(pid).classList.add('complete')
                    );
                } else if (id === 'step-decide' && isActive) {
                    ['step-intercept', 'step-classify'].forEach(pid =>
                        document.getElementById(pid).classList.add('complete')
                    );
                }
            }
        });
    }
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

    const tickCounter = document.getElementById('tickCounter');
    if (tickCounter && stats.tick !== undefined) {
        tickCounter.textContent = `TICK: ${stats.tick}`;
    }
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

    const html = detections.map(detection => {
        const isHighThreat = detection.threat_level === 'HIGH' || detection.threat_level === 'CRITICAL';
        return `
        <div class="detection-card ${isHighThreat ? 'pulsing' : ''}" onclick="viewDetectionDetails('${detection.detection_id}')">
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
    `}).join('');

    container.innerHTML = html;
}

function renderRecommendations(recommendations) {
    const container = document.getElementById('recommendationsList');

    if (recommendations.length === 0) {
        container.innerHTML = '<div class="empty-state"><p>No pending recommendations</p></div>';
        return;
    }

    const html = recommendations.map(item => {
        const rawRec = item.recommendation;
        const det = item.detection;

        // Extract technique name from potential object strings or enum formats
        let technique = rawRec.recommended_technique || rawRec.technique || 'UNKNOWN';
        if (typeof technique === 'string' && technique.includes('JammingTechnique.')) {
            const match = technique.match(/JammingTechnique\.(\w+)/);
            if (match) technique = match[1];
        } else if (typeof technique === 'string' && technique.includes('technique=')) {
            const match = technique.match(/technique=<JammingTechnique\.(\w+)/);
            if (match) technique = match[1];
        }

        const confidence = parseFloat(rawRec.confidence) || 0;
        const displayConfidence = (confidence > 1 ? confidence : confidence * 100).toFixed(1);
        const confidenceLevel = (confidence >= 0.8 || confidence >= 80) ? 'high' :
            (confidence >= 0.5 || confidence >= 50) ? 'medium' : 'low';

        // Robust handling for q_values (can be Array or Map/Object)
        let qValuesArray = [];
        const techniqueMap = {
            '0': 'NOISE', '1': 'DECEPTIVE', '2': 'RGPO', '3': 'VGPO', '4': 'DRFM', '5': 'COMPOSITE'
        };

        if (Array.isArray(rawRec.q_values)) {
            qValuesArray = rawRec.q_values;
        } else if (typeof rawRec.q_values === 'object' && rawRec.q_values !== null) {
            qValuesArray = Object.entries(rawRec.q_values).map(([k, v]) => ({
                technique: techniqueMap[k] || k,
                value: v
            }));
            qValuesArray.sort((a, b) => b.value - a.value);
        }

        const qValuesHtml = qValuesArray.slice(0, 4).map(qv => `
            <div class="qvalue-bar">
                <div class="qvalue-label">${qv.technique}</div>
                <div class="qvalue-meter">
                    <div class="qvalue-fill" style="width: ${Math.min((qv.value / 100) * 100, 100)}%"></div>
                </div>
            </div>
        `).join('');

        return `
            <div class="recommendation-card ${confidenceLevel}-confidence" 
                 onclick="selectRecommendation('${rawRec.recommendation_id}')">
                <div class="recommendation-header">
                    <span class="recommendation-technique">${technique}</span>
                    <span class="confidence-badge ${confidenceLevel}">${displayConfidence}%</span>
                </div>
                <div class="recommendation-rationale-header">STRATEGIC RATIONALE:</div>
                <div class="recommendation-reasoning">
                    "${rawRec.reasoning || 'No reasoning provided'}"
                </div>
                <div class="recommendation-qvalues">
                    ${qValuesHtml}
                </div>
                <div class="recommendation-actions">
                    <button class="btn btn-small btn-approve" onclick="approveAction('${rawRec.recommendation_id}', event)">
                        ✓ Approve
                    </button>
                    <button class="btn btn-small btn-reject" onclick="rejectAction('${rawRec.recommendation_id}', event)">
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
            <div class="action-card ${action.status === 'COMPLETED' ? 'track-break' : ''}">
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

    // Check for override
    const overrideSelect = document.getElementById(`override-${recId}`);
    const overrideTechnique = overrideSelect ? overrideSelect.value : null;

    try {
        const response = await fetch(`${API_BASE}/action/approve`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                recommendation_id: recId,
                approver: 'HUMAN',
                override_technique: overrideTechnique || null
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
        const det = data.detection;

        // Map feature values to 0-100 for bars
        const features = [
            { label: 'Signal Channel', value: det.frequency_band === 'HIGH' ? 90 : det.frequency_band === 'MEDIUM' ? 60 : 30 },
            { label: 'Energy Profile', value: det.power_level === 'HIGH' ? 95 : det.power_level === 'MEDIUM' ? 50 : 20 },
            { label: 'Track Stability', value: det.is_tracking ? 100 : 10 },
            { label: 'Signal Bandwidth', value: det.bandwidth === 'WIDE' ? 85 : det.bandwidth === 'MEDIUM' ? 55 : 25 }
        ];

        // Rationale text in plain English
        const rationale = `The AI system suggests <strong>${rec.technique}</strong> because it detected a <strong>${det.threat_level}</strong> threat with specific signal patterns. Analysis of the <strong>${features[0].label}</strong> and <strong>${features[1].label}</strong> indicates a high probability of adversarial intent.`;

        const confidence = parseFloat(rec.confidence);
        const dashOffset = 220 - (220 * (confidence / 100));

        const html = `
            <div class="xai-feature-section">
                ${features.map(f => `
                    <div class="xai-feature-row">
                        <div class="xai-feature-header">
                            <span>${f.label}</span>
                            <span>${f.value}%</span>
                        </div>
                        <div class="xai-bar-container">
                            <div class="xai-bar-fill" style="width: ${f.value}%"></div>
                        </div>
                    </div>
                `).join('')}
            </div>

            <div class="xai-confidence-section">
                <div class="confidence-gauge-wrapper">
                    <svg class="gauge-svg" viewBox="0 0 100 50">
                        <path class="gauge-background" d="M 10 50 A 40 40 0 0 1 90 50" />
                        <path class="gauge-fill" d="M 10 50 A 40 40 0 0 1 90 50" 
                              style="stroke-dashoffset: ${dashOffset}; stroke: ${confidence > 80 ? 'var(--success)' : confidence > 50 ? 'var(--warning)' : 'var(--danger)'}" />
                    </svg>
                    <div class="gauge-value">${confidence}%</div>
                </div>
                <div class="gauge-label">Decision Certainty</div>
            </div>

            <div class="xai-rationale-box">
                <div class="rationale-text">
                    ${rationale}
                </div>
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

// ============================================================================
// COMMAND & CONTROL FUNCTIONS
// ============================================================================

async function emergencyStop() {
    if (!confirm("⚠️ WARNING: EMERGENCY DISENGAGE ALL SYSTEMS?\nThis will stop all jamming immediately.")) return;

    try {
        const response = await fetch(`${API_BASE}/system/emergency-stop`, { method: 'POST' });
        const result = await response.json();
        showNotification(result.message, 'error');

        // Force manual mode
        const autoToggle = document.getElementById('autoModeToggle');
        if (autoToggle) autoToggle.checked = false;
        toggleAutoMode(false);

        refreshDashboard();
    } catch (e) {
        console.error(e);
        showNotification('Emergency stop failed', 'error');
    }
}

function toggleAutoMode(enabled) {
    isAutoMode = enabled;
    const labelManual = document.querySelector('.mode-label.manual');
    const labelAuto = document.querySelector('.mode-label.auto');

    if (enabled) {
        if (!autoModeInterval) {
            autoModeInterval = setInterval(autoApproveAll, 3000);
            showNotification('AUTO MODE ENGAGED', 'warning');
            if (labelManual) labelManual.style.opacity = '0.3';
            if (labelAuto) labelAuto.style.opacity = '1.0';
            if (labelAuto) labelAuto.style.textShadow = '0 0 10px var(--neon-cyan)';
        }
    } else {
        if (autoModeInterval) {
            clearInterval(autoModeInterval);
            autoModeInterval = null;
            showNotification('MANUAL MODE ENGAGED', 'info');
            if (labelManual) labelManual.style.opacity = '1.0';
            if (labelAuto) labelAuto.style.opacity = '0.3';
            if (labelAuto) labelAuto.style.textShadow = 'none';
        }
    }
}

async function updateThreshold(value) {
    try {
        await fetch(`${API_BASE}/settings/auto-approve-threshold`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ threshold: parseInt(value) })
        });
    } catch (e) { console.error(e); }
}

// Redundant definition removed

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

// Add animation and terminal styles
const tacticalStyles = document.createElement('style');
tacticalStyles.textContent = `
        @keyframes slideInRight {
            from { transform: translateX(400px); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        
        @keyframes slideOutRight {
            from { transform: translateX(0); opacity: 1; }
            to { transform: translateX(400px); opacity: 0; }
        }

        .neural-path-container {
            display: flex;
            flex-direction: column;
            gap: 15px;
            padding: 10px;
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid var(--border-color);
        }

        .neural-node {
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 0.8em;
            font-family: var(--font-mono);
        }

        .node-label { color: var(--text-muted); width: 80px; }
        .node-bar { 
            flex: 1; 
            height: 4px; 
            background: var(--bg-hover); 
            position: relative;
            overflow: hidden;
        }
        .node-fill {
            height: 100%;
            background: var(--primary);
            box-shadow: 0 0 5px var(--primary);
            transition: width 0.5s ease;
        }

        .terminal-readout {
            font-family: var(--font-mono);
            font-size: 0.8em;
            color: var(--success);
            padding: 10px;
            background: #000;
            border: 1px solid var(--success);
            margin-top: 20px;
            height: 100px;
            overflow-y: auto;
            clip-path: polygon(0 0, calc(100% - 10px) 0, 100% 10px, 100% 100%, 0 100%);
        }
    `;
document.head.appendChild(tacticalStyles);

// ============================================================================
// VISUALIZER CLASSES
// ============================================================================

class RadarScanner {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        if (!this.canvas) return;
        this.ctx = this.canvas.getContext('2d');
        this.angle = 0;
        this.targets = [];
        this.resize();
        window.addEventListener('resize', () => this.resize());
    }

    resize() {
        if (!this.canvas) return;
        const container = this.canvas.parentElement;
        this.canvas.width = container.offsetWidth;
        this.canvas.height = container.offsetHeight;
        this.centerX = this.canvas.width / 2;
        this.centerY = this.canvas.height / 2;
        this.radius = Math.min(this.centerX, this.centerY) * 0.9;
    }

    setTargets(detections) {
        this.targets = detections.map(d => {
            // Use ID as seed for stable position
            const idNum = parseInt(d.detection_id.replace(/[^0-9]/g, '')) || 0;
            const seed = (idNum * 1337) % 360;

            return {
                id: d.detection_id,
                distance: 0.2 + ((idNum % 70) / 100),
                angle: seed,
                threat: d.threat_level.toLowerCase(),
                intensity: 1.0,
                is_tracking: d.is_tracking
            };
        });
    }

    update(timestamp) {
        this.angle = (timestamp / 20) % 360;
        this.draw();
    }

    draw() {
        if (!this.ctx) return;
        const ctx = this.ctx;
        ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

        // Draw radial grid
        ctx.strokeStyle = 'rgba(0, 210, 255, 0.15)';
        ctx.lineWidth = 1;

        for (let i = 1; i <= 4; i++) {
            ctx.beginPath();
            ctx.arc(this.centerX, this.centerY, this.radius * (i / 4), 0, Math.PI * 2);
            ctx.stroke();
        }

        // Draw crosshair
        ctx.beginPath();
        ctx.moveTo(this.centerX - this.radius, this.centerY);
        ctx.lineTo(this.centerX + this.radius, this.centerY);
        ctx.moveTo(this.centerX, this.centerY - this.radius);
        ctx.lineTo(this.centerX, this.centerY + this.radius);
        ctx.stroke();

        // Draw scan beam
        const gradient = ctx.createRadialGradient(
            this.centerX, this.centerY, 0,
            this.centerX, this.centerY, this.radius
        );
        gradient.addColorStop(0, 'rgba(0, 210, 255, 0)');
        gradient.addColorStop(1, 'rgba(0, 210, 255, 0.3)');

        ctx.save();
        ctx.translate(this.centerX, this.centerY);
        ctx.rotate((this.angle * Math.PI) / 180);

        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.arc(0, 0, this.radius, 0, Math.PI / 4);
        ctx.closePath();
        ctx.fillStyle = gradient;
        ctx.fill();

        // Scan line edge
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(this.radius, 0);
        ctx.strokeStyle = 'rgba(0, 210, 255, 0.8)';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.restore();

        // Draw targets
        this.targets.forEach(target => {
            const rad = (target.angle * Math.PI) / 180;
            const tx = this.centerX + Math.cos(rad) * (target.distance * this.radius);
            const ty = this.centerY + Math.sin(rad) * (target.distance * this.radius);

            // Flicker effect
            const alpha = 0.7 + Math.random() * 0.3;

            let color;
            switch (target.threat) {
                case 'critical': color = `rgba(255, 0, 0, ${alpha})`; break;
                case 'high': color = `rgba(255, 49, 49, ${alpha})`; break;
                case 'medium': color = `rgba(255, 183, 0, ${alpha})`; break;
                default: color = `rgba(57, 255, 20, ${alpha})`;
            }

            ctx.fillStyle = color;
            ctx.strokeStyle = color;
            ctx.shadowBlur = target.is_tracking ? 15 : 5;
            ctx.shadowColor = color;

            // Draw diamond target
            ctx.beginPath();
            ctx.moveTo(tx, ty - 6);
            ctx.lineTo(tx + 6, ty);
            ctx.lineTo(tx, ty + 6);
            ctx.lineTo(tx - 6, ty);
            ctx.closePath();
            ctx.fill();

            if (target.is_tracking) {
                // Draw brackets
                ctx.lineWidth = 2;
                ctx.beginPath();
                ctx.moveTo(tx - 10, ty - 5);
                ctx.lineTo(tx - 10, ty - 10);
                ctx.lineTo(tx - 5, ty - 10);
                ctx.stroke();

                ctx.beginPath();
                ctx.moveTo(tx + 10, ty - 5);
                ctx.lineTo(tx + 10, ty - 10);
                ctx.lineTo(tx + 5, ty - 10);
                ctx.stroke();

                ctx.beginPath();
                ctx.moveTo(tx - 10, ty + 5);
                ctx.lineTo(tx - 10, ty + 10);
                ctx.lineTo(tx - 5, ty + 10);
                ctx.stroke();

                ctx.beginPath();
                ctx.moveTo(tx + 10, ty + 5);
                ctx.lineTo(tx + 10, ty + 10);
                ctx.lineTo(tx + 5, ty + 10);
                ctx.stroke();
            }

            // Target ID label
            ctx.font = 'bold 9px var(--font-mono)';
            ctx.fillText(target.id, tx + 12, ty + 4);
            if (target.is_tracking) {
                ctx.fillText('LOCKED', tx + 12, ty + 14);
            }

            ctx.shadowBlur = 0;
        });

        // Corner details
        ctx.fillStyle = 'rgba(0, 210, 255, 0.5)';
        ctx.font = '10px var(--font-mono)';
        ctx.fillText('SWEEP: 360°', 10, 20);
        ctx.fillText('GAIN: AUTO', 10, 35);
    }
}

class WaterfallPlot {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        if (!this.canvas) return;
        this.ctx = this.canvas.getContext('2d');
        this.data = [];
        this.rows = 60;
        this.cols = 40;
        this.resize();
        window.addEventListener('resize', () => this.resize());
    }

    resize() {
        if (!this.canvas) return;
        const container = this.canvas.parentElement;
        this.canvas.width = container.offsetWidth;
        this.canvas.height = container.offsetHeight;
        this.cellW = this.canvas.width / this.cols;
        this.cellH = this.canvas.height / this.rows;
    }

    update(timestamp) {
        // Generate new signal row
        const newRow = [];
        for (let i = 0; i < this.cols; i++) {
            // Background noise + occasional spikes
            let val = Math.random() * 0.2;
            if (Math.random() < 0.05) val += Math.random() * 0.8;
            newRow.push(val);
        }

        this.data.unshift(newRow);
        if (this.data.length > this.rows) this.data.pop();

        this.draw();
    }

    draw() {
        if (!this.ctx) return;
        const ctx = this.ctx;
        ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

        this.data.forEach((row, rowIndex) => {
            row.forEach((val, colIndex) => {
                if (val > 0.1) {
                    const alpha = val;
                    // Blue to Cyan gradient
                    ctx.fillStyle = `rgba(0, ${150 + val * 105}, 255, ${alpha})`;
                    ctx.fillRect(
                        colIndex * this.cellW,
                        rowIndex * this.cellH,
                        this.cellW - 1,
                        this.cellH - 1
                    );
                }
            });
        });

        // Overlay text
        ctx.fillStyle = 'rgba(0, 210, 255, 0.6)';
        ctx.font = '9px var(--font-mono)';
        ctx.fillText('LIVE_RF_FEED', 5, 12);
    }
}
