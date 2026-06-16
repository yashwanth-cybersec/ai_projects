# Interview Q&A Preparation — Autonomous Cyber Defense AI System

This guide provides answers to common architectural and engineering questions about the Autonomous Cyber Defense project, tailored for AI agent developer and cybersecurity interviews.

---

### Q1: Why did you design this as a Multi-Agent system instead of a single monolithic monitoring script?
**Answer**: 
A monolithic script tightly couples system observation, detection logic, analysis, and response. In contrast, a Multi-Agent architecture decouples these roles into specialized, autonomous actors (Monitor, Rule-based Detector, ML-based Anomaly Detector, Graph Analyzer, and State Responder) which communicate asynchronously via telemetry database and persistent state tables. This yields several benefits:
- **Scalability**: Individual agents can be distributed or run in separate threads/containers.
- **Resilience**: If the ML Anomaly agent fails or encounters a dependency error, the Rule-based and Graph-based agents continue to protect the system.
- **Maintainability**: New detection rules, ML models, or response actions can be implemented inside a single agent file without modifying the core system orchestrator.

---

### Q2: Why did you choose Isolation Forest for the Machine Learning Anomaly Detection agent?
**Answer**:
We chose `Isolation Forest` for several key reasons:
1. **Unsupervised Nature**: In cyber defense, malicious anomaly patterns are rarely labeled, and normal baselines change. Isolation Forest does not require labeled training data.
2. **Efficiency**: Isolation Forest isolates anomalies by randomly partitioning features. Since anomalies require fewer splits to isolate than normal points, they appear closer to the root of the decision trees. This yields an $O(n)$ time complexity which is highly efficient for real-time edge processing.
3. **No Distribution Assumptions**: Unlike statistical methods (e.g. Z-score) that assume data is normally distributed, Isolation Forest works on multi-dimensional non-linear feature spaces, allowing it to capture complex relationships between CPU spikes, RAM usage, process spawning, and network connections.

---

### Q3: How does the NetworkX graph agent detect lateral movement? Why degree centrality?
**Answer**:
The `AttackPathAnalyzer` builds a directed graph of system connections where processes and IP addresses are nodes, and active network connections are edges.
- **Degree Centrality**: Represents the fraction of nodes connected to a target node. An IP address or local process node showing high degree centrality indicates it is communicating with many distinct endpoints. In security terms, this flags a process performing a port scan, or an external IP performing a brute-force sweep.
- **Lateral Pivot Detection**: If a process node (e.g., a system utility or web explorer process) initiates outbound edges to multiple distinct IP nodes in the subnet, the agent flags this as a lateral pivot or potential data exfiltration.

---

### Q4: Explain the risk fusion logic and the persistent decay memory. Why is decay necessary?
**Answer**:
- **Risk Fusion**: Telemetry alert scores from different agents are normalized and fused using a weighted average: 
  $$FusedRisk = (RuleAlert \times 0.40) + (MLAnomaly \times 0.35) + (GraphAlert \times 0.25)$$
- **Decay Memory**: We maintain a persistent memory of the risk state. At each 5-second interval, the active risk score decays using a multiplier $\lambda = 0.85$:
  $$Risk_{t} = Risk_{t-1} \times 0.85$$
- **Why Decay is Vital**: In cybersecurity, high-traffic spikes (e.g., backup runs or sudden developer activities) can trigger false positives. Without decay, once the system escalates to `BLOCK_IP` or `BLOCK_NETWORK`, it would remain locked down forever until manual intervention. Time-decay allows short-term security warnings to fade naturally if no further suspicious signals are received, enabling the system to cool down and recover back to the `MONITOR` state automatically.

---

### Q5: How do you prevent the system from executing destructive commands or locking you out during a false positive?
**Answer**:
1. **Separation of Execution and Simulation**: The responder logs the exact CLI commands (such as `netsh` or Windows Firewall rules) to the SQLite audit log but does not execute destructive network overrides directly unless explicitly toggled in production.
2. **Local Address Whitelisting**: The monitoring and responder agents explicitly filter out localhost (`127.0.0.1`), local subnet masks, and critical gateways from block lists to ensure basic diagnostic capabilities are never severed.
3. **Graceful Demotion (Cooldown)**: Because of the decay system, the moment the threat activity ceases, the state responder executes reverse commands (unblocking IPs, enabling interfaces) to restore normal system operations automatically.
