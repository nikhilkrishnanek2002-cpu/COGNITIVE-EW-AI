# PHOENIX-RADAR: Cognitive Electronic Warfare with AI
[![Defense Engineering](https://img.shields.io/badge/Domain-Defense%20Systems-red)](https://github.com/nikhilkrishnanek2002-cpu/Cognitive-Electronic-Warfare)
[![Research Maturity](https://img.shields.io/badge/Research-IEEE--Style-blue)](file:///home/nikhil/.gemini/antigravity/brain/70677bdf-4680-48ed-a57d-694fef015183/ieee_contribution.md)
[![Audit Status](https://img.shields.io/badge/Audit-Formal-green)](file:///home/nikhil/.gemini/antigravity/brain/70677bdf-4680-48ed-a57d-694fef015183/audit_report.md)

## Executive Summary
**PHOENIX-RADAR** is an advanced Cognitive Electronic Warfare (EW) framework designed to degrade the tracking performance of agile, software-defined radar threats. By integrating **Explainable Reinforcement Learning (RL)** with a parameter-accurate **Digital Radio Frequency Memory (DRFM)** simulation suite, the system provides automated, closed-loop adaptation of countermeasure strategies.

Unlike legacy systems limited by static "Mission Data Files," PHOENIX-RADAR observes the hostile electromagnetic spectrum, classifies agility patterns, and evolves its technique selection loop—achieving a **simulated 0.3% Probability of Detection** against AESA-mode emitters in randomized test scenarios.

---

## 🏗️ System Architecture: The Cognitive OODA Loop
The architecture follows a modular, low-latency processing pipeline optimized for the micro-second timing constraints of electronic combat.

```mermaid
graph LR
    subgraph "SIGINT Front-End"
        A["Intercept (RF)"] --> B["Feature Extraction"]
    end
    subgraph "Cognitive Core"
        B -- "State S" --> C["Classifier"]
        C -- "Threat Vector" --> D["Explainable Q-Agent"]
    end
    subgraph "Command & Control"
        D -- "Rationale" --> E["HITL Authorization"]
        E -- "Execute A" --> F["DRFM Backend"]
    end
    F -- "Outcome" --> D
```

### Core Subsystems:
- **ELINT Feature Extractor**: Normalizes raw pulse parameters (PRI, PW, BW) into discrete tactical states.
- **Explainable Q-Agent**: A tabular RL model selecting from noise, deceptive (RGPO/VGPO), and hybrid techniques.
- **DRFM Effector**: Phase-coherent synthesizer that induces spatial and temporal errors in the threat radar's tracking filter.
- **Tactical Dashboard**: A web-based command interface providing real-time neural path analysis and engagement metrics.

---

## 🔬 Methodology & High-Fidelity RL
The intelligence layer utilizes a **Q-Learning** framework tuned for defense-specific constraints.

### Reward Function Formulation
The agent optimizes a multi-objective reward ($R$) to balance mission effectiveness with platform safety:
$$ R = w_{range} \cdot E_{induced} - w_{detect} \cdot P_{detect} - w_{lpi} \cdot \sigma_{ext} $$
- **$E_{induced}$**: Induced range/velocity error (Track Break).
- **$P_{detect}$**: Residual detection probability at target receiver.
- **$\sigma_{ext}$**: Jammer radiation intensity (LPI constraint).

### Explainability Mandate (XAI)
To meet the rigorous audit standards of military deployment, every decision is accompanied by a **"Strategic Rationale."** The system traces the Q-value deltas to explain its tactical intent, ensuring the human operator remains in the loop (HITL) for all active transmissions.

---

## 📊 Performance Evaluation (500-Trial Study)
A statistically valid comparison of No Jamming, Static Jamming, and Cognitive AI was conducted across 500 randomized tactical trials.

| Metric | No Jamming | Static Baseline | **Cognitive AI** |
| :--- | :---: | :---: | :---: |
| **Prob. of Detection ($P_d$)** | 95.7% | 5.3% | **0.3%** |
| **Track Break Rate** | 89.2% | 100.0% | **100.0%** |
| **Avg. Range Error** | 30.4m | 196.6m | **249.6m** |
| **Avg. Engagement Time** | 8.5s | 1.5s | **1.2s** |

> [!IMPORTANT]
> **Key Finding**: Cognitive AI achieves a **27% higher range error** than static methods with a **20% faster convergence time**, effectively neutralizing threats before they can establish fire-control lock.

---

## 🛡️ Engineering Rigor & Safety
Built for "Mission Critical" reliability, the codebase adheres to defense-grade software standards:
- **Zero-Pickle Security**: All model persistence is handled via JSON to prevent arbitrary code execution vulnerabilities.
- **Emergency Safeguards**: Integrated "Master Silence" and input validation layers protect against sensor-driven edge cases.
- **Centralized Tactical Config**: Decoupling of behavioral logic from tactical parameters (frequencies, power levels) for ease of ELINT auditing.

---

## 📑 Technical Documentation
For a deeper dive into the engineering specifics, review the following artifacts:
- **[IEEE Research Contribution](file:///home/nikhil/.gemini/antigravity/brain/70677bdf-4680-48ed-a57d-694fef015183/ieee_contribution.md)**: Formal methodology and mathematical justification.
- **[Failure Mode & Effect Analysis (FMEA)](file:///home/nikhil/.gemini/antigravity/brain/70677bdf-4680-48ed-a57d-694fef015183/failure_deep_dive.md)**: Addressing agile threats and adversarial EW.
- **[Ablation Study](file:///home/nikhil/.gemini/antigravity/brain/70677bdf-4680-48ed-a57d-694fef015183/ablation_study.md)**: Individual component contribution analysis.

---
*Developed for advanced research at the intersection of Photonics, AI, and Electronic Warfare.*
