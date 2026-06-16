import os
import unittest
from PIL import Image
from stego_tool import LSBSteganography

class TestSteganography(unittest.TestCase):
    def setUp(self):
        self.stego = LSBSteganography()
        self.src_image = "temp_src.png"
        self.enc_image = "temp_encoded.png"
        
        # Create a small 50x50 solid blue PNG image for testing
        img = Image.new("RGB", (50, 50), color="blue")
        img.save(self.src_image, "PNG")

    def tearDown(self):
        # Clean up temporary test image files
        for path in [self.src_image, self.enc_image]:
            if os.path.exists(path):
                os.remove(path)

    def test_encode_decode_plaintext(self):
        print("\n--- Test Stego: Plaintext hide/extract ---")
        secret = "admin_db_password_2026!"
        
        # Encode
        self.stego.encode(self.src_image, self.enc_image, secret)
        self.assertTrue(os.path.exists(self.enc_image))
        
        # Decode
        extracted = self.stego.decode(self.enc_image)
        self.assertEqual(extracted, secret, f"Expected {secret}, got {extracted}")
        print("Plaintext credentials hidden and retrieved successfully.")

    def test_encode_decode_encrypted(self):
        print("\n--- Test Stego: Encrypted hide/extract ---")
        secret = "aws_access_key_AKIAIOSFODNN7EXAMPLE"
        password = "SuperSecretPassword123"

        # Encode with password encryption
        self.stego.encode(self.src_image, self.enc_image, secret, password=password)
        self.assertTrue(os.path.exists(self.enc_image))

        # Decode with correct password
        extracted = self.stego.decode(self.enc_image, password=password)
        self.assertEqual(extracted, secret)
        print("Encrypted credentials decrypted and retrieved successfully!")

        # Decode with INCORRECT password (should raise ValueError due to missing/corrupted delimiter)
        with self.assertRaises(ValueError):
            self.stego.decode(self.enc_image, password="WrongPassword!!!")
        print("Incorrect password correctly rejected with ValueError!")

if __name__ == "__main__":
    unittest.main()
