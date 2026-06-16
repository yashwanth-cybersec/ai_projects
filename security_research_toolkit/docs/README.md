# Security Research Toolkit — PEAT, DNS Spoofing Detection, Steganography

A collection of cybersecurity research, forensics, and data security tools in Python, showcasing IoT memory forensics, network packet analysis, and steganographic credential protection.

## Toolkit Components

### 1. PEAT (Process Extraction & Analysis Toolkit) (`peat_forensics/`)
A forensic analysis engine that inspects simulated Linux `/proc/<pid>/maps` virtual memory maps and raw process dumps for IoT architectures (ARM, MIPS, x86). It detects:
- W^X policy violations (segments both writable and executable).
- Executable stack and heap segments (common shellcode injection targets).
- Anonymous executable segments.
- Misplaced ELF headers or architectural shellcode payloads in memory dumps.

### 2. DNS Spoofing Detector (`dns_spoofing/`)
A passive DNS flow and log analyzer. It checks for DNS race conditions and injection attempts by inspecting:
- Duplicate transaction ID responses with conflicting IP resolutions (race-condition attacks).
- RTT anomalies (spoofed packets arriving suspiciously faster than authoritative responses).
- DNSSEC AD (Authenticated Data) status for spoofing targets.
- Shannon Entropy values of DNS transaction ID sequences (predictability scoring).

### 3. LSB Steganography Tool (`steganography/`)
A secure utility to hide sensitive credentials, access keys, or configuration strings in the Least Significant Bits (LSB) of PNG images. Features:
- Symmetric XOR encryption seeded by a password-based SHA-256 keystream generator.
- Custom EOF delimiters to prevent corrupted data leaks.
- Lossless PNG processing using the Pillow library.

---

## Installation & Setup

1. **Install Python 3.8+**.
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Verification Test Suite

Each tool contains its own independent test suite checking all heuristics and edge cases:

- **Run PEAT Forensics Test**:
  ```bash
  python -m unittest peat_forensics/test_peat.py
  ```
- **Run DNS Spoofing Detection Test**:
  ```bash
  python -m unittest dns_spoofing/test_dns.py
  ```
- **Run Steganography Test**:
  ```bash
  python -m unittest steganography/test_stego.py
  ```
