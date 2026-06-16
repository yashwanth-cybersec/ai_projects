import os

# Base Directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# Database and Memory Paths
DB_PATH = os.path.join(DATA_DIR, "defense_telemetry.db")
MEMORY_JSON_PATH = os.path.join(DATA_DIR, "persistent_memory.json")

# Monitoring Configuration
MONITOR_INTERVAL_SECONDS = 5  # Polling interval

# Rule-Based Detection Thresholds
MAX_CONN_PER_IP_WINDOW = 30  # Max network connections from a single IP within a window
SUSPICIOUS_PORTS = {4444, 5555, 6666, 7777, 8888, 9999}  # Known common reverse shell / backdoor ports
UNAUTHORIZED_PROCESS_NAMES = {"nc", "netcat", "nmap", "mimikatz", "hydra", "john"}

# Machine Learning Configuration
ML_TRAINING_MIN_SAMPLES = 50  # Minimum samples of normal behavior before training ML
ML_CONTAMINATION = 0.05       # Proportion of outliers in the data set
ML_MODEL_PATH = os.path.join(DATA_DIR, "anomaly_model.pkl")

# Risk Fusion and Memory Decay Settings
DECAY_FACTOR = 0.85          # Multiplier applied to previous risk score per interval
RISK_THRESHOLD_BLOCK_IP = 0.60
RISK_THRESHOLD_BLOCK_NET = 0.85
WEIGHT_RULE_ALERT = 0.40
WEIGHT_ANOMALY_ALERT = 0.35
WEIGHT_GRAPH_ALERT = 0.25
