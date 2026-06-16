import os
import pickle
import numpy as np
import logging
from sklearn.ensemble import IsolationForest
from config import (
    SUSPICIOUS_PORTS, 
    UNAUTHORIZED_PROCESS_NAMES, 
    MAX_CONN_PER_IP_WINDOW,
    ML_CONTAMINATION,
    ML_MODEL_PATH,
    ML_TRAINING_MIN_SAMPLES
)

logger = logging.getLogger("Detector")

class RuleBasedDetector:
    def __init__(self):
        pass

    def inspect_connections(self, connections):
        """
        Inspects active connections against rules.
        """
        alerts = []
        ip_counts = {}

        for conn in connections:
            remote_ip = conn.get("remote_ip")
            remote_port = conn.get("remote_port")
            proc_name = conn.get("proc_name", "").lower()

            if not remote_ip:
                continue

            # 1. Check for suspicious process name
            for bad_proc in UNAUTHORIZED_PROCESS_NAMES:
                if bad_proc in proc_name:
                    alerts.append({
                        "type": "SUSPICIOUS_PROCESS",
                        "severity": "HIGH",
                        "description": f"Suspicious tool '{conn.get('proc_name')}' (PID: {conn.get('pid')}) running network socket.",
                        "target_ip": remote_ip,
                        "risk_score": 0.70
                    })

            # 2. Suspicious Port Rule (e.g., standard reverse shells)
            if remote_port in SUSPICIOUS_PORTS:
                alerts.append({
                    "type": "SUSPICIOUS_PORT",
                    "severity": "CRITICAL",
                    "description": f"Process '{conn.get('proc_name')}' connected to suspicious port {remote_port} on {remote_ip}.",
                    "target_ip": remote_ip,
                    "risk_score": 0.75
                })

            # Track IP connection count to detect port scanning or DoS signatures
            ip_counts[remote_ip] = ip_counts.get(remote_ip, 0) + 1

        # 3. Connection Count / Port Scan Rule
        for ip, count in ip_counts.items():
            if count > MAX_CONN_PER_IP_WINDOW:
                alerts.append({
                    "type": "CONNECTION_FLOOD",
                    "severity": "HIGH",
                    "description": f"Host {ip} has high connection count ({count} active connections). Potential scan or flood.",
                    "target_ip": ip,
                    "risk_score": 0.65
                })

        return alerts

    def inspect_logs(self, log_events):
        """
        Scans simulated/system logs for anomalous activities.
        """
        alerts = []
        failed_login_ips = {}

        for event in log_events:
            event_type = event.get("event_type")  # e.g., "login_failed", "privilege_escalation"
            source_ip = event.get("source_ip", "0.0.0.0")
            msg = event.get("message", "")

            if event_type == "login_failed":
                failed_login_ips[source_ip] = failed_login_ips.get(source_ip, 0) + 1
                if failed_login_ips[source_ip] >= 5:
                    alerts.append({
                        "type": "BRUTE_FORCE",
                        "severity": "MEDIUM",
                        "description": f"Multiple failed login attempts ({failed_login_ips[source_ip]}) from IP {source_ip}.",
                        "target_ip": source_ip,
                        "risk_score": 0.6
                    })
            elif event_type == "privilege_escalation":
                alerts.append({
                    "type": "PRIVILEGE_ESCALATION",
                    "severity": "HIGH",
                    "description": f"Suspicious privilege escalation warning: {msg}",
                    "target_ip": source_ip,
                    "risk_score": 0.75
                })

        return alerts


class MLAnomalyDetector:
    def __init__(self, model_path=ML_MODEL_PATH):
        self.model_path = model_path
        self.model = self._load_model()

    def _load_model(self):
        if os.path.exists(self.model_path):
            try:
                with open(self.model_path, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                logger.error(f"Failed to load Isolation Forest model: {e}")
        return None

    def train(self, training_data):
        """
        Trains the Isolation Forest model using normal system behavior telemetry.
        Expects a list of dictionaries with cpu_percent, memory_percent, num_connections, num_processes.
        """
        if len(training_data) < ML_TRAINING_MIN_SAMPLES:
            logger.info(f"Insufficient training samples ({len(training_data)}/{ML_TRAINING_MIN_SAMPLES}). Postponing training.")
            return False

        # Extract features
        X = np.array([
            [
                d.get("cpu_percent", 0.0),
                d.get("memory_percent", 0.0),
                d.get("num_connections", 0.0),
                d.get("num_processes", 0.0)
            ]
            for d in training_data
        ])

        logger.info(f"Training Isolation Forest with {len(X)} samples.")
        self.model = IsolationForest(contamination=ML_CONTAMINATION, random_state=42)
        self.model.fit(X)

        # Save model
        try:
            with open(self.model_path, 'wb') as f:
                pickle.dump(self.model, f)
            logger.info("Machine learning model saved successfully.")
            return True
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
            return False

    def predict_anomaly(self, current_metrics):
        """
        Predicts if current system telemetry is anomalous.
        Returns: True if anomalous, False if normal, None if model not trained.
        """
        if not self.model:
            return None

        # Prepare metrics array
        x = np.array([[
            current_metrics.get("cpu_percent", 0.0),
            current_metrics.get("memory_percent", 0.0),
            current_metrics.get("num_connections", 0.0),
            current_metrics.get("num_processes", 0.0)
        ]])

        # Prediction: -1 is outlier/anomaly, 1 is inlier/normal
        prediction = self.model.predict(x)[0]
        is_anomaly = (prediction == -1)
        
        if is_anomaly:
            # Calculate anomaly score (distance from decision boundary; lower scores are more anomalous)
            score = self.model.score_samples(x)[0]
            logger.warning(f"ML Anomaly detected! Decision score: {score:.4f}")
            
        return is_anomaly
