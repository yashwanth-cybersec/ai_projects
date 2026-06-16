import re
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("PEAT-Forensics")

# Shellcode Byte Signatures for Common Architectures
SHELLCODE_SIGNATURES = {
    "x86": {
        "name": "Intel x86 execve /bin/sh",
        "pattern": b"\x31\xc0\x50\x68\x2f\x2f\x73\x68\x68\x2f\x62\x69\x6e" # xor eax,eax; push eax; push //sh; push /bin
    },
    "ARM": {
        "name": "ARM Thumb execve /bin/sh",
        "pattern": b"\x01\x30\x8f\xe2\x13\xff\x2f\xe1\x78\x46\x0c\x27\x01\xdf" # adr r3,pc; bx r3; mov r0,pc; svc 1
    },
    "MIPS": {
        "name": "MIPS shellcode /bin/sh",
        "pattern": b"\x24\x06\x06\x06\x24\x05\x05\x05\x24\x04\x04\x04\x0c" # li a2,6; li a1,5; li a0,4; syscall
    }
}

class MemoryMapSegment:
    def __init__(self, start_addr, end_addr, perms, offset, device, inode, pathname):
        self.start_addr = start_addr
        self.end_addr = end_addr
        self.perms = perms
        self.offset = offset
        self.device = device
        self.inode = inode
        self.pathname = pathname.strip()

    @property
    def size(self):
        return int(self.end_addr, 16) - int(self.start_addr, 16)

    def is_executable(self):
        return 'x' in self.perms

    def is_writable(self):
        return 'w' in self.perms

    def is_rwx(self):
        return 'r' in self.perms and 'w' in self.perms and 'x' in self.perms


class PEATForensicEngine:
    def __init__(self):
        pass

    def parse_maps(self, maps_content):
        """
        Parses raw text content of a process's /proc/<pid>/maps file.
        Format: start-end perms offset dev inode pathname
        """
        segments = []
        pattern = re.compile(r"^([0-9a-fA-F]+)-([0-9a-fA-F]+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\d+)\s*(.*)$")
        
        for line in maps_content.splitlines():
            line = line.strip()
            if not line:
                continue
            match = pattern.match(line)
            if match:
                start, end, perms, offset, dev, inode, pathname = match.groups()
                segments.append(MemoryMapSegment(start, end, perms, offset, dev, inode, pathname))
        
        return segments

    def analyze_segments(self, segments):
        """
        Analyzes process memory map segments for security warnings:
        - Executable Stack: stack segments with write + execute rights (classic buffer overflow pivot).
        - Executable Heap: heap segments with write + execute rights.
        - W^X Violation: general memory segments that are writable and executable.
        - Anonymous Executable Segments: executable memory segments not backed by a library/file (often indicators of dynamic code injection).
        """
        findings = []

        for seg in segments:
            # 1. Check stack permissions
            if "[stack]" in seg.pathname:
                if seg.is_executable():
                    findings.append({
                        "category": "EXECUTABLE_STACK",
                        "severity": "CRITICAL",
                        "description": f"Stack memory segment [{seg.start_addr}-{seg.end_addr}] is executable (Perms: {seg.perms}). Major security risk.",
                        "address_range": f"{seg.start_addr}-{seg.end_addr}"
                    })
            
            # 2. Check heap permissions
            elif "[heap]" in seg.pathname:
                if seg.is_executable():
                    findings.append({
                        "category": "EXECUTABLE_HEAP",
                        "severity": "HIGH",
                        "description": f"Heap memory segment [{seg.start_addr}-{seg.end_addr}] is executable (Perms: {seg.perms}). Possible heap-spray vector.",
                        "address_range": f"{seg.start_addr}-{seg.end_addr}"
                    })
            
            # 3. Check general W^X violations
            elif seg.is_rwx():
                # Avoid flagging common shared library quirks if needed, but in IoT/Embedded it's critical.
                findings.append({
                    "category": "WRITE_EXECUTE_VIOLATION",
                    "severity": "HIGH",
                    "description": f"Segment [{seg.start_addr}-{seg.end_addr}] violated W^X policy (Perms: {seg.perms}, Inode: {seg.inode}, Path: {seg.pathname or 'Anonymous'}).",
                    "address_range": f"{seg.start_addr}-{seg.end_addr}"
                })
            
            # 4. Check Anonymous Executable segments
            elif seg.is_executable() and not seg.pathname:
                findings.append({
                    "category": "ANONYMOUS_EXECUTION",
                    "severity": "MEDIUM",
                    "description": f"Anonymous executable memory segment [{seg.start_addr}-{seg.end_addr}] detected (Perms: {seg.perms}). Potential injected code region.",
                    "address_range": f"{seg.start_addr}-{seg.end_addr}"
                })

        return findings

    def scan_memory_dump(self, dump_bytes, arch="x86"):
        """
        Scans a raw memory dump segment or binary buffer for architectural shellcode, 
        injected ELF headers, or indicators of malicious processes.
        """
        findings = []
        if not dump_bytes:
            return findings

        # 1. Scan for architecture shellcode signature
        if arch in SHELLCODE_SIGNATURES:
            sig = SHELLCODE_SIGNATURES[arch]
            pattern = sig["pattern"]
            match_index = dump_bytes.find(pattern)
            if match_index != -1:
                findings.append({
                    "category": "SHELLCODE_DETECTED",
                    "severity": "CRITICAL",
                    "description": f"Malicious {arch} shellcode matched: '{sig['name']}' at offset 0x{match_index:04X}.",
                    "offset": match_index,
                    "details": sig["name"]
                })
        else:
            logger.warning(f"Architecture '{arch}' not explicitly supported for signature scan.")

        # 2. Scan for misplaced ELF Header (indicates an executable injected into memory directly)
        # "\x7fELF" is the standard ELF magic
        elf_magic = b"\x7fELF"
        offset = 0
        while True:
            elf_idx = dump_bytes.find(elf_magic, offset)
            if elf_idx == -1:
                break
            
            # If magic is not at offset 0, it means an ELF binary is embedded in raw memory dump (suspicious)
            if elf_idx > 0:
                findings.append({
                    "category": "MISPLACED_ELF_HEADER",
                    "severity": "CRITICAL",
                    "description": f"Embedded/Misplaced ELF header found at memory offset 0x{elf_idx:04X}. Possible reflective DLL loading or unpacking in memory.",
                    "offset": elf_idx,
                    "details": "ELF Magic bytes detected in heap/memory offset"
                })
            offset = elf_idx + 4

        return findings
