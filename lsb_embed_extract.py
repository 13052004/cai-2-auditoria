# scripts/lsb_embed_extract.py
from PIL import Image
import numpy as np

def text_to_bits(s):
    return ''.join(f'{ord(c):08b}' for c in s)

def bits_to_text(bits):
    chars = [bits[i:i+8] for i in range(0, len(bits), 8)]
    out = ''
    for b in chars:
        if len(b) < 8:
            break
        c = chr(int(b, 2))
        if c == '\x00':  # terminador NUL
            break
        out += c
    return out

def embed_lsb(img_path, out_path, message, bits_per_channel=1):
    """
    Inserta 'message' en img_path y guarda en out_path.
    bits_per_channel: 1 o 2 (recomendado 1)
    """
    # Abrir imagen y asegurar 3 canales RGB para facilidad
    img = Image.open(img_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    arr = np.array(img).astype(np.uint8)

    h, w, ch = arr.shape  # ahora seguro que tiene 3 valores
    capacity = h * w * ch * bits_per_channel
    bits = text_to_bits(message) + '00000000'  # terminador NUL

    if len(bits) > capacity:
        raise ValueError(f"Mensaje requiere {len(bits)} bits; capacidad {capacity} bits")

    flat = arr.flatten()
    bi = 0
    # Máscara para borrar los bits menos significativos según bits_per_channel
    mask_clear = ~((1 << bits_per_channel) - 1)  # ejemplo bits_per_channel=1 -> mask_clear = ...1110
    for i in range(len(flat)):
        if bi >= len(bits):
            break
        # trabajamos byte a byte en int para evitar overflow con numpy
        val = int(flat[i])
        # construiremos el nuevo valor con hasta bits_per_channel bits
        # tomamos los siguientes bits_per_channel bits de la secuencia
        set_bits = 0
        for b in range(bits_per_channel):
            if bi >= len(bits):
                break
            set_bits = (set_bits << 1) | int(bits[bi])
            bi += 1
        # si no hemos completado bits_per_channel (último byte), ajustar:
        # si se leyó menos de bits_per_channel, desplazar a la derecha
        read = b + 1 if 'b' in locals() else 0
        if read < bits_per_channel:
            # desplazar set_bits a la derecha para alinearlo con los LSBs
            set_bits = set_bits << (bits_per_channel - read)
        new_val = (val & mask_clear) | set_bits
        flat[i] = np.uint8(new_val)

    arr2 = flat.reshape(arr.shape).astype(np.uint8)
    out_img = Image.fromarray(arr2, mode='RGB')
    out_img.save(out_path)
    return out_path

def extract_lsb(img_path, bits_per_channel=1):
    img = Image.open(img_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    arr = np.array(img).astype(np.uint8)
    flat = arr.flatten()
    bits = []
    mask_get = (1 << bits_per_channel) - 1
    for v in flat:
        val = int(v)
        # extraer los bits_per_channel LSB (de más a menos significativos)
        for b in reversed(range(bits_per_channel)):
            bit = (val >> b) & 1
            bits.append(str(bit))
    bits = ''.join(bits)
    return bits_to_text(bits)

# Si se ejecuta directamente, permite usar desde CLI (útil para pruebas)
if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else None
    if cmd == 'embed' and len(sys.argv) >= 5:
        _, _, inp, out, *msg = sys.argv
        message = ' '.join(msg)
        embed_lsb(inp, out, message)
        print("Insertado.")
    elif cmd == 'extract' and len(sys.argv) >= 3:
        _, _, inp = sys.argv
        print(extract_lsb(inp))
    else:
        print("Uso (script): embed <in> <out> <message>  |  extract <in>")
