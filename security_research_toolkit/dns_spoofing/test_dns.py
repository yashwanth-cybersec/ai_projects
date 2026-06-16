import unittest
import time
from dns_detector import DNSSpoofDetector

class TestDNSSpoofDetector(unittest.TestCase):
    def setUp(self):
        # Initialize detector with customized thresholds for test simulation
        self.detector = DNSSpoofDetector(time_window_seconds=1.0, rtt_threshold_ms=4.0)

    def test_normal_dns_flow(self):
        print("\n--- Test Normal DNS Flow ---")
        now = time.time()
        
        # 1. Query packet
        q_packet = {
            "timestamp": now,
            "direction": "query",
            "txid": 0x1234,
            "query_name": "google.com",
            "src_ip": "192.168.1.5",
            "dest_ip": "8.8.8.8"
        }
        
        # 2. Response packet (Normal RTT and DNSSEC verified)
        r_packet = {
            "timestamp": now + 0.015, # 15ms RTT
            "direction": "response",
            "txid": 0x1234,
            "query_name": "google.com",
            "response_ips": ["142.250.190.46"],
            "src_ip": "8.8.8.8",
            "dest_ip": "192.168.1.5",
            "rtt": 15.0,
            "dnssec_ad": True
        }

        alerts = self.detector.process_packet(q_packet)
        self.assertEqual(len(alerts), 0)
        
        alerts = self.detector.process_packet(r_packet)
        self.assertEqual(len(alerts), 0, f"Expected no alerts, but got {alerts}")
        print("Normal DNS resolution processed without warnings.")

    def test_dns_spoof_duplicate_response(self):
        print("\n--- Test DNS Spoofing: Duplicate Response ---")
        now = time.time()
        
        # Authenticated query
        self.detector.process_packet({
            "timestamp": now,
            "direction": "query",
            "txid": 0xAAAA,
            "query_name": "bank.com",
            "src_ip": "192.168.1.5"
        })

        # Inject response 1 (Legitimate resolver response)
        resp1 = {
            "timestamp": now + 0.020, # 20ms
            "direction": "response",
            "txid": 0xAAAA,
            "query_name": "bank.com",
            "response_ips": ["1.1.1.1"],
            "rtt": 20.0,
            "dnssec_ad": True
        }
        
        # Inject response 2 (Spoofed racing packet - duplicate TXID, different IP, fast RTT)
        resp2 = {
            "timestamp": now + 0.002, # 2ms RTT (arrived very quickly)
            "direction": "response",
            "txid": 0xAAAA,
            "query_name": "bank.com",
            "response_ips": ["66.66.66.66"], # Malicious IP
            "rtt": 2.0,
            "dnssec_ad": False
        }

        # Process spoofed fast response first
        alerts_spoof = self.detector.process_packet(resp2)
        # RTT check flags this because RTT = 2ms (< 4ms threshold)
        self.assertEqual(len(alerts_spoof), 1)
        self.assertEqual(alerts_spoof[0]["type"], "DNS_RTT_ANOMALY")

        # Process late legitimate response second
        alerts_conflict = self.detector.process_packet(resp1)
        # Conflict check flags this because it's a duplicate response for (0xAAAA, bank.com)
        # with different IPs within the 1-second window.
        self.assertEqual(len(alerts_conflict), 1)
        self.assertEqual(alerts_conflict[0]["type"], "DNS_DUPLICATE_TXID_CONFLICT")
        
        print(f"Detected RTT Anomaly: {alerts_spoof[0]['description']}")
        print(f"Detected Collision Alert: {alerts_conflict[0]['description']}")

    def test_dnssec_validation_check(self):
        print("\n--- Test DNSSEC validation alert ---")
        now = time.time()
        resp = {
            "timestamp": now + 0.010,
            "direction": "response",
            "txid": 0xBBBB,
            "query_name": "secure-site.gov",
            "response_ips": ["5.5.5.5"],
            "rtt": 10.0,
            "dnssec_ad": False,        # Missing DNSSEC validation
            "dnssec_required": True    # Expected DNSSEC
        }
        alerts = self.detector.process_packet(resp)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["type"], "DNSSEC_VALIDATION_MISSING")
        print(f"Missing DNSSEC Flag Alert: {alerts[0]['description']}")

    def test_entropy_analysis(self):
        print("\n--- Test TXID Shannon Entropy Analysis ---")
        # 1. Sequential (Predictable) generator
        seq_packets = [{"txid": i} for i in range(20)]
        result_seq = self.detector.analyze_entropy_of_stream(seq_packets)
        self.assertTrue(result_seq["is_predictable"])
        print(f"Predictable Generator Result: Entropy={result_seq['entropy']:.2f}, Predictable={result_seq['is_predictable']}")

        # 2. High-Entropy (Randomized) generator
        import random
        random.seed(42)
        rand_packets = [{"txid": random.randint(1, 65535)} for _ in range(50)]
        result_rand = self.detector.analyze_entropy_of_stream(rand_packets)
        self.assertFalse(result_rand["is_predictable"])
        print(f"Secure Generator Result: Entropy={result_rand['entropy']:.2f}, Predictable={result_rand['is_predictable']}")

if __name__ == "__main__":
    unittest.main()
