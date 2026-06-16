# Data Flow Documentation — Security Research Toolkit

This document mapping details the pipelines, data inputs, transformations, and output channels of each engine in the Security Research Toolkit.

---

## 1. PEAT Forensic Engine Data Flow

The PEAT engine consumes process metadata and raw bytes to return structured warning telemetry:

```
[Target Process / Maps Log] ----> [PEATForensicEngine.parse_maps()]
                                             |
                                             v
                             [Array of MemoryMapSegment Objects]
                                             |
                                  (Check perms & paths)
                                             |
                                             v
                             [PEATForensicEngine.analyze_segments()]
                                             |
                                             v
                             [Heuristic Alerts (Stack/Heap RX)]

[Raw Process Core Dump] ---------> [PEATForensicEngine.scan_memory_dump()]
                                             |
                                   (Matches byte sequences)
                                             |
                                             v
                             [Malicious Shellcode / ELF Alerts]
```

---

## 2. DNS Spoofing Detector Data Flow

The detector statefully evaluates streams of DNS transactions:

```
  [DNS Packet Input Stream]
              |
              +---> [Process Packet Meta] 
              |         |
              |         +---> (Query) ----> [Store in active_queries cache]
              |         |
              |         +---> (Response) -> [Compare with historical_responses cache]
              |                                 |
              |                                 +---> [Check Duplicate TXID + Conflict IP] ---> [Alert]
              |                                 +---> [Measure RTT < 4.0ms threshold] ---------> [Alert]
              |                                 +---> [Check DNSSEC AD flag == False] ---------> [Alert]
              |
              +---> [Evaluate Stream Entropy] ---> [Calculate Shannon Entropy] ---> [Low Entropy Alert]
```

---

## 3. LSB Steganography Data Flow

The stego engine processes message hiding and retrieval using password cryptography:

### Encoding Flow
```
[Secret Text] + [EOF Terminator] 
       |
       v
[Payload Bytes] <--- XOR Cipher ---> [SHA-256 password keystream]
                           |
                           v
                   [Encrypted Bytes]
                           |
                   (Convert to bits)
                           v
                   [Stream of bits] 
                           |
                           v
    [Input PNG] ----> [LSB Pixel Replacement] ----> [Output PNG]
```

### Decoding Flow
```
    [Encoded PNG] ----> [Extract LSB from RGB subpixels]
                                     |
                                     v
                             [Accumulated Bits]
                                     |
                             (Pack into bytes)
                                     v
                             [Encrypted Bytes]
                                     |
                               XOR Decrypt <--- [SHA-256 password keystream]
                                     |
                                     v
                             [Decrypted Bytes]
                                     |
                        (Checks for EOF delimiter)
                                     |
                                     v
                             [Extracted Text]
```
