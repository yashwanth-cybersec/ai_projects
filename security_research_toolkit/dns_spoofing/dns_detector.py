import time
import math
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("DNS-Detector")

class DNSSpoofDetector:
    def __init__(self, time_window_seconds=2.0, rtt_threshold_ms=5.0):
        self.time_window = time_window_seconds
        self.rtt_threshold = rtt_threshold_ms
        self.active_queries = {} # key: (transaction_id, query_name) -> list of query_packet_meta
        self.historical_responses = {} # key: (transaction_id, query_name) -> list of response_packet_meta

    def calculate_txid_entropy(self, txids):
        """
        Calculates Shannon Entropy of a list of Transaction IDs (TXIDs).
        Low entropy indicates predictable sequence generators (vulnerable to spoofing).
        """
        if not txids:
            return 0.0
        
        freq = {}
        for x in txids:
            freq[x] = freq.get(x, 0) + 1
            
        entropy = 0.0
        total = len(txids)
        for count in freq.values():
            p = count / total
            entropy -= p * math.log2(p)
            
        return entropy

    def process_packet(self, packet):
        """
        Processes a packet dictionary representing a DNS transaction.
        Fields:
          - timestamp: float
          - direction: "query" or "response"
          - txid: int (16-bit)
          - query_name: str
          - response_ips: list of str
          - src_ip: str
          - dest_ip: str
          - rtt: float (round trip time in ms, for responses)
          - dnssec_ad: bool (Authenticated Data flag)
        """
        alerts = []
        txid = packet.get("txid")
        query_name = packet.get("query_name", "").lower()
        direction = packet.get("direction")
        timestamp = packet.get("timestamp", time.time())

        if not txid or not query_name:
            return alerts

        key = (txid, query_name)

        if direction == "query":
            if key not in self.active_queries:
                self.active_queries[key] = []
            self.active_queries[key].append(packet)
            
        elif direction == "response":
            # Check for DNS Spoofing Signatures:
            # 1. Duplicate responses for the same Query + Transaction ID (Race condition response)
            if key in self.historical_responses:
                prev_responses = self.historical_responses[key]
                for prev in prev_responses:
                    # If the response addresses differ, it's a conflict
                    if set(prev.get("response_ips", [])) != set(packet.get("response_ips", [])):
                        # Time delta check
                        time_diff = abs(timestamp - prev.get("timestamp"))
                        if time_diff <= self.time_window:
                            alerts.append({
                                "type": "DNS_DUPLICATE_TXID_CONFLICT",
                                "severity": "CRITICAL",
                                "description": (
                                    f"DNS Spoofing detected! Duplicate responses for domain '{query_name}' "
                                    f"with same Transaction ID (0x{txid:04X}) returned different IP records: "
                                    f"{prev.get('response_ips')} vs {packet.get('response_ips')} within {time_diff:.4f}s."
                                ),
                                "query_name": query_name,
                                "txid": txid
                            })
            
            # 2. RTT Anomaly: Spoofed packets are injected without processing delay
            # If the response returns suspiciously fast (e.g. < 1ms or significantly lower than average)
            rtt = packet.get("rtt")
            if rtt is not None and rtt < self.rtt_threshold:
                alerts.append({
                    "type": "DNS_RTT_ANOMALY",
                    "severity": "HIGH",
                    "description": (
                        f"DNS Response for '{query_name}' (TXID: 0x{txid:04X}) arrived with anomalous "
                        f"Round-Trip Time ({rtt:.2f}ms). Typical network threshold is {self.rtt_threshold}ms."
                    ),
                    "query_name": query_name,
                    "txid": txid
                })

            # 3. DNSSEC Verification failure check
            # AD (Authenticated Data) represents that data has been validated by recursive resolver via DNSSEC
            dnssec_ad = packet.get("dnssec_ad", False)
            if not dnssec_ad and packet.get("dnssec_required", False):
                alerts.append({
                    "type": "DNSSEC_VALIDATION_MISSING",
                    "severity": "MEDIUM",
                    "description": (
                        f"DNSSEC validation missing for domain '{query_name}'. "
                        f"The resolver returned response without Authenticated Data (AD) flag."
                    ),
                    "query_name": query_name,
                    "txid": txid
                })

            # Store response for future conflict analysis
            if key not in self.historical_responses:
                self.historical_responses[key] = []
            self.historical_responses[key].append(packet)

        return alerts

    def analyze_entropy_of_stream(self, packets):
        """
        Analyzes a batch of DNS packets to flag predictability of DNS Transaction IDs.
        We check the Shannon entropy of the differences between consecutive TXIDs
        (which detects linear/sequential increments or static values).
        """
        txids = [p.get("txid") for p in packets if p.get("txid") is not None]
        if len(txids) < 10:
            return None # Insufficient data size
            
        # Calculate differences (modulo 65536 for 16-bit integers)
        diffs = [(txids[i] - txids[i-1]) % 65536 for i in range(1, len(txids))]
        
        entropy = self.calculate_txid_entropy(diffs)
        is_low = entropy < 3.0  # predictable sequence (differences are constant/redundant)
        
        return {
            "entropy": entropy,
            "is_predictable": is_low,
            "description": f"Shannon Entropy of TXID diffs: {entropy:.2f}. " + ("Predictable TXID sequence (High spoofing risk)" if is_low else "Secure TXID distribution.")
        }
