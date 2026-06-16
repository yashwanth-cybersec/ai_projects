# Architecture Design Doc — Security Research Toolkit

This document defines the architectural components and module interactions of the modular Security Research Toolkit.

---

## Modular Framework Structure

The toolkit contains three decoupled security engines:

```mermaid
graph TD
    subgraph PEAT Forensics Engine
        MapsParser[Memory Maps Parser] -->|Creates segments| SegmentAnalyzer[Segment Risk Analyzer]
        MemScanner[Memory Dump Scanner] -->|Scans bytes| SignatureEngine[Shellcode / ELF Header Signature DB]
    end
    
    subgraph DNS Spoofing Detector
        PacketReceiver[Packet / Log Entry Intake] -->|Saves state| QueryCache[Query/Response Cache]
        QueryCache -->|Checks duplicate TXIDs| ConflictDetector[Conflict & RTT Analyzer]
        PacketReceiver -->|Aggregates TXIDs| EntropyEngine[Shannon Entropy Analyzer]
    end
    
    subgraph Steganography Utility
        KeyGen[SHA-256 Keystream Gen] -->|Creates keystream| XORCipher[XOR Payload Encryptor]
        XORCipher -->|Bit string| LSBEncoder[LSB Pixel Masking Engine]
        LSBEncoder -->|Writes RGB PNG| OutputPNG[Lossless PNG File]
    end
```

---

## Engine Architectural Detail

### 1. PEAT Forensics Engine (`peat_forensics/`)
Designed to automate memory analysis for low-resource IoT devices (e.g. smart routers, IPCams running ARM or MIPS):
- **Memory Maps Parser**: Translates `/proc/<pid>/maps` lines into structured `MemoryMapSegment` objects.
- **Segment Risk Analyzer**: Flags segments failing classic security models (such as W^X execution protection) or marking stack and heap regions as executable.
- **Memory Dump Scanner**: Performs linear search on process dump byte arrays matching:
  - Misplaced ELF header signatures (`\x7fELF`) inside volatile dynamic heap areas.
  - Multi-architecture machine instruction signatures (x86, ARM, MIPS shellcode constructs) to detect in-memory malware loads.

### 2. DNS Spoofing Detector (`dns_spoofing/`)
Performs stateful, out-of-order analysis of DNS UDP transaction streams:
- **Query/Response State Cache**: Tracks active query identifiers mapping `(transaction_id, query_name)` to their source timestamp.
- **RTT Comparator**: Measures difference in timestamps between query sending and response receipt. Spoofed local-subnet injected responses arrive faster than actual WAN round-trip latency.
- **Duplicate TXID Analyzer**: Detects race conditions. Flags when multiple response packets matching the same request details occur within a short window, carrying conflicting IP mappings.
- **Entropy Engine**: Evaluates sequence quality. Predictable sequences of transaction IDs (low Shannon Entropy) indicate poorly designed UDP networking stacks that are highly vulnerable to blind spoofing attacks.

### 3. Steganography Utility (`steganography/`)
Implements secure Least Significant Bit (LSB) message hiding in losslessly compressed 24-bit PNG files:
- **Keystream Generator**: Seeks a password and constructs an infinite byte keystream using sequential hash blocks ($Digest_{i} = SHA256(Password \mathbin{\Vert} i)$).
- **XOR Cipher**: Combines payload bytes with the generated keystream, encrypting the message prior to embedding.
- **LSB Pixel Masker**: Iterates over image pixels, setting the lowest bit of the Red, Green, and Blue subpixels to the payload bits. Appends a terminator string (`##STEGO_EOF##`) to ensure exact extraction size.
