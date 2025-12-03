import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image
import numpy as np
import hashlib
import math
import os

def derive_seed(key: str, width: int, height: int, block: int) -> int:
    s = f"{key}|{width}x{height}|{block}"
    h = hashlib.sha256(s.encode("utf8")).digest()
    seed = int.from_bytes(h[:8], "big") % (2**32)
    return seed


def pad_image_to_block(img: Image.Image, block: int, fill=(0, 0, 0, 0)):
    w, h = img.size
    new_w = math.ceil(w / block) * block
    new_h = math.ceil(h / block) * block
    if (new_w, new_h) == (w, h):
        return img, (0, 0)
    new = Image.new(img.mode, (new_w, new_h), color=fill)
    new.paste(img, (0, 0))
    return new, (new_w - w, new_h - h)


def split_into_blocks(arr: np.ndarray, block: int):
    H, W = arr.shape[:2]
    nh = H // block
    nw = W // block
    arr_blocks = arr.reshape(nh, block, nw, block, -1)
    arr_blocks = arr_blocks.swapaxes(1, 2)
    return arr_blocks


def merge_from_blocks(arr_blocks: np.ndarray):
    nh, nw, block, _, _ = arr_blocks.shape
    tmp = arr_blocks.swapaxes(1, 2)
    arr = tmp.reshape(nh * block, nw * block, -1)
    return arr


def make_permutation(n: int, seed: int):
    rs = np.random.RandomState(seed)
    return rs.permutation(n)


def encrypt_image(in_path: str, out_path: str, block: int, key: str):
    img = Image.open(in_path).convert("RGBA")
    padded, pad = pad_image_to_block(img, block)
    w, h = padded.size
    arr = np.array(padded)
    arr_blocks = split_into_blocks(arr, block)
    nh, nw = arr_blocks.shape[0], arr_blocks.shape[1]
    total = nh * nw
    seed = derive_seed(key, w, h, block)
    perm = make_permutation(total, seed)
    flat = arr_blocks.reshape(total, block, block, -1)
    shuffled_flat = flat[perm]
    shuffled = shuffled_flat.reshape(nh, nw, block, block, -1)
    out_arr = merge_from_blocks(shuffled)
    out_img = Image.fromarray(out_arr, mode="RGBA")
    out_img.save(out_path)
    return out_path


def decrypt_image(in_path: str, out_path: str, block: int, key: str):
    img = Image.open(in_path).convert("RGBA")
    w, h = img.size
    arr = np.array(img)
    arr_blocks = split_into_blocks(arr, block)
    nh, nw = arr_blocks.shape[0], arr_blocks.shape[1]
    total = nh * nw
    seed = derive_seed(key, w, h, block)
    perm = make_permutation(total, seed)
    inv = np.empty_like(perm)
    inv[perm] = np.arange(total)
    flat = arr_blocks.reshape(total, block, block, -1)
    unshuffled_flat = flat[inv]
    unshuffled = unshuffled_flat.reshape(nh, nw, block, block, -1)
    out_arr = merge_from_blocks(unshuffled)
    out_img = Image.fromarray(out_arr, mode="RGBA")
    out_img.save(out_path)
    return out_path

class ImageCipherGUI:
    def __init__(self, root):
        self.root = root
        root.title("🧩 Block Shuffle Image Cipher")
        root.geometry("400x300")
        root.resizable(False, False)

        self.file_label = tk.Label(root, text="Виберіть зображення:")
        self.file_label.pack(pady=5)

        self.choose_btn = tk.Button(root, text="Вибрати файл", command=self.choose_file)
        self.choose_btn.pack()

        self.path_var = tk.StringVar()
        self.path_entry = tk.Entry(root, textvariable=self.path_var, width=45)
        self.path_entry.pack(pady=5)

        tk.Label(root, text="Ключ (пароль):").pack(pady=5)
        self.key_entry = tk.Entry(root, width=30, show="*")
        self.key_entry.pack()

        tk.Label(root, text="Розмір блока (пікселі):").pack(pady=5)
        self.block_entry = tk.Entry(root, width=10)
        self.block_entry.insert(0, "32")
        self.block_entry.pack()

        tk.Button(root, text="🔒 Зашифрувати", command=self.encrypt).pack(pady=8)
        tk.Button(root, text="🔓 Розшифрувати", command=self.decrypt).pack()

    def choose_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("Зображення", "*.png;*.jpg;*.jpeg;*.bmp")])
        if file_path:
            self.path_var.set(file_path)

    def encrypt(self):
        path = self.path_var.get()
        key = self.key_entry.get()
        block = int(self.block_entry.get())
        if not path or not key:
            messagebox.showerror("Помилка")
            return
        out_path = os.path.splitext(path)[0] + "_encrypted.png"
        encrypt_image(path, out_path, block, key)
        messagebox.showinfo("Готово")

    def decrypt(self):
        path = self.path_var.get()
        key = self.key_entry.get()
        block = int(self.block_entry.get())
        if not path or not key:
            messagebox.showerror("Помилка")
            return
        out_path = os.path.splitext(path)[0] + "_decrypted.png"
        decrypt_image(path, out_path, block, key)
        messagebox.showinfo("Готово")

if __name__ == "__main__":
    root = tk.Tk()
    app = ImageCipherGUI(root)
    root.mainloop()
