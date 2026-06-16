# Interview Q&A Preparation — Security Research Toolkit

This guide provides answers to technical questions covering memory forensics, DNS security, and steganography, designed to help prepare for security and systems engineering roles.

---

### Q1: What is W^X (Write or Execute) protection, and why does PEAT flag executable stack or heap segments?
**Answer**:
- **W^X Policy**: A security design principle stating that every page in a process's virtual memory space may be writable or executable, but never both simultaneously. This is commonly implemented as DEP (Data Execution Prevention) or NX (No-Execute) bits in hardware.
- **Why PEAT Flags Stack/Heap**:
  - **Executable Stack**: If a stack is executable, a classic buffer overflow vulnerability (like a stack smash) can allow an attacker to write machine code (shellcode) into a stack buffer and overwrite the function's return address to point back to the stack, executing the malicious payload.
  - **Executable Heap**: If a heap is executable, an attacker can use heap spray or chunk exploitation techniques to write shellcode to the heap and redirect execution there.
  In many legacy, embedded, and IoT systems (like router firmwares on ARM/MIPS), W^X is sometimes disabled in custom compilation profiles to save memory or maintain backwards compatibility, making PEAT's checks highly valuable for firmware auditing.

---

### Q2: How does a blind DNS Spoofing attack succeed, and how does your detector identify it?
**Answer**:
- **Mechanism of DNS Spoofing**: In UDP-based DNS, a resolver sends a query containing a random 16-bit **Transaction ID (TXID)** to an authoritative DNS server. Because UDP is stateless, the resolver accepts the first response that matches the TXID and the queried domain. An attacker on the local network or path can sniff the query, or guess the TXID, and inject a spoofed response (e.g., pointing `bank.com` to a malicious IP) before the legitimate authoritative response returns.
- **Detection Method**:
  1. **Duplicate TXIDs**: The detector caches active queries. If it receives two responses matching the same TXID and query details, but pointing to different IP locations within a short time-window (under 2 seconds), it flags a race-condition collision.
  2. **RTT Anomaly**: Legit authoritative responses must traverse the internet, having a baseline round-trip latency. Injected spoofed responses from a local network attacker arrive within milliseconds (often under 3-4ms), which triggers an RTT latency warning.

---

### Q3: What is Shannon Entropy, and why is it used to analyze DNS transaction IDs?
**Answer**:
- **Shannon Entropy**: A mathematical measure of the uncertainty or randomness of a sequence of values:
  $$H(X) = -\sum_{i=1}^{n} P(x_i) \log_2 P(x_i)$$
- **Application to DNS**:
  Since the Transaction ID (TXID) is only 16 bits (0-65535), attackers can easily guess it if the generation sequence is predictable (e.g., linear increments, repeating values, or weak pseudorandom seeds). The entropy engine gathers a batch of TXIDs and calculates the entropy index. A secure generator yields an entropy value close to 15-16 bits, whereas a predictable sequential generator will have a very low entropy (under 3.0). This alerts security auditors that the system's TCP/IP network stack is highly susceptible to blind DNS spoofing.

---

### Q4: Why must steganographic images be saved in PNG format instead of JPEG?
**Answer**:
- **Lossy vs. Lossless Compression**:
  - **JPEG** uses **lossy compression** algorithms (like discrete cosine transform and quantization) to reduce file size. This process alters individual pixel value RGB components, which destroys the specific Least Significant Bit (LSB) changes we made to hide the message.
  - **PNG** uses **lossless compression** (DEFLATE). The exact RGB values of every pixel are preserved perfectly upon compression and decompression.
  If a stego image is saved as a JPEG, the lossy compression process will corrupt the LSB bits, rendering the embedded secret unrecoverable.

---

### Q5: Describe your password-based steganography encryption. How do you prevent bit leakage?
**Answer**:
1. **Password-based Keystream Generation**: To secure the message from basic bit extraction, we implement a custom stream cipher. We feed a password into a Key Derivation Function (KDF) loop that generates blocks of pseudorandom bytes using SHA-256:
   $$Keystream = SHA256(Password \mathbin{\Vert} 0) \mathbin{\Vert} SHA256(Password \mathbin{\Vert} 1) \mathbin{\Vert} \dots$$
2. **Symmetric Encryption**: We execute a bitwise XOR between the plaintext payload bytes and this keystream. The resulting bytes are converted to a stream of bits and embedded into the image's LSB channels.
3. **Delimiter Verification**: To prevent extracting junk data or reading beyond the embedded length (which causes bit leakage), we append a distinct identifier (`##STEGO_EOF##`) to the encrypted message. During extraction, the decoder processes pixels, decrypts the accumulated bytes, and halts immediately when the EOF pattern is matched.
