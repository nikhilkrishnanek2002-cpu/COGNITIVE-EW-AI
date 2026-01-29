# 🚀 Tactical Dashboard - Quick Start

## Installation

### 1. Install Dependencies

```bash
pip install flask flask-cors
```

### 2. Start the Server

```bash
cd /home/nikhil/PycharmProjects/COGNITIVE\ EW-AI/radar_simulator
python3 dashboard_server.py
```

**Expected Output**:
```
╔════════════════════════════════════════════════════════════════╗
║         Tactical EW Dashboard Server Starting                 ║
╚════════════════════════════════════════════════════════════════╝

🌐 Web Interface:  http://localhost:5000
📡 API Endpoint:   http://localhost:5000/api
```

### 3. Open in Browser

Navigate to: **http://localhost:5000**

---

## First Steps

### 1. Simulate a Radar Detection

1. Click **🎯 Simulate Radar** button
2. Select parameters:
   - Frequency: **HIGH**
   - Power: **HIGH**
   - Other: **MEDIUM** (defaults)
3. Check **Is Tracking** (for threat)
4. Click **Detect Radar**

### 2. Review AI Recommendation

1. Go to **💡 Recommendations** tab
2. See the recommended technique
3. Click the recommendation card
4. Right panel shows AI explanation:
   - Q-values for each technique
   - Reasoning based on experience
   - Confidence percentage

### 3. Approve or Reject

**Option A: Approve AI Choice**
- Click **✓ Approve** button
- Action executes immediately
- Appears in ✅ Executed tab

**Option B: Manual Override**
- Click **✓ Approve**
- Select different technique
- System executes your choice

**Option C: Reject**
- Click **✗ Reject** button
- No action taken
- Radar remains in pending list

### 4. Monitor Effectiveness

1. Go to **✅ Executed** tab
2. See all completed actions
3. Shows:
   - Technique used
   - Power level
   - Who approved
   - Effectiveness %

---

## Dashboard Panels

### Left Panel: Statistics & Controls

**📊 Statistics Box**
- Total detections
- Total recommendations
- Actions executed
- Average AI confidence

**🎯 Threat Distribution**
- Visual bars for each threat level
- Count of radars at each level
- Color coded: RED (critical) → GREEN (low)

**🛡️ Technique Usage**
- Which jamming techniques used
- How many times each
- Effectiveness patterns

**⚙️ Controls**
- **Auto-Approve Threshold**: Set confidence level for automatic approval
- **Auto-Approve All**: Execute all eligible actions at once
- **Refresh**: Force update dashboard

### Center Panel: Tabs

**📋 Pending** (Awaiting AI analysis)
- New detections
- No recommendation yet
- Click to expand details

**💡 Recommendations** (Awaiting approval)
- AI recommendation ready
- Shows technique, confidence, reasoning
- Buttons: Approve | Details | Reject

**✅ Executed** (Completed actions)
- Actions taken
- Results and effectiveness
- Audit trail info

**📡 Event Log** (Timeline)
- All events in chronological order
- Detections, recommendations, approvals
- Timestamps

### Right Panel: AI Explanation

**Recommended Technique**
- What AI recommends (bold, highlighted)

**AI Confidence**
- 0-100% confidence in recommendation
- Higher = more certain

**Reasoning**
- Human-readable explanation
- References past experiences
- Shows why this technique is best

**Q-Values** (Expected Reward)
- All 6 techniques shown
- Higher value = better expected outcome
- Visual bars show relative values

**Alternative Options**
- Top 3 alternative techniques
- Their Q-values
- In case you disagree

---

## Key Workflows

### Workflow 1: Full Approval

```
Radar Detected → AI Analyzes → Shows Recommendation → 
Human Reviews → Approves → Action Executes → 
Measures Effectiveness → Records Outcome
```

**Time**: ~5 seconds total

### Workflow 2: Human Override

```
Radar Detected → AI Analyzes → Shows Recommendation → 
Human Reviews → Disagrees → Selects Different Technique → 
Approves Override → Action Executes → Records Override
```

**Audit**: Shows "HUMAN" as approver + chosen technique

### Workflow 3: Auto-Approval

```
Radar Detected → AI Analyzes → Confidence > Threshold → 
Auto-Approves → Action Executes → Measures Effectiveness
```

**Without Delay**: ~2 seconds (automated)

### Workflow 4: Batch Auto-Approve

```
Multiple Radars → Multiple Recommendations → 
Click "Auto-Approve All" → All Eligible Execute → 
Bulk recorded as "SYSTEM"
```

---

## Tips & Best Practices

### 1. Confidence Threshold

```
Auto-Approve Threshold = 80%

✅ Good for:
- Routine radar types (well-trained)
- Time-critical situations
- Reducing manual workload

❌ Not good for:
- Unusual radars
- High-stakes decisions
- When learning is still needed
```

### 2. Reading Confidence

```
95-100%:  Very confident - safe to auto-approve
80-94%:   Confident - manual review recommended
50-79%:   Moderate - review reasoning carefully
0-49%:    Uncertain - override or reject
```

### 3. Understanding Q-Values

```
Q-Value = Expected future reward for this technique

Higher Q-value = Better performance expected
Based on:
  • Previous experience
  • Similar radar encounters
  • Learning from outcomes

Examples:
  COMPOSITE: 72.0 → Should work very well
  NOISE_JAM: 15.0 → Might not be ideal
```

### 4. Reasoning Text

```
"Based on 47 encounters with similar radar..."
         ↑
    Shows sample size

"COMPOSITE is better because strong radar needs..."
                           ↑
                    Shows reasoning


"...Q=72.0 vs alternatives Q<30..."
                ↑
         Shows confidence basis
```

---

## Keyboard Shortcuts

```
[Enter]      Approve selected recommendation
[R]          Reject selected
[Tab]        Switch between tabs
[?]          Help (if implemented)
```

---

## Threat Level Guide

### CRITICAL 🔴
**When**: Tracking + HIGH power + HIGH frequency
**Action**: Immediate approval recommended
**Confidence**: Can auto-approve at 70%+

**Example**:
```
Frequency: HIGH
Pulse Width: SHORT
Power: HIGH
SNR: STRONG
Tracking: YES ← This flag matters
```

### HIGH 🟠
**When**: Multiple high factors
**Action**: Review AI recommendation
**Confidence**: Better at 80%+

### MEDIUM 🟡
**When**: Mixed parameters
**Action**: Normal workflow
**Confidence**: Default 80% threshold

### LOW 🟢
**When**: Low power, single factor
**Action**: Can defer decision
**Confidence**: Can be lower 60%+

---

## Common Questions

### Q: How often does the dashboard update?

A: Every 2 seconds by default. The UI refreshes automatically showing:
- New detections
- New recommendations
- Completed actions
- Updated statistics

### Q: Can I undo an action?

A: Not after execution. But you can:
1. Mark effectiveness as 0% (failed)
2. Manually trigger new jamming
3. Consult logs for analysis

### Q: What happens with auto-approval?

A: 
1. Recommendations above threshold auto-approve
2. Action executes automatically
3. Recorded as "SYSTEM" in audit trail
4. Still visible in Executed tab
5. Can mark effectiveness when done

### Q: Can I override AI choice?

A: Yes!
1. Click Approve button
2. Select different technique
3. System executes YOUR choice
4. Marked as HUMAN override in logs

### Q: How accurate is AI confidence?

A: Reflects Q-learning training:
- Well-trained radars: Very accurate
- New radar types: Lower confidence
- Can improve over time with data

---

## Troubleshooting

### Dashboard shows "No pending detections"

**Solution**: Click **🎯 Simulate Radar** to create a test detection

### API errors appearing

**Check**:
1. Is server running? `lsof -i :5000`
2. Are dependencies installed? `pip install flask flask-cors`
3. Browser console for errors (F12)

### Slow updates

**Try**:
1. Click **↻ Refresh Dashboard**
2. Hard refresh browser (Ctrl+Shift+R)
3. Restart server

### Lost connection

**Recovery**:
1. Server automatically logs all actions
2. Reload page - dashboard state persists
3. Check terminal for any errors

---

## Advanced: Configuration

### Adjust Auto-Approve Threshold

In **dashboard_server.py**:

```python
dashboard = TacticalDashboard(
    agent=agent,
    environment=environment,
    auto_approve_threshold=75.0  # Change this (0-100)
)
```

### Change Refresh Rate

In **dashboard/script.js**:

```javascript
// Current: 2000ms (2 seconds)
dashboardRefreshInterval = setInterval(refreshDashboard, 2000);

// Faster (1 second):
dashboardRefreshInterval = setInterval(refreshDashboard, 1000);

// Slower (5 seconds):
dashboardRefreshInterval = setInterval(refreshDashboard, 5000);
```

### Adjust Max Detections Tracked

In **dashboard_server.py**:

```python
dashboard = TacticalDashboard(
    agent=agent,
    environment=environment,
    max_detections=50  # Change this
)
```

---

## Integration with Real Systems

### Python Backend

```python
# Get recommendation
rec = dashboard.get_ai_recommendation(detection)
print(f"Recommended: {rec.recommended_technique}")
print(f"Confidence: {rec.confidence}%")

# Operator decides
if operator_approves:
    action = dashboard.approve_action(rec.recommendation_id)
    execute_jamming(action.technique, action.power_dbm)
```

### REST API

```bash
# Your system can call API
curl -X POST http://localhost:5000/api/radar/detect \
  -H "Content-Type: application/json" \
  -d '{"frequency_band":"HIGH",...}'

# Get recommendations
curl http://localhost:5000/api/dashboard | jq '.recommended_actions'

# Approve
curl -X POST http://localhost:5000/api/action/approve \
  -d '{"recommendation_id":"REC-000001"}'
```

---

## Summary

**The Tactical EW Dashboard enables:**

1. ✅ **Real-time Awareness** - Live radar detections
2. ✅ **AI Guidance** - Explainable recommendations
3. ✅ **Human Control** - Operator always in decision loop
4. ✅ **Fast Response** - Auto-approval for routine threats
5. ✅ **Complete Audit** - Full decision history
6. ✅ **Easy Override** - Use different technique if needed
7. ✅ **Professional UI** - Clear, tactical interface

**Ready for**: EW operations, training, testing, integration

**Status**: Production Ready ✅
