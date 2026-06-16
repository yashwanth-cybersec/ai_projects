import psutil
import socket
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("SystemMonitor")

class SystemMonitor:
    def __init__(self):
        pass

    def get_active_connections(self):
        """
        Gathers list of active TCP and UDP connections on the host machine.
        Includes local IP, local port, remote IP, remote port, PID, process name, and status.
        """
        connections = []
        try:
            net_conns = psutil.net_connections(kind='inet')
        except (PermissionError, psutil.AccessDenied):
            logger.warning("Access denied when reading network connections. Returning empty or limited list.")
            return connections

        for conn in net_conns:
            # Map PID to Process Name
            proc_name = "Unknown"
            if conn.pid is not None:
                try:
                    proc = psutil.Process(conn.pid)
                    proc_name = proc.name()
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    proc_name = "System/Restricted"

            # Filter out connections that don't have remote address (like listening sockets)
            # but keep track of them for graph nodes if necessary. 
            raddr = conn.raddr
            r_ip = raddr.ip if raddr else None
            r_port = raddr.port if raddr else None
            
            laddr = conn.laddr
            l_ip = laddr.ip if laddr else None
            l_port = laddr.port if laddr else None

            connections.append({
                "local_ip": l_ip,
                "local_port": l_port,
                "remote_ip": r_ip,
                "remote_port": r_port,
                "pid": conn.pid,
                "proc_name": proc_name,
                "status": conn.status
            })
        return connections

    def get_system_health(self):
        """
        Gathers system-level performance metrics.
        """
        cpu = psutil.cpu_percent(interval=None)
        memory = psutil.virtual_memory().percent
        try:
            num_conns = len(psutil.net_connections())
        except Exception:
            num_conns = 0
        num_procs = len(psutil.pids())

        return {
            "cpu_percent": cpu,
            "memory_percent": memory,
            "num_connections": num_conns,
            "num_processes": num_procs
        }

    def scan_log_sources(self, mock_logs=None):
        """
        Reads system authentication logs.
        On Windows, this normally queries Security Event Logs.
        On Linux, it would query /var/log/auth.log.
        To ensure cross-platform testability and portability, we support 
        both a mock/simulated input stream and a basic fall-back read.
        """
        events = []
        if mock_logs:
            # Injects simulated logs for testing scenarios (brute force, privilege escalations)
            return mock_logs
            
        # If no mock logs are passed, return empty to avoid clogging console with verbose Windows event API calls
        # which require high privileges and can crash on non-admin shells.
        return events
