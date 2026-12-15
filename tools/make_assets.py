#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) — vitrine vigiada."""
import math
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460
PRODUTOS = [
    ("Bicicleta\nUrbana Aro 29", "R$ 1.699,90", "-10,53%"),
    ("Cafeteira\nEspresso 15 bar", "R$ 749,00", "0,00%"),
    ("Monitor 27\"\nQHD", "R$ 1.529,99", "+5,52%"),
    ("Cadeira\nErgonômica", "R$ 899,90", "-10,00%"),
]


def fonte(tamanho, negrito=False):
    nomes = ["DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf",
             "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"]
    for nome in nomes:
        caminho = f"/usr/share/fonts/truetype/dejavu/{nome}"
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def cena(quadro=0):
    img = Image.new("RGB", (W, H), (232, 220, 195))
    d = ImageDraw.Draw(img, "RGBA")
    # placa
    d.rectangle([60, 18, 760, 86], fill=(91, 58, 30), outline=(217, 184, 120), width=3)
    d.text((410, 38), "ARA 606 · MONITOR DE MUDANÇAS", font=fonte(25, True),
           fill=(253, 246, 233), anchor="mm")
    d.text((410, 68), "a vitrine vigiada — quando o preço muda, o sino toca",
           font=fonte(14), fill=(236, 217, 172), anchor="mm")
    # toldo listrado
    for i in range(14):
        x = 60 + i * 50
        cor = (42, 127, 98) if i % 2 == 0 else (253, 246, 233)
        d.polygon([(x, 86), (x + 50, 86), (x + 46, 128), (x + 4, 128)], fill=cor)
        d.ellipse([x + 4, 116,  x + 46, 140], fill=cor)
    # vitrine de vidro
    d.rectangle([60, 132, 760, 398], fill=(207, 228, 226), outline=(91, 58, 30), width=10)
    d.polygon([(180, 132), (330, 132), (180, 398), (90, 398)], fill=(255, 255, 255, 55))
    # produtos na prateleira
    for i, (nome, preco, var) in enumerate(PRODUTOS):
        x = 92 + i * 168
        d.rectangle([x, 196, x + 148, 356], fill=(255, 253, 246), outline=(203, 185, 143), width=2)
        d.multiline_text((x + 74, 222), nome, font=fonte(15, True),
                         fill=(61, 43, 22), anchor="mm", align="center")
        d.rectangle([x + 14, 262, x + 134, 296], fill=(244, 197, 66), outline=(138, 109, 31))
        d.text((x + 74, 279), preco, font=fonte(16, True), fill=(61, 43, 22), anchor="mm")
        cor = (179, 64, 42) if var.startswith("+") else (42, 127, 98)
        d.text((x + 74, 322), var, font=fonte(17, True), fill=cor, anchor="mm")
    d.rectangle([80, 356, 740, 368], fill=(122, 82, 48))
    # sino balançando
    ang = math.sin(quadro / 11 * 2 * math.pi) * 0.35
    cx, cy = 700, 168
    bx, by = cx + math.sin(ang) * 26, cy + math.cos(ang) * 26
    d.line([cx, cy - 22, bx, by], fill=(138, 109, 31), width=4)
    d.ellipse([bx - 24, by - 6, bx + 24, by + 34], fill=(217, 164, 65), outline=(138, 109, 31), width=3)
    d.ellipse([bx - 6, by + 28, bx + 6, by + 40], fill=(138, 109, 31))
    # lupa passeando
    lx = 150 + quadro * 42
    ly = 300 - int(28 * math.sin(quadro / 11 * math.pi))
    d.ellipse([lx - 52, ly - 52, lx + 52, ly + 52], outline=(138, 109, 31), width=9,
              fill=(255, 255, 255, 40))
    d.line([lx + 38, ly + 38, lx + 82, ly + 82], fill=(91, 58, 30), width=13)
    d.text((410, 428), "3 alertas · limiar 5% · simulação local, sem rede",
           font=fonte(15), fill=(107, 86, 54), anchor="mm")
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(5).save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(i) for i in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=180, loop=0)
    print("assets/print.png e assets/demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
