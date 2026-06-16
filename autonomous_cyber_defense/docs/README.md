# Autonomous Cyber Defense AI System — Multi-Agent AI Platform

An orchestrated, graph-based multi-agent cyber defense platform written in Python. The system monitors system telemetry, identifies potential threat vectors using rule-based metrics, machine learning anomaly detection (Isolation Forest), and NetworkX attack path analysis, and triggers stateful escalation and simulated mitigations.

## Features

- **System Monitoring Agent (`monitor.py`)**: Continuously polls active processes, network connections, and system metrics (via `psutil`) every 5 seconds.
- **Rule-Based Detection Agent (`detector.py`)**: Matches live connections/processes against predefined rules (suspicious port connections, blacklisted processes, log brute-forcing).
- **ML Anomaly Detection Agent (`detector.py`)**: Uses `scikit-learn`'s `Isolation Forest` trained dynamically on baseline telemetry to catch zero-day system performance anomalies.
- **Graph-Based Attack Path Analyzer (`analyzer.py`)**: Constructs a connection topology using `NetworkX` to detect pivoting, scanning, or high-centrality command-and-control hubs.
- **Layered Risk Fusion & Stateful Responder (`responder.py`)**: Combines risk inputs using custom weights, updates JSON state memory with time-based decay, and executes state transitions (`MONITOR` $\rightarrow$ `BLOCK_IP` $\rightarrow$ `BLOCK_NETWORK`).
- **Telemetry Storage (`memory.py`)**: Persists metric series, alert logs, and responder actions in SQLite, and short-term state vectors in JSON.

---

## Installation & Setup

1. **Prerequisites**: Ensure Python 3.8+ is installed on your machine.
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Project

### Execute the Autonomous Orchestrator Loop
Start the main orchestrator loop to poll and defend the system in real-time:
```bash
python main.py
```

### Run the Simulated Threat Suite
Run the unit test framework to verify the complete multi-agent feedback loop, including baseline model training, rule triggers, NetworkX graph pivoting alerts, risk decay, and cooling down transitions:
```bash
python -m unittest test_defense_system.py
```
