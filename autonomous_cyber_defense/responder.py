import logging
from config import (
    RISK_THRESHOLD_BLOCK_IP,
    RISK_THRESHOLD_BLOCK_NET,
    WEIGHT_RULE_ALERT,
    WEIGHT_ANOMALY_ALERT,
    WEIGHT_GRAPH_ALERT
)

logger = logging.getLogger("Responder")

class RiskFusionEngine:
    def __init__(self):
        pass

    def calculate_aggregate_risk(self, rule_alerts, ml_anomaly, graph_alerts):
        """
        Calculates a fused risk score based on rule-based alerts, ML anomalies,
        and NetworkX graph topology alerts.
        Uses a max-pooling approach with agreement bonuses.
        """
        rule_score = max([a.get("risk_score", 0.0) for a in rule_alerts]) if rule_alerts else 0.0
        ml_score = 0.50 if ml_anomaly else 0.0
        graph_score = max([a.get("risk_score", 0.0) for a in graph_alerts]) if graph_alerts else 0.0

        # Base risk is the maximum of any single engine
        base_risk = max(rule_score, ml_score, graph_score)
        
        # Agreement bonus: if multiple systems flag issues, risk increases
        active_detectors = sum([1 for s in [rule_score, ml_score, graph_score] if s > 0.0])
        bonus = 0.10 * (active_detectors - 1) if active_detectors > 1 else 0.0
        
        fused_score = min(1.0, base_risk + bonus)
        return fused_score


class StateResponder:
    def __init__(self):
        pass

    def evaluate_and_respond(self, fused_score, rule_alerts, graph_alerts, memory, db):
        """
        State Machine: MONITOR -> BLOCK_IP -> BLOCK_NETWORK
        Evaluates risk score and triggers automated escalations.
        """
        # Read current state
        current_state = memory.memory.get("state", "MONITOR")
        logger.info(f"Evaluating response. Current State: {current_state}. Fused Risk Score: {fused_score:.2f}")

        # Update risk score in memory (accumulates, but gets decayed in decay cycle)
        memory.memory["current_risk_score"] = max(fused_score, memory.memory.get("current_risk_score", 0.0))

        # Collect target IPs from alerts
        target_ips = set()
        for alert in rule_alerts + graph_alerts:
            ip = alert.get("target_ip")
            if ip and ip != "127.0.0.1" and ip != "0.0.0.0":
                target_ips.add(ip)

        new_state = current_state

        # Escalation logic
        if memory.memory["current_risk_score"] >= RISK_THRESHOLD_BLOCK_NET:
            new_state = "BLOCK_NETWORK"
        elif memory.memory["current_risk_score"] >= RISK_THRESHOLD_BLOCK_IP:
            new_state = "BLOCK_IP"
        else:
            new_state = "MONITOR"

        # State transition handling
        if new_state != current_state:
            logger.warning(f"STATE TRANSITION: {current_state} -> {new_state}")
            db.log_responder_action(
                action_type="STATE_TRANSITION",
                target="SYSTEM",
                previous_state=current_state,
                new_state=new_state,
                details=f"Fused risk score {fused_score:.2f} triggered state transition."
            )
            memory.set_state(new_state)

        # Execute actions based on the active state
        if new_state == "BLOCK_IP":
            for ip in target_ips:
                if ip not in memory.memory.get("blocked_ips", {}):
                    self._execute_block_ip(ip, memory, db)
                    
        elif new_state == "BLOCK_NETWORK":
            if not memory.memory.get("blocked_networks", False):
                self._execute_block_network(memory, db)

        elif new_state == "MONITOR":
            # If we transitioned back to MONITOR, we can unblock items (cooldown state)
            if memory.memory.get("blocked_ips") or memory.memory.get("blocked_networks"):
                self._execute_cooldown_recovery(memory, db)

        memory.save_memory()
        return new_state

    def _execute_block_ip(self, ip, memory, db):
        """
        Executes firewall block command for a target IP (simulated/auditable).
        """
        logger.error(f"[MITIGATION] BLOCKING IP: {ip}")
        
        # Log simulated command that a security engineer would audit
        cmd = f'netsh advfirewall firewall add rule name="DEFENSE_BLOCK_{ip}" dir=in action=block remoteip={ip}'
        logger.info(f"[SHELL COMMAND EXECUTION SIMULATED]: {cmd}")
        
        memory.add_blocked_ip(ip)
        db.log_responder_action(
            action_type="BLOCK_IP",
            target=ip,
            previous_state=memory.memory.get("state"),
            new_state=memory.memory.get("state"),
            details=f"Simulated command: {cmd}"
        )

    def _execute_block_network(self, memory, db):
        """
        Executes full network isolation (simulated/auditable).
        """
        logger.error("[MITIGATION] ISOLATING ENTIRE NETWORK INTERFACE")
        
        # Log simulated commands
        cmd1 = 'netsh interface set interface name="Ethernet" admin=disabled'
        cmd2 = 'netsh interface set interface name="Wi-Fi" admin=disabled'
        logger.info(f"[SHELL COMMAND EXECUTION SIMULATED]: {cmd1} && {cmd2}")
        
        memory.memory["blocked_networks"] = True
        db.log_responder_action(
            action_type="BLOCK_NETWORK",
            target="ALL_INTERFACES",
            previous_state=memory.memory.get("state"),
            new_state="BLOCK_NETWORK",
            details=f"Simulated commands: {cmd1} | {cmd2}"
        )

    def _execute_cooldown_recovery(self, memory, db):
        """
        Restores network and clears blocked IPs when system risk decays to normal levels.
        """
        logger.info("[RECOVERY] System risk has decayed. Restoring configurations.")
        
        # Unblock IPs
        for ip in list(memory.memory.get("blocked_ips", {}).keys()):
            cmd = f'netsh advfirewall firewall delete rule name="DEFENSE_BLOCK_{ip}"'
            logger.info(f"[RECOVERY SIMULATED]: {cmd}")
            db.log_responder_action(
                action_type="UNBLOCK_IP",
                target=ip,
                previous_state=memory.memory.get("state"),
                new_state=memory.memory.get("state"),
                details=f"Simulated command: {cmd}"
            )
        memory.memory["blocked_ips"] = {}

        # Restore network
        if memory.memory.get("blocked_networks", False):
            cmd1 = 'netsh interface set interface name="Ethernet" admin=enabled'
            cmd2 = 'netsh interface set interface name="Wi-Fi" admin=enabled'
            logger.info(f"[RECOVERY SIMULATED]: {cmd1} && {cmd2}")
            db.log_responder_action(
                action_type="RESTORE_NETWORK",
                target="ALL_INTERFACES",
                previous_state=memory.memory.get("state"),
                new_state="MONITOR",
                details=f"Simulated commands: {cmd1} | {cmd2}"
            )
            memory.memory["blocked_networks"] = False
        
        memory.save_memory()
