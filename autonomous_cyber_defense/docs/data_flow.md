# Data Flow Documentation — Autonomous Cyber Defense AI System

This document maps out the precise data pipelines, processing steps, and transition dynamics of the cyber defense platform.

---

## 1. Telemetry Collection Flow

Every 5 seconds, the central orchestrator initiates a data collection step:

```
+--------------------------------------------------------------+
|                    System Monitor Agent                      |
+------------------------------+-------------------------------+
                               |
            Queries OS (psutil) & reads log buffers
                               |
                               v
+------------------------------+-------------------------------+
|                       Structured Data                        |
|                                                              |
|   1. Socket Lists (L_IP, L_Port, R_IP, R_Port, Status, PID)  |
|   2. Process Maps (PID -> Process Name)                      |
|   3. Health Metrics (CPU%, Memory%, ConnCount, ProcCount)     |
+------------------------------+-------------------------------+
                               |
                               +-----------------------+
                               |                       |
                               v                       v
                      [Logged to SQLite]     [Passed to Detectors]
```

---

## 2. Detection & Analysis Flow

When data arrives in the detection layer, it is processed concurrently by three distinct agents:

```
                     +---------------------------------------+
                     |            Telemetry Input            |
                     +-------------------+-------------------+
                                         |
               +-------------------------+-------------------------+
               |                         |                         |
               v                         v                         v
   +-----------+-----------+ +-----------+-----------+ +-----------+-----------+
   |   Rule-Based Detector | |  ML Anomaly Detector  | | Attack Path Analyzer  |
   +-----------+-----------+ +-----------+-----------+ +-----------+-----------+
   | Checks against list:  | | Feature Vector:       | | Maps socket data into |
   | - Process name matches| | [CPU, RAM, Conns, Pids| | Directed Graph in     |
   | - Backdoor port conn  | |                       | | NetworkX.             |
   | - Brute force logs    | | Isolation Forest      | |                       |
   |                       | | Predicts anomaly (-1) | | Runs Degree Centrality|
   +-----------+-----------+ +-----------+-----------+ +-----------+-----------+
               |                         |                         |
               v                         v                         v
      [Rule alerts, risk]       [Anomaly flag, risk]      [Graph alerts, risk]
               |                         |                         |
               +-------------------------+-------------------------+
                                         |
                                         v
                     +-------------------+-------------------+
                     |          Risk Fusion Engine           |
                     | Fuses: R*w1 + A*w2 + G*w3 (Cap 1.0)   |
                     +-------------------+-------------------+
                                         |
                                         v
                                 [Fused Risk Score]
```

---

## 3. Decision & Remediation Flow

Based on the fused risk score, the system checks state escalation and manages mitigation:

```
                      +--------------------------------------+
                      |          Fused Risk Score            |
                      +------------------+-------------------+
                                         |
                                         v
                      +------------------+-------------------+
                      |           State Machine              |
                      +------------------+-------------------+
                                         |
       +---------------------------------+---------------------------------+
       |                                 |                                 |
       v [Risk >= 0.85]                  v [Risk >= 0.60]                  v [Risk < 0.60]
+------+---------------+          +------+---------------+          +------+---------------+
|    BLOCK_NETWORK     |          |       BLOCK_IP       |          |       MONITOR        |
+------+---------------+          +------+---------------+          +------+---------------+
| Isolate interface    |          | Block malicious IPs  |          | Normal observation   |
| (Simulate Wi-Fi/     |          | (Simulate Firewall   |          | Runs Time Decay      |
| Ethernet disconnect) |          | Rule execution)      |          | Cooldown checks      |
+----------------------+          +----------------------+          +----------------------+
```

---

## 4. Time-Decay and Cooldown Flow

To prevent permanent blocking of resources due to historical spikes, the memory decays:

1. **Cycle Start**: Calculates time elapsed ($\Delta t$) since the last decay.
2. **Apply Decay Factor**: If $\Delta t \ge 5$ seconds, decays the risk:
   $$Risk_{new} = Risk_{old} \times (0.85)^{\frac{\Delta t}{5}}$$
3. **Evaluate Demotion**: If the decayed risk score falls below $0.60$, the system performs a cooldown recovery:
   - Removes simulated firewall rules.
   - Restores mock network interface adapters.
   - Transition state to `MONITOR`.
4. **Persist State**: Saves update parameters to `persistent_memory.json` and database logs.
