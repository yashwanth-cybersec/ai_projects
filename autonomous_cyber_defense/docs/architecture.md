# Architecture Design Doc — Autonomous Cyber Defense AI System

This document outlines the architectural specifications and design decisions for the Multi-Agent Autonomous Cyber Defense platform.

## Architecture Diagram

The system employs a decentralized, cooperative multi-agent model orchestrated by a central scheduler:

```mermaid
graph TD
    Monitor[System Monitor Agent] -->|Reads Telemetry| DB[(SQLite Database)]
    Monitor -->|Sends Connections & Health| Rules[Rule Detector Agent]
    Monitor -->|Sends Connections| Graph[Attack Path Graph Agent]
    Monitor -->|Sends System Metrics| ML[ML Anomaly Agent]
    
    Rules -->|Alert Data & Risk| Fusion[Risk Fusion Engine]
    ML -->|Outlier Signals| Fusion
    Graph -->|Graph Pivoting Alerts| Fusion
    
    Fusion -->|Fused Risk Score| Responder[State Responder Agent]
    Responder -->|State Transitions & Actions| Memory[(JSON Memory + SQLite Logs)]
    Responder -->|Executes Rules| Firewall[Simulated Firewall Controller]
```

---

## Agent Roles & Modules

### 1. System Monitor Agent (`monitor.py`)
- **Responsibility**: Observes the environment.
- **Implementation**: Utilizes `psutil` to collect low-level OS telemetry (processes, TCP/UDP sockets, system CPU/RAM). Provides a standardized logging stream adapter.

### 2. Rule-Based Detector Agent (`detector.py`)
- **Responsibility**: Identifies known threat patterns using static rules.
- **Implementation**: Compares process filenames against malicious blacklists, checks for connections to non-standard ports (e.g. 4444 reverse shell, 9999 backdoor), and analyzes logs for rapid failed authentications (brute-force).

### 3. ML Anomaly Agent (`detector.py`)
- **Responsibility**: Identifies zero-day behavior patterns that diverge from system baseline.
- **Implementation**: Implements an unsupervised `Isolation Forest` (scikit-learn). It dynamically trains on normal historical metrics logged to SQLite. By treating CPU, RAM, connection counts, and process numbers as a multi-dimensional space, it isolates outlier states.

### 4. Attack Path Graph Agent (`analyzer.py`)
- **Responsibility**: Conducts network topology relationship analysis.
- **Implementation**: Translates active connection states into a directed graph in `NetworkX`. It calculates **degree centrality** to find node hubs (port-scanning or lateral infection targets) and flags processes establishing many outbound connections to identify pivoting or exfiltration.

### 5. Risk Fusion Engine (`responder.py`)
- **Responsibility**: Consolidates heterogeneous agent inputs into a single risk vector.
- **Implementation**: Computes a weighted average of alert metrics. Weight bias is configurable to balance false positives vs. critical detection sensitivity.

### 6. State Responder Agent (`responder.py`)
- **Responsibility**: Translates risk metrics into defensive actions.
- **Implementation**: Functions as a state machine managing state escalations:
  - `MONITOR`: Standard observational state.
  - `BLOCK_IP`: Suspend incoming/outgoing traffic to suspicious external nodes.
  - `BLOCK_NETWORK`: Isolate network interfaces (ethernet/WiFi) to prevent wider subnet infection.
  Actions are executed via simulated, fully auditable CLI commands (Windows Firewall/netsh command syntaxes).

### 7. Memory & Telemetry Engine (`memory.py`)
- **Responsibility**: Manage short-term and long-term state.
- **Implementation**:
  - **SQLite Database**: Long-term database. Keeps track of historical telemetry for ML training and audits.
  - **JSON State Memory**: High-speed volatile memory tracking active risk values and blocked entities. Includes a **time-based mathematical decay algorithm** ($Risk_{t} = Risk_{t-1} \times \lambda^{n}$) to ensure safe automatic recovery of blocked nodes when threats subside.
