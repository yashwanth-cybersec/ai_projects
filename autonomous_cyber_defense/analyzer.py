import networkx as nx
import logging

logger = logging.getLogger("AttackAnalyzer")

class AttackPathAnalyzer:
    def __init__(self, degree_threshold=5):
        self.degree_threshold = degree_threshold

    def build_network_graph(self, connections):
        """
        Builds a directed graph representing the active connection topology.
        Nodes are either Process Names (prefixed with 'proc:') or IP Addresses (prefixed with 'ip:').
        Edges show data flow.
        """
        G = nx.DiGraph()

        for conn in connections:
            local_ip = conn.get("local_ip")
            remote_ip = conn.get("remote_ip")
            proc_name = conn.get("proc_name", "Unknown")

            if not remote_ip or not local_ip:
                continue

            node_proc = f"proc:{proc_name}"
            node_remote = f"ip:{remote_ip}"

            # Add nodes
            G.add_node(node_proc, type="process", label=proc_name)
            G.add_node(node_remote, type="ip", label=remote_ip)

            # Add directed edge showing process talking to remote IP
            if G.has_edge(node_proc, node_remote):
                G[node_proc][node_remote]['weight'] += 1
            else:
                G.add_edge(node_proc, node_remote, weight=1)

        return G

    def analyze_lateral_movement(self, connections):
        """
        Analyzes the network topology graph using centrality measurements
        to detect scanning hubs or lateral pivoting attempts.
        """
        alerts = []
        if not connections:
            return alerts

        G = self.build_network_graph(connections)
        
        # 1. Degree Centrality (detecting scanning or C2 hubs)
        try:
            centrality = nx.degree_centrality(G)
        except Exception as e:
            logger.error(f"Failed to calculate degree centrality: {e}")
            return alerts

        # Identify nodes acting as hubs
        for node, val in centrality.items():
            # In degree centrality, value is fraction of nodes connected to this node.
            # Let's count the actual degree (number of neighbors)
            degree = G.degree(node)
            if degree > self.degree_threshold:
                node_type = G.nodes[node].get("type", "unknown")
                label = G.nodes[node].get("label", node)
                
                alerts.append({
                    "type": "HIGH_CENTRALITY_HUB",
                    "severity": "HIGH",
                    "description": f"Graph node '{label}' ({node_type}) behaves as a high-degree hub (Degree: {degree}). Potential scanning or pivoting.",
                    "target_ip": label if node_type == "ip" else None,
                    "risk_score": 0.75
                })

        # 2. Pivot Detection: Processes communicating with multiple IPs
        for node in G.nodes():
            if G.nodes[node].get("type") == "process":
                # Out-edges represent external targets
                out_edges = G.out_edges(node)
                if len(out_edges) >= 4:
                    proc_name = G.nodes[node].get("label")
                    alerts.append({
                        "type": "LATERAL_PIVOT",
                        "severity": "HIGH",
                        "description": f"Process '{proc_name}' is talking to {len(out_edges)} distinct external hosts. Potential pivot or data exfiltration.",
                        "target_ip": None,
                        "risk_score": 0.75
                    })

        return alerts
