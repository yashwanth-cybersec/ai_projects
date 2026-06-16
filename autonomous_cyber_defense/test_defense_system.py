import os
import time
import sqlite3
import shutil
import unittest
from config import DB_PATH, MEMORY_JSON_PATH, ML_MODEL_PATH
from main import DefenseOrchestrator

class TestAutonomousCyberDefense(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Backup existing database and memory files if they exist to prevent disruption
        cls.backups = {}
        for path in [DB_PATH, MEMORY_JSON_PATH, ML_MODEL_PATH]:
            if os.path.exists(path):
                cls.backups[path] = path + ".backup"
                shutil.copyfile(path, path + ".backup")

    @classmethod
    def tearDownClass(cls):
        # Restore backups
        for original, backup in cls.backups.items():
            if os.path.exists(backup):
                shutil.copyfile(backup, original)
                os.remove(backup)

    def setUp(self):
        # Remove active files for a clean slate test
        for path in [DB_PATH, MEMORY_JSON_PATH, ML_MODEL_PATH]:
            if os.path.exists(path):
                try:
                    os.remove(path)
                except PermissionError:
                    pass

        self.orchestrator = DefenseOrchestrator()

    def test_complete_defense_flow(self):
        print("\n=== STARTING INTEGRATED DEFENSE SYSTEM TEST ===")

        # 1. Populate the database with "Normal" system metrics to train the ML Anomaly Detector
        print("\n[Step 1] Populating database with 60 normal system baseline samples...")
        db_conn = sqlite3.connect(DB_PATH)
        cursor = db_conn.cursor()
        timestamp = "2026-06-16T12:00:00.000000"
        
        # Insert baseline: CPU around 5-15%, Memory around 40-50%, 15 connections, 80 processes
        for i in range(60):
            cursor.execute("""
                INSERT INTO system_metrics (timestamp, cpu_percent, memory_percent, num_connections, num_processes)
                VALUES (?, ?, ?, ?, ?)
            """, (timestamp, 10.0 + (i % 5), 45.0 + (i % 3), 15, 80))
        db_conn.commit()
        db_conn.close()

        # 2. Verify and train ML model
        print("\n[Step 2] Training ML Anomaly Detector on baseline data...")
        self.orchestrator.check_ml_training()
        self.assertIsNotNone(self.orchestrator.ml_detector.model, "ML Model failed to train and load.")
        print("ML Model trained and loaded successfully!")

        # 3. Test Normal Cycle
        print("\n[Step 3] Running system cycle under normal conditions...")
        # Mock normal active connections to isolate from host network noise
        mock_normal_connections = [
            {"local_ip": "127.0.0.1", "local_port": 8000, "remote_ip": "127.0.0.1", "remote_port": 53200, "pid": 1000, "proc_name": "python.exe", "status": "ESTABLISHED"},
            {"local_ip": "192.168.1.15", "local_port": 443, "remote_ip": "142.250.190.46", "remote_port": 443, "pid": 2000, "proc_name": "chrome.exe", "status": "ESTABLISHED"}
        ]
        self.orchestrator.monitor.get_active_connections = lambda: mock_normal_connections
        self.orchestrator.monitor.get_system_health = lambda: {"cpu_percent": 10.0, "memory_percent": 45.0, "num_connections": 15, "num_processes": 80}
        
        state = self.orchestrator.run_once()
        self.assertEqual(state, "MONITOR", f"Expected MONITOR state, but got {state}")
        
        # 4. Inject Rule-Based Threat (Suspicious connection to Reverse Shell Port 4444)
        print("\n[Step 4] Injecting malicious Rule-Based Threat (Reverse shell on port 4444)...")
        # Override active connections to contain a threat
        mock_connections = [
            {
                "local_ip": "192.168.1.15",
                "local_port": 53210,
                "remote_ip": "185.220.101.5",
                "remote_port": 4444, # Suspicious reverse shell port
                "pid": 9999,
                "proc_name": "nc.exe", # Suspicious process
                "status": "ESTABLISHED"
            }
        ]
        
        # Patch the monitor to return our threat connections and normal metrics
        self.orchestrator.monitor.get_active_connections = lambda: mock_connections
        self.orchestrator.monitor.get_system_health = lambda: {"cpu_percent": 10.0, "memory_percent": 45.0, "num_connections": 15, "num_processes": 80}
        
        state = self.orchestrator.run_once()
        self.assertEqual(state, "BLOCK_IP", f"Expected state BLOCK_IP, but got {state}")
        self.assertIn("185.220.101.5", self.orchestrator.memory.memory["blocked_ips"], "IP should be blocked in memory")
        print("Rule-based threat detected! State correctly escalated to BLOCK_IP.")

        # 5. Inject High risk log event (Privilege Escalation attempt) & Multi-IP Lateral Pivot (Graph alert)
        print("\n[Step 5] Injecting Log Bruteforce + Multi-IP Lateral movement topology...")
        mock_connections = [
            {"local_ip": "192.168.1.15", "local_port": 5510, "remote_ip": "10.0.0.2", "remote_port": 80, "pid": 111, "proc_name": "explorer.exe", "status": "ESTABLISHED"},
            {"local_ip": "192.168.1.15", "local_port": 5511, "remote_ip": "10.0.0.3", "remote_port": 80, "pid": 111, "proc_name": "explorer.exe", "status": "ESTABLISHED"},
            {"local_ip": "192.168.1.15", "local_port": 5512, "remote_ip": "10.0.0.4", "remote_port": 80, "pid": 111, "proc_name": "explorer.exe", "status": "ESTABLISHED"},
            {"local_ip": "192.168.1.15", "local_port": 5513, "remote_ip": "10.0.0.5", "remote_port": 80, "pid": 111, "proc_name": "explorer.exe", "status": "ESTABLISHED"},
        ]
        mock_logs = [
            {"event_type": "privilege_escalation", "source_ip": "10.0.0.9", "message": "Root permission granted to unauthorized user."}
        ]
        self.orchestrator.monitor.get_active_connections = lambda: mock_connections
        self.orchestrator.monitor.get_system_health = lambda: {"cpu_percent": 10.0, "memory_percent": 45.0, "num_connections": 15, "num_processes": 80}
        
        state = self.orchestrator.run_once(mock_logs=mock_logs)
        self.assertEqual(state, "BLOCK_NETWORK", f"Expected state BLOCK_NETWORK, but got {state}")
        self.assertTrue(self.orchestrator.memory.memory["blocked_networks"], "Network should be isolated in memory")
        print("NetworkX graph pivot and privilege logs detected! State correctly escalated to BLOCK_NETWORK.")

        # 6. Test Time-Decay & Cooldown Recovery
        print("\n[Step 6] Simulating time decay cooldown and threat recovery...")
        # Simulate time passing by fast forwarding the last decay time
        self.orchestrator.memory.memory["last_decay_time"] = time.time() - 30 # 30 seconds ago (6 cycles of decay)
        self.orchestrator.memory.memory["current_risk_score"] = 0.90 # force high risk
        
        # Reset connections to clean state
        self.orchestrator.monitor.get_active_connections = lambda: []
        self.orchestrator.monitor.get_system_health = lambda: {"cpu_percent": 10.0, "memory_percent": 45.0, "num_connections": 15, "num_processes": 80}
        
        # Run orchestrator cycle which will run decay first
        state = self.orchestrator.run_once()
        print(f"Decayed global risk score: {self.orchestrator.memory.memory['current_risk_score']:.2f}")
        
        # Let's decay it further down to 0.0
        self.orchestrator.memory.memory["last_decay_time"] = time.time() - 100
        state = self.orchestrator.run_once()
        self.assertEqual(state, "MONITOR", f"Expected system to recover to MONITOR state, but got {state}")
        self.assertFalse(self.orchestrator.memory.memory["blocked_networks"], "Network block should be cleared")
        self.assertEqual(len(self.orchestrator.memory.memory["blocked_ips"]), 0, "Blocked IPs list should be cleared")
        print("System successfully cooled down and recovered to MONITOR state automatically!")

if __name__ == "__main__":
    unittest.main()
