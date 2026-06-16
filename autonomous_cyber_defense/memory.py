import sqlite3
import json
import os
import time
from datetime import datetime
from config import DB_PATH, MEMORY_JSON_PATH, DECAY_FACTOR

class TelemetryDatabase:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Connections telemetry table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS connections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                local_ip TEXT,
                local_port INTEGER,
                remote_ip TEXT,
                remote_port INTEGER,
                pid INTEGER,
                proc_name TEXT,
                status TEXT
            )
        """)
        
        # System status / performance metrics
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                cpu_percent REAL,
                memory_percent REAL,
                num_connections INTEGER,
                num_processes INTEGER
            )
        """)

        # Alerts logging table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                alert_type TEXT,
                source_agent TEXT,
                severity TEXT,
                description TEXT,
                risk_score REAL
            )
        """)
        
        # State log for responder actions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS responder_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                action_type TEXT,
                target TEXT,
                previous_state TEXT,
                new_state TEXT,
                details TEXT
            )
        """)
        
        conn.commit()
        conn.close()

    def log_connections(self, conn_list):
        timestamp = datetime.utcnow().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        for c in conn_list:
            cursor.execute("""
                INSERT INTO connections (timestamp, local_ip, local_port, remote_ip, remote_port, pid, proc_name, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (timestamp, c.get('local_ip'), c.get('local_port'), c.get('remote_ip'), 
                  c.get('remote_port'), c.get('pid'), c.get('proc_name'), c.get('status')))
        conn.commit()
        conn.close()

    def log_metrics(self, cpu_percent, memory_percent, num_connections, num_processes):
        timestamp = datetime.utcnow().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO system_metrics (timestamp, cpu_percent, memory_percent, num_connections, num_processes)
            VALUES (?, ?, ?, ?, ?)
        """, (timestamp, cpu_percent, memory_percent, num_connections, num_processes))
        conn.commit()
        conn.close()

    def log_alert(self, alert_type, source_agent, severity, description, risk_score):
        timestamp = datetime.utcnow().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO alerts (timestamp, alert_type, source_agent, severity, description, risk_score)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (timestamp, alert_type, source_agent, severity, description, risk_score))
        conn.commit()
        conn.close()

    def log_responder_action(self, action_type, target, previous_state, new_state, details):
        timestamp = datetime.utcnow().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO responder_actions (timestamp, action_type, target, previous_state, new_state, details)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (timestamp, action_type, target, previous_state, new_state, details))
        conn.commit()
        conn.close()

    def get_recent_connections(self, limit=1000):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM connections 
            ORDER BY timestamp DESC LIMIT ?
        """, (limit,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows


class PersistentMemory:
    def __init__(self, memory_path=MEMORY_JSON_PATH):
        self.memory_path = memory_path
        self.memory = self._load_memory()

    def _load_memory(self):
        if os.path.exists(self.memory_path):
            try:
                with open(self.memory_path, 'r') as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "current_risk_score": 0.0,
            "blocked_ips": {},          # IP -> timestamp_blocked
            "blocked_networks": False,
            "ip_risk_history": {},      # IP -> risk_value
            "last_decay_time": time.time(),
            "state": "MONITOR"          # Current Escalation State
        }

    def save_memory(self):
        try:
            with open(self.memory_path, 'w') as f:
                json.dump(self.memory, f, indent=4)
        except Exception as e:
            print(f"Error saving persistent memory: {e}")

    def decay_risk_scores(self):
        now = time.time()
        elapsed = now - self.memory.get("last_decay_time", now)
        # Apply time-based decay (decay factor is applied every 5 seconds)
        intervals = int(elapsed / 5)
        if intervals > 0:
            decay = DECAY_FACTOR ** intervals
            self.memory["current_risk_score"] = max(0.0, self.memory["current_risk_score"] * decay)
            
            # Decay IP-specific risk history
            updated_ip_risk = {}
            for ip, score in self.memory.get("ip_risk_history", {}).items():
                new_score = score * decay
                if new_score > 0.01:
                    updated_ip_risk[ip] = new_score
            self.memory["ip_risk_history"] = updated_ip_risk
            self.memory["last_decay_time"] = now
            self.save_memory()

    def update_ip_risk(self, ip, score_increment):
        self.decay_risk_scores()
        ip_risk = self.memory["ip_risk_history"].get(ip, 0.0)
        self.memory["ip_risk_history"][ip] = min(1.0, ip_risk + score_increment)
        
        # Overall risk accumulates based on IP risk increase
        self.memory["current_risk_score"] = min(1.0, self.memory["current_risk_score"] + score_increment * 0.5)
        self.save_memory()

    def add_blocked_ip(self, ip):
        self.memory["blocked_ips"][ip] = time.time()
        self.save_memory()

    def set_state(self, state):
        self.memory["state"] = state
        self.save_memory()
