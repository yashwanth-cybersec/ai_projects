import time
import logging
from config import MONITOR_INTERVAL_SECONDS, ML_TRAINING_MIN_SAMPLES
from memory import TelemetryDatabase, PersistentMemory
from monitor import SystemMonitor
from detector import RuleBasedDetector, MLAnomalyDetector
from analyzer import AttackPathAnalyzer
from responder import RiskFusionEngine, StateResponder

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Orchestrator")

class DefenseOrchestrator:
    def __init__(self):
        logger.info("Initializing Autonomous Cyber Defense AI System Agents...")
        self.db = TelemetryDatabase()
        self.memory = PersistentMemory()
        
        self.monitor = SystemMonitor()
        self.rules_detector = RuleBasedDetector()
        self.ml_detector = MLAnomalyDetector()
        self.graph_analyzer = AttackPathAnalyzer()
        
        self.fusion_engine = RiskFusionEngine()
        self.responder = StateResponder()

    def check_ml_training(self):
        """
        Periodically checks if the ML model is trained. If not, queries database 
        and trains it when sufficient baseline metrics are logged.
        """
        if not self.ml_detector.model:
            # Query recent system metrics
            conn = self.db.get_recent_connections(limit=200) # just checking if database has records
            # Let's read metrics from the sqlite DB
            import sqlite3
            from config import DB_PATH
            db_conn = sqlite3.connect(DB_PATH)
            db_conn.row_factory = sqlite3.Row
            cursor = db_conn.cursor()
            cursor.execute("SELECT cpu_percent, memory_percent, num_connections, num_processes FROM system_metrics")
            rows = [dict(r) for r in cursor.fetchall()]
            db_conn.close()

            if len(rows) >= ML_TRAINING_MIN_SAMPLES:
                logger.info(f"Retrieved {len(rows)} system metric records. Triggering ML Model training...")
                self.ml_detector.train(rows)

    def run_once(self, mock_logs=None):
        """
        Executes a single cycle of the monitoring and defense loop.
        """
        logger.info("--- Beginning Defense Execution Cycle ---")
        
        # 1. Decay previous memory risk scores (adds context time-decay behavior)
        self.memory.decay_risk_scores()

        # 2. Gather active system connections and health metrics
        connections = self.monitor.get_active_connections()
        health = self.monitor.get_system_health()

        logger.info(f"Telemetry Collected: {len(connections)} connections, CPU: {health['cpu_percent']}%, RAM: {health['memory_percent']}%")

        # Log to Database
        self.db.log_connections(connections)
        self.db.log_metrics(
            cpu_percent=health['cpu_percent'],
            memory_percent=health['memory_percent'],
            num_connections=health['num_connections'],
            num_processes=health['num_processes']
        )

        # 3. Check and handle ML training baseline
        self.check_ml_training()

        # 4. Trigger Detection Agents
        # A. Rule-based inspection
        rule_alerts = self.rules_detector.inspect_connections(connections)
        
        # Parse logs (inject mock logs if provided by test script)
        log_events = self.monitor.scan_log_sources(mock_logs)
        rule_alerts.extend(self.rules_detector.inspect_logs(log_events))

        # B. Machine Learning Anomaly Detection
        ml_anomaly = self.ml_detector.predict_anomaly(health)
        
        # C. Graph-based topology inspection (NetworkX)
        graph_alerts = self.graph_analyzer.analyze_lateral_movement(connections)

        # 5. Log Alerts in DB
        for alert in rule_alerts:
            self.db.log_alert(alert["type"], "RuleBasedDetector", alert["severity"], alert["description"], alert["risk_score"])
        if ml_anomaly:
            self.db.log_alert("METRIC_ANOMALY", "MLAnomalyDetector", "MEDIUM", "System performance signature is anomalous compared to baseline.", 0.50)
        for alert in graph_alerts:
            self.db.log_alert(alert["type"], "AttackPathAnalyzer", alert["severity"], alert["description"], alert["risk_score"])

        # 6. Risk Fusion & Evaluation
        fused_risk = self.fusion_engine.calculate_aggregate_risk(
            rule_alerts=rule_alerts,
            ml_anomaly=ml_anomaly,
            graph_alerts=graph_alerts
        )

        # 7. Coordinate Stateful Response Escalation
        current_state = self.responder.evaluate_and_respond(
            fused_score=fused_risk,
            rule_alerts=rule_alerts,
            graph_alerts=graph_alerts,
            memory=self.memory,
            db=self.db
        )

        logger.info(f"Cycle completed. System State: {current_state}, Global Risk: {self.memory.memory.get('current_risk_score'):.2f}")
        return current_state

    def start_loop(self):
        """
        Starts the continuous monitoring loop, running every 5 seconds.
        """
        logger.info(f"Starting Defense loop (Interval: {MONITOR_INTERVAL_SECONDS}s). Press Ctrl+C to terminate.")
        try:
            while True:
                self.run_once()
                time.sleep(MONITOR_INTERVAL_SECONDS)
        except KeyboardInterrupt:
            logger.info("Defense loop terminated by user. Shutting down agents.")

if __name__ == "__main__":
    orchestrator = DefenseOrchestrator()
    orchestrator.start_loop()
