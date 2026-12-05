"""Deney: deneme bölmesi ile Miller-Rabin'in hız karşılaştırması.

Her bit uzunluğu için asal_uret() ile bir asal üretilir. Asal sayı deneme
bölmesi için en kötü durumdur, çünkü √n'e kadar hiç bölen bulunamaz ve
bütün döngü dönmek zorundadır.

Deneme bölmesinin süresi √n ile, yani 2^(bit/2) ile büyür: 2 bit artınca
süre iki katına çıkar. 44 bitten sonrası ölçülemeyecek kadar uzun olduğu
için oradan sonrası bu kurala göre tahmin edilir.

Çalıştırma: python deney_asal.py
"""

import sys
import time

from asal import asal_mi_deneme, asal_uret, miller_rabin

OLCULEN_BITLER = [16, 20, 24, 28, 32, 36, 40, 44]
TAHMIN_BITLER = [64, 128, 256, 512, 1024]
SANIYE_YIL = 365.25 * 24 * 3600


def sure_olc(fonksiyon, sayi, tekrar: int = 1) -> float:
    bas = time.perf_counter()
    for _ in range(tekrar):
        fonksiyon(sayi)
    return (time.perf_counter() - bas) / tekrar


def bicimle(saniye: float) -> str:
    if saniye < 1:
        return f"{saniye * 1000:.2f} ms"
    if saniye < 3600:
        return f"{saniye:.1f} sn"
    if saniye < SANIYE_YIL:
        return f"{saniye / 86400:.1f} gün"
    return f"{saniye / SANIYE_YIL:.1e} yıl"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print(f"{'Bit':>5}  {'Deneme bölmesi':>18}  {'Miller-Rabin':>13}")
    print("-" * 42)
    son_bit, son_sure = None, None
    for bit in OLCULEN_BITLER:
        p = asal_uret(bit)
        t_deneme = sure_olc(asal_mi_deneme, p)
        t_mr = sure_olc(miller_rabin, p, tekrar=5)
        print(f"{bit:>5}  {bicimle(t_deneme):>18}  {bicimle(t_mr):>13}")
        son_bit, son_sure = bit, t_deneme

    for bit in TAHMIN_BITLER:
        p = asal_uret(bit)
        t_mr = sure_olc(miller_rabin, p, tekrar=3)
        tahmin = son_sure * 2 ** ((bit - son_bit) / 2)
        print(f"{bit:>5}  {bicimle(tahmin) + ' *':>18}  {bicimle(t_mr):>13}")

    print("\n* tahmini: 44 bitte ölçülen süre, her 2 bit için 2 ile çarpıldı.")
    print("  Evrenin yaşı yaklaşık 1.4e+10 yıl.")


if __name__ == "__main__":
    main()
