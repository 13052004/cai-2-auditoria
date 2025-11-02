# scripts/extract_bruteforce_lsb_improved.py
import sys, os, math
from PIL import Image
import numpy as np
import string

def ensure_dir(d):
    if not os.path.exists(d):
        os.makedirs(d)

def extract_bits(img_path, channels, bits_per_channel=1, offset=0):
    img = Image.open(img_path).convert('RGB')
    arr = np.array(img)
    h,w,c = arr.shape
    bits = []
    mapping = {'R':0,'G':1,'B':2}
    ch_indexes = [mapping[ch] for ch in channels]
    # iterate pixels row-major
    for y in range(h):
        for x in range(w):
            pixel = arr[y,x]
            for ci in ch_indexes:
                val = int(pixel[ci])
                for b in reversed(range(bits_per_channel)):
                    bits.append((val >> b) & 1)
    # apply offset in bits
    if offset:
        bits = bits[offset:]
    return bits

def bits_to_bytes(bits):
    # truncate to multiple of 8
    n = (len(bits) // 8) * 8
    return bytes(int("".join(str(b) for b in bits[i:i+8]), 2) for i in range(0, n, 8))

def printable_preview(data, length=200):
    return ''.join(chr(b) if chr(b) in string.printable else '·' for b in data[:length])

def detect_magic(data):
    sig = data[:16]
    signs = {
        b'PK\x03\x04': 'ZIP (PKZIP)',
        b'%PDF': 'PDF',
        b'\x89PNG\r\n\x1a\n': 'PNG',
        b'GIF87a': 'GIF',
        b'GIF89a': 'GIF',
        b'\xff\xd8\xff': 'JPEG',
        b'BM': 'BMP',
        b'OggS': 'Ogg',
        b'7z\xbc\xaf\x27\x1c': '7z',
        b'Rar!\x1a\x07\x00': 'RAR'
    }
    for k,v in signs.items():
        if sig.startswith(k):
            return v
    # also check ASCII headers
    try:
        txt = data[:16].decode('ascii', errors='ignore')
        if txt.startswith('-----BEGIN'):
            return 'Possible PEM / RSA key / certificate'
    except:
        pass
    return None

def entropy(data):
    if not data:
        return 0.0
    freq = {}
    for b in data:
        freq[b] = freq.get(b,0) + 1
    ent = 0.0
    L = len(data)
    for v in freq.values():
        p = v / L
        ent -= p * math.log2(p)
    return ent

def run_all(img_path, outdir):
    ensure_dir(outdir)
    tests = []
    # channels combos to try
    channels_list = ['RGB','R','G','B','RG','RB','GB']
    bits_list = [1,2]
    offsets = list(range(0,8))
    for channels in channels_list:
        for bits in bits_list:
            for off in offsets:
                name = f"{channels}_{bits}bit_offset{off}"
                tests.append((name, channels, bits, off))
    summary = []
    for name, channels, bits, off in tests:
        print(f"\n--- Test {name} ---")
        try:
            raw_bits = extract_bits(img_path, channels, bits, offset=off)
            data = bits_to_bytes(raw_bits)
            out_file = os.path.join(outdir, f"{name}.bin")
            with open(out_file, "wb") as f:
                f.write(data)
            preview = printable_preview(data, 240)
            magic = detect_magic(data)
            ent = entropy(data)
            printable_ratio = sum(1 for b in data[:512] if (32 <= b <= 126)) / (min(len(data),512) or 1)
            print("Preview:", preview)
            print(f"Magic: {magic or 'None detected'}  Entropy: {ent:.3f} bits/byte  PrintableRatio(first512): {printable_ratio:.3f}")
            summary.append((name, magic, ent, printable_ratio, out_file))
        except Exception as e:
            print("ERROR on test", name, e)
    # save summary
    with open(os.path.join(outdir, "summary.txt"), "w", encoding="utf-8") as sf:
        for rec in summary:
            name, magic, ent, pr, out_file = rec
            sf.write(f"{name}\t{magic or 'None'}\t{ent:.3f}\t{pr:.3f}\t{out_file}\n")
    print("\nAll tests done. Summary at:", os.path.join(outdir, "summary.txt"))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python extract_bruteforce_lsb_improved.py <image_path>")
        sys.exit(1)
    img = sys.argv[1]
    outdir = "outputs_B"
    run_all(img, outdir)
