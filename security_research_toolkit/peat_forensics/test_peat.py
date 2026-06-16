import unittest
from forensics_engine import PEATForensicEngine

class TestPEATForensics(unittest.TestCase):
    def setUp(self):
        self.engine = PEATForensicEngine()

    def test_parse_and_analyze_maps(self):
        # Simulated /proc/<pid>/maps containing several structural vulnerabilities
        mock_maps = (
            "00400000-00452000 r-xp 00000000 08:02 173821      /bin/iot_client\n"
            "00652000-00655000 rwxp 00052000 08:02 173821      /bin/iot_client\n"
            "01a2f000-01a50000 rwxp 00000000 00:00 0           [heap]\n"  # Vulnerability: Executable Heap (rwx)
            "7f61a2f0-7f61b3f0 r-xp 00000000 00:00 0           \n"         # Vulnerability: Anonymous Executable segment (r-xp)
            "7fff5620-7fff5635 rwxp 00000000 00:00 0           [stack]\n" # Vulnerability: Executable Stack (rwx)
        )

        segments = self.engine.parse_maps(mock_maps)
        self.assertEqual(len(segments), 5)

        findings = self.engine.analyze_segments(segments)
        categories = [f["category"] for f in findings]

        # Verify findings are catalogued correctly
        self.assertIn("EXECUTABLE_STACK", categories)
        self.assertIn("EXECUTABLE_HEAP", categories)
        self.assertIn("ANONYMOUS_EXECUTION", categories)
        self.assertIn("WRITE_EXECUTE_VIOLATION", categories)

        print(f"\n--- PEAT Maps Forensic Findings (Total: {len(findings)}) ---")
        for finding in findings:
            print(f"[{finding['severity']}] {finding['category']}: {finding['description']}")

    def test_shellcode_scanning(self):
        # x86 Shellcode mock dump
        x86_payload = b"\x90\x90\x90\x31\xc0\x50\x68\x2f\x2f\x73\x68\x68\x2f\x62\x69\x6e\x90\x90"
        findings_x86 = self.engine.scan_memory_dump(x86_payload, arch="x86")
        self.assertEqual(len(findings_x86), 1)
        self.assertEqual(findings_x86[0]["category"], "SHELLCODE_DETECTED")
        self.assertEqual(findings_x86[0]["details"], "Intel x86 execve /bin/sh")

        # ARM Shellcode mock dump
        arm_payload = b"\x90\x90\x01\x30\x8f\xe2\x13\xff\x2f\xe1\x78\x46\x0c\x27\x01\xdf\x90\x90"
        findings_arm = self.engine.scan_memory_dump(arm_payload, arch="ARM")
        self.assertEqual(len(findings_arm), 1)
        self.assertEqual(findings_arm[0]["category"], "SHELLCODE_DETECTED")
        self.assertEqual(findings_arm[0]["details"], "ARM Thumb execve /bin/sh")

        # MIPS Shellcode mock dump
        mips_payload = b"\x90\x90\x24\x06\x06\x06\x24\x05\x05\x05\x24\x04\x04\x04\x0c\x90\x90"
        findings_mips = self.engine.scan_memory_dump(mips_payload, arch="MIPS")
        self.assertEqual(len(findings_mips), 1)
        self.assertEqual(findings_mips[0]["category"], "SHELLCODE_DETECTED")
        self.assertEqual(findings_mips[0]["details"], "MIPS shellcode /bin/sh")

        print("\n--- PEAT Shellcode Search Output ---")
        print(f"x86 Shellcode Match at: 0x{findings_x86[0]['offset']:02X}")
        print(f"ARM Shellcode Match at: 0x{findings_arm[0]['offset']:02X}")
        print(f"MIPS Shellcode Match at: 0x{findings_mips[0]['offset']:02X}")

    def test_misplaced_elf_header(self):
        # Raw bytes simulating a heap segment where an ELF executable is reflectively loaded at offset 0x10
        mock_memory_dump = b"\x90" * 16 + b"\x7fELF" + b"\x01\x01\x01" + b"\x90" * 100
        findings = self.engine.scan_memory_dump(mock_memory_dump, arch="x86")
        
        categories = [f["category"] for f in findings]
        self.assertIn("MISPLACED_ELF_HEADER", categories)
        
        elf_finding = [f for f in findings if f["category"] == "MISPLACED_ELF_HEADER"][0]
        self.assertEqual(elf_finding["offset"], 16)
        print(f"\nMisplaced ELF Header detected successfully at offset {elf_finding['offset']}!")

if __name__ == "__main__":
    unittest.main()
