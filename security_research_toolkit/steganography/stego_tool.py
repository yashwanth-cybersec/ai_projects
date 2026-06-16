import hashlib
import logging
from PIL import Image

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("StegoTool")

class LSBSteganography:
    def __init__(self):
        # We will append this delimiter at the end of the text to know where to stop reading
        self.delimiter = "##STEGO_EOF##"

    def _generate_keystream(self, password, length):
        """
        Generates a deterministic pseudorandom keystream using SHA-256 blocks
        seeded by the password. Used for basic XOR cipher encryption.
        """
        if not password:
            return None
        
        keystream = bytearray()
        counter = 0
        while len(keystream) < length:
            seed = f"{password}_{counter}".encode('utf-8')
            digest = hashlib.sha256(seed).digest()
            keystream.extend(digest)
            counter += 1
        return keystream[:length]

    def _xor_cipher(self, data_bytes, password):
        """
        Applies a symmetric XOR cipher using the password-based keystream.
        """
        if not password:
            return data_bytes
        
        keystream = self._generate_keystream(password, len(data_bytes))
        return bytes(a ^ b for a, b in zip(data_bytes, keystream))

    def encode(self, input_image_path, output_image_path, secret_text, password=None):
        """
        Hides the secret text within the Least Significant Bits (LSB) of input_image_path,
        saving the result to output_image_path.
        If password is provided, the payload is XOR-encrypted before embedding.
        """
        # Append end marker to target message
        payload = secret_text + self.delimiter
        payload_bytes = payload.encode('utf-8')

        # Encrypt if password is given
        if password:
            payload_bytes = self._xor_cipher(payload_bytes, password)

        # Convert payload bytes to a bit string (padded to 8 bits each)
        bit_string = ''.join(f"{b:08b}" for b in payload_bytes)
        required_pixels = len(bit_string) // 3 + 1 # Each pixel has 3 subpixels (RGB)
        
        # Open source image
        img = Image.open(input_image_path)
        img = img.convert("RGB")
        width, height = img.size
        total_pixels = width * height

        if required_pixels > total_pixels:
            raise ValueError(f"Image too small. Need at least {required_pixels} pixels, but image has {total_pixels}.")

        pixels = list(img.getdata())
        modified_pixels = []
        bit_index = 0
        bit_length = len(bit_string)

        for pixel in pixels:
            if bit_index < bit_length:
                # Modify R, G, B channels LSB
                r, g, b = pixel
                
                # Red channel
                if bit_index < bit_length:
                    r = (r & ~1) | int(bit_string[bit_index])
                    bit_index += 1
                # Green channel
                if bit_index < bit_length:
                    g = (g & ~1) | int(bit_string[bit_index])
                    bit_index += 1
                # Blue channel
                if bit_index < bit_length:
                    b = (b & ~1) | int(bit_string[bit_index])
                    bit_index += 1
                    
                modified_pixels.append((r, g, b))
            else:
                modified_pixels.append(pixel)

        # Create output image
        out_img = Image.new("RGB", img.size)
        out_img.putdata(modified_pixels)
        out_img.save(output_image_path, "PNG") # Lossless PNG format is critical!
        logger.info(f"Successfully encoded secret ({len(secret_text)} chars) into {output_image_path}")

    def decode(self, image_path, password=None):
        """
        Extracts hidden data from the LSB channels of the target image file.
        If password is provided, attempts to XOR-decrypt the extracted bytes.
        """
        img = Image.open(image_path)
        img = img.convert("RGB")
        pixels = list(img.getdata())

        bit_accumulator = []
        byte_accumulator = bytearray()
        delimiter_bytes = self.delimiter.encode('utf-8')
        del_len = len(delimiter_bytes)

        for pixel in pixels:
            r, g, b = pixel
            # Collect LSB of RGB channels
            bit_accumulator.append(str(r & 1))
            bit_accumulator.append(str(g & 1))
            bit_accumulator.append(str(b & 1))

            # Process bits in bytes (groups of 8)
            while len(bit_accumulator) >= 8:
                byte_bits = "".join(bit_accumulator[:8])
                del bit_accumulator[:8]
                
                byte_val = int(byte_bits, 2)
                byte_accumulator.append(byte_val)

                # Check if we have collected enough bytes to scan for EOF delimiter
                # If we're decrypting, we check the delimiter against decrypted values!
                current_len = len(byte_accumulator)
                if current_len >= del_len:
                    # Let's decrypt what we have so far (in case it is encrypted)
                    if password:
                        decrypted_candidate = self._xor_cipher(byte_accumulator, password)
                        if decrypted_candidate.endswith(delimiter_bytes):
                            secret = decrypted_candidate[:-del_len].decode('utf-8', errors='ignore')
                            return secret
                    else:
                        if byte_accumulator.endswith(delimiter_bytes):
                            secret = byte_accumulator[:-del_len].decode('utf-8', errors='ignore')
                            return secret

        # If loop finished and didn't trigger EOF check
        raise ValueError("Steganographic EOF delimiter not found. Verification failure or invalid password.")

if __name__ == "__main__":
    # Command-line helper tool
    import sys
    if len(sys.argv) < 2:
        print("LSB Stego Tool Helper. Use encode/decode via imports or run test suite.")
        sys.exit(0)
