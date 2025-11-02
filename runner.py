# scripts/runner.py
import os
import argparse
from lsb_embed_extract import embed_lsb, extract_lsb
from distortions import salt_pepper, crop_center_preserve_size
from measure import char_accuracy

def ensure_dir(d):
    if not os.path.exists(d):
        os.makedirs(d)

def run_all(image, message, outdir, bits_per_channel=1):
    ensure_dir(outdir)
    stego = os.path.join(outdir, 'radiografia_stego.bmp')
    print("Embedding message...")
    embed_lsb(image, stego, message, bits_per_channel=bits_per_channel)
    print("Stego saved:", stego)

    # confirm extraction without distortions
    extracted = extract_lsb(stego, bits_per_channel=bits_per_channel)
    correct, total, pct = char_accuracy(message, extracted)
    print(f"Sin distorsión: {correct}/{total} chars correctos ({pct:.2f}%).")
    with open(os.path.join(outdir, 'extract_no_distortion.txt'), 'w', encoding='utf-8') as f:
        f.write(extracted)

    # Salt & Pepper encadenado
    sp_dir = os.path.join(outdir, 'robustness', 'salt_pepper')
    ensure_dir(sp_dir)
    levels = [0.005, 0.01, 0.02, 0.05]
    prev = stego
    sp_results = []
    for i, lvl in enumerate(levels, start=1):
        outp = os.path.join(sp_dir, f'sp_step{i}.bmp')
        salt_pepper(prev, outp, amount=lvl)
        extracted_sp = extract_lsb(outp, bits_per_channel=bits_per_channel)
        correct, total, pct = char_accuracy(message, extracted_sp)
        sp_results.append((i, lvl, outp, correct, total, pct))
        print(f"SP step {i} (amount={lvl}): {correct}/{total} ({pct:.2f}%) -> {outp}")
        with open(os.path.join(sp_dir, f'extract_sp_step{i}.txt'), 'w', encoding='utf-8') as f:
            f.write(extracted_sp)
        prev = outp  # encadenado

    # Crop tests (start from original stego)
    crop_dir = os.path.join(outdir, 'robustness', 'crop')
    ensure_dir(crop_dir)
    ratios = [0.95, 0.9, 0.8, 0.5]
    crop_results = []
    for r in ratios:
        outp = os.path.join(crop_dir, f'crop_{int(r*100)}.bmp')
        crop_center_preserve_size(stego, outp, crop_ratio=r)
        extracted_crop = extract_lsb(outp, bits_per_channel=bits_per_channel)
        correct, total, pct = char_accuracy(message, extracted_crop)
        crop_results.append((r, outp, correct, total, pct))
        print(f"Crop ratio {r}: {correct}/{total} ({pct:.2f}%) -> {outp}")
        with open(os.path.join(crop_dir, f'extract_crop_{int(r*100)}.txt'), 'w', encoding='utf-8') as f:
            f.write(extracted_crop)

    # Guardar resumen
    with open(os.path.join(outdir, 'robustness_summary.txt'), 'w', encoding='utf-8') as f:
        f.write("Salt & Pepper results:\n")
        for rec in sp_results:
            i, lvl, path, correct, total, pct = rec
            f.write(f"step{i}\tamount={lvl}\t{path}\t{correct}/{total}\t{pct:.2f}%\n")
        f.write("\nCrop results:\n")
        for rec in crop_results:
            r, path, correct, total, pct = rec
            f.write(f"ratio={r}\t{path}\t{correct}/{total}\t{pct:.2f}%\n")
    print("Todas las pruebas completadas. Resultados en:", outdir)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Runner para pruebas de robustez LSB")
    parser.add_argument('--image', required=True, help="Imagen BMP original")
    parser.add_argument('--message', required=True, help="Mensaje a insertar (entre 128 y 512 chars recomendado)")
    parser.add_argument('--outdir', default='outputs', help="Directorio para resultados")
    parser.add_argument('--bits', type=int, default=1, help="bits por canal (1 recomendado)")
    args = parser.parse_args()
    run_all(args.image, args.message, args.outdir, bits_per_channel=args.bits)
