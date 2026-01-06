import cv2
import hashlib
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad
from cryptography.hazmat.primitives.asymmetric import rsa, padding as rsa_padding
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
import os
import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image

# Global variables
image_path = None
encrypted_image_path = r"C:\Users\rama devi andol\Music\major project\encrypted img folder\enc.png"
password = None
private_key = None
public_key = None
encrypted_message = None

# Generate RSA key pair
def generate_rsa_keys():
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend()
    )
    public_key = private_key.public_key()
    return private_key, public_key

# AES Encryption
def aes_encrypt(data, key, iv):
    cipher = AES.new(key, AES.MODE_CBC, iv)
    encrypted_data = cipher.encrypt(pad(data, AES.block_size))
    return encrypted_data

# AES Decryption
def aes_decrypt(encrypted_data, key, iv):
    cipher = AES.new(key, AES.MODE_CBC, iv)
    decrypted_data = unpad(cipher.decrypt(encrypted_data), AES.block_size)
    return decrypted_data

# RSA Encryption
def rsa_encrypt(data, public_key):
    encrypted_data = public_key.encrypt(
        data,
        rsa_padding.OAEP(
            mgf=rsa_padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return encrypted_data

# RSA Decryption
def rsa_decrypt(encrypted_data, private_key):
    decrypted_data = private_key.decrypt(
        encrypted_data,
        rsa_padding.OAEP(
            mgf=rsa_padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return decrypted_data

# LSB embedding function (final fixed version)
def embed_encrypted_message(image_path, encrypted_data, output_image_path):
    image = Image.open(image_path)
    pixels = np.array(image)
    flat_pixels = pixels.flatten().astype(np.uint8)  # ensure uint8 type

    # Convert encrypted data to bits
    data_bits = np.unpackbits(np.frombuffer(encrypted_data, dtype=np.uint8))

    if len(data_bits) > len(flat_pixels):
        raise ValueError("Data is too large to hide in the provided image.")

    # Use explicit uint8 mask to prevent negative bitwise results
    mask = np.uint8(254)  # same as (~1) but safe for uint8
    flat_pixels[:len(data_bits)] = (flat_pixels[:len(data_bits)] & mask) | data_bits.astype(np.uint8)

    # Reshape and save image
    pixels = flat_pixels.reshape(pixels.shape)
    new_image = Image.fromarray(pixels.astype(np.uint8))
    new_image.save(output_image_path)
    print(f"Data embedded successfully. Saved to {output_image_path}")

# LSB extraction function (safe version)
def extract_message(image_path, data_length):
    image = Image.open(image_path)
    pixels = np.array(image)
    flat_pixels = pixels.flatten().astype(np.uint8)

    total_bits = data_length * 8
    if total_bits > len(flat_pixels):
        raise ValueError("Data length exceeds available image data.")

    data_bits = (flat_pixels[:total_bits] & 1).astype(np.uint8)
    data_bytes = np.packbits(data_bits)
    return bytes(data_bytes)

# Upload Image
def upload_image():
    global image_path
    image_path = filedialog.askopenfilename(filetypes=[("Image files", "*.png;*.jpg;*.jpeg")])
    if image_path:
        messagebox.showinfo("Success", f"Image selected: {image_path}")
    else:
        messagebox.showerror("Error", "No image selected.")

# Encrypt Button
def encrypt():
    global image_path, public_key, encrypted_message
    message = msg_entry.get()
    if not image_path or not message or not password_entry.get():
        messagebox.showerror("Error", "All fields (image, message, password) are required!")
        return

    try:
        # Generate AES key and IV
        aes_key = get_random_bytes(32)
        aes_iv = get_random_bytes(16)

        # Encrypt the message with AES
        encrypted_message = aes_encrypt(message.encode(), aes_key, aes_iv)

        # Encrypt AES key with RSA
        encrypted_aes_key = rsa_encrypt(aes_key, public_key)

        # Combine encrypted AES key, IV, and message
        combined_data = encrypted_aes_key + aes_iv + encrypted_message

        # Hide combined data in the image
        embed_encrypted_message(image_path, combined_data, encrypted_image_path)
        messagebox.showinfo("Success", f"Message encrypted and saved to {encrypted_image_path}")
    except Exception as e:
        messagebox.showerror("Error", str(e))

# Decrypt Button
def decrypt():
    global private_key, encrypted_message
    if not encrypted_image_path or not decryption_password_entry.get():
        messagebox.showerror("Error", "All fields (encrypted image and password) are required!")
        return

    try:
        rsa_key_length = private_key.key_size // 8
        extracted_data_length = rsa_key_length + 16 + len(encrypted_message)
        combined_data = extract_message(encrypted_image_path, extracted_data_length)

        # Separate components
        extracted_encrypted_aes_key = combined_data[:rsa_key_length]
        extracted_iv = combined_data[rsa_key_length:rsa_key_length + 16]
        extracted_encrypted_message = combined_data[rsa_key_length + 16:]

        # Decrypt AES key
        aes_key = rsa_decrypt(extracted_encrypted_aes_key, private_key)

        # Decrypt the message
        decrypted_message = aes_decrypt(extracted_encrypted_message, aes_key, extracted_iv)
        decryption_result_label.config(text="Decrypted Message: " + decrypted_message.decode())
    except Exception as e:
        messagebox.showerror("Error", f"Decryption failed: {e}")

# Generate RSA keys
private_key, public_key = generate_rsa_keys()

# GUI Setup
root = tk.Tk()
root.title("Image Steganography with AES and RSA Encryption")

# Frames
encryption_frame = tk.Frame(root)
encryption_frame.grid(row=0, column=0, padx=10, pady=10)
decryption_frame = tk.Frame(root)
decryption_frame.grid(row=0, column=1, padx=10, pady=10)

# Encryption UI
tk.Label(encryption_frame, text="Secret Message:").grid(row=0, column=0, pady=5)
msg_entry = tk.Entry(encryption_frame, show="*")
msg_entry.grid(row=0, column=1, pady=5)

tk.Label(encryption_frame, text="Password:").grid(row=1, column=0, pady=5)
password_entry = tk.Entry(encryption_frame, show="*")
password_entry.grid(row=1, column=1, pady=5)

tk.Button(encryption_frame, text="Upload Image", command=upload_image).grid(row=2, column=0, columnspan=2, pady=5)
tk.Button(encryption_frame, text="Encrypt", command=encrypt).grid(row=3, column=0, columnspan=2, pady=5)

# Decryption UI
tk.Label(decryption_frame, text="Password:").grid(row=0, column=0, pady=5)
decryption_password_entry = tk.Entry(decryption_frame, show="*")
decryption_password_entry.grid(row=0, column=1, pady=5)

tk.Button(decryption_frame, text="Decrypt", command=decrypt).grid(row=1, column=0, columnspan=2, pady=5)
decryption_result_label = tk.Label(decryption_frame, text="Decrypted Message: ")
decryption_result_label.grid(row=2, column=0, columnspan=2, pady=5)

root.mainloop()
