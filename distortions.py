# scripts/distortions.py
from PIL import Image
import numpy as np
import random
from lsb_embed_extract import extract_lsb, embed_lsb

def salt_pepper(img_path, out_path, amount=0.01):
    img = Image.open(img_path)
    arr = np.array(img)
    total = arr.size//arr.shape[2]
    num = int(total * amount)
    for _ in range(num):
        x = random.randrange(arr.shape[0])
        y = random.randrange(arr.shape[1])
        c = random.randrange(arr.shape[2])
        arr[x,y,c] = 0 if random.random() < 0.5 else 255
    Image.fromarray(arr).save(out_path)

def crop_center_preserve_size(img_path, out_path, crop_ratio=0.9):
    img = Image.open(img_path)
    w,h = img.size
    nw, nh = int(w*crop_ratio), int(h*crop_ratio)
    left = (w-nw)//2; top = (h-nh)//2
    cropped = img.crop((left, top, left+nw, top+nh))
    # pad to original size with black so dimensions equal (optional)
    bg = Image.new(img.mode, (w,h))
    bg.paste(cropped, (left,top))
    bg.save(out_path)
