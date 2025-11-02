# scripts/measure.py
def char_accuracy(original, extracted):
    """
    Devuelve (num_correct, total_original, percent)
    Comparación sencilla carácter a carácter; si extraído más corto, faltantes cuentan como incorrectos.
    """
    total = len(original)
    if total == 0:
        return (0, 0, 100.0)
    correct = 0
    for i, c in enumerate(original):
        if i < len(extracted) and extracted[i] == c:
            correct += 1
    percent = (correct / total) * 100.0
    return (correct, total, percent)
