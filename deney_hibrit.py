"""Deney: sadece RSA ile hibrit (RSA + AES) şifrelemenin karşılaştırması.

Aynı rastgele veri iki yöntemle şifrelenip çözülüyor. Sadece RSA'da veri
245 baytlık bloklara bölünüp her blok ayrı ayrı RSA ile şifreleniyor.
Hibritte RSA sadece 32 baytlık AES anahtarını şifreliyor, veriyi
AES-256-GCM şifreliyor. 1 MB ve üstünde sadece RSA dakikalar süreceği için
oradaki süre, ölçülen blok başına çözme süresinden tahmin ediliyor.

Çalıştırma: python deney_hibrit.py
"""

import secrets
import sys
import time

from anahtar import anahtar_uret
from hibrit import hibrit_coz, hibrit_sifrele
from sifreleme import DOLGU_EK_BAYT, bayt_coz, bayt_sifrele, blok_bayt_sayisi

OLCULEN_BOYUTLAR = [1_000, 10_000, 50_000]
TAHMIN_BOYUTLAR = [1_000_000, 10_000_000]


def sure_yaz(saniye: float) -> str:
    if saniye < 1:
        return f"{saniye * 1000:.1f} ms"
    if saniye < 120:
        return f"{saniye:.1f} sn"
    return f"{saniye / 60:.1f} dk"


def boyut_yaz(bayt: int) -> str:
    if bayt >= 1_000_000:
        return f"{bayt / 1_000_000:g} MB"
    return f"{bayt / 1000:g} KB"


def olc(fonksiyon, *girdiler):
    bas = time.perf_counter()
    sonuc = fonksiyon(*girdiler)
    return sonuc, time.perf_counter() - bas


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    acik, gizli = anahtar_uret(2048)
    k = blok_bayt_sayisi(acik.n)
    parca = k - DOLGU_EK_BAYT

    print("2048 bit RSA anahtarı. Süreler şifreleme / çözme.\n")
    print(f"{'Veri':>7}  {'Blok':>6}  {'Sadece RSA':>22}  {'RSA çıktı':>11}  "
          f"{'Hibrit (RSA + AES)':>20}  {'Hibrit çıktı':>12}")
    print("-" * 90)

    blok_basi_sif = blok_basi_coz = None
    for boyut in OLCULEN_BOYUTLAR + TAHMIN_BOYUTLAR:
        veri = secrets.token_bytes(boyut)
        blok_sayisi = -(-boyut // parca)              # yukarı yuvarlanmış bölme

        paket, t_hs = olc(hibrit_sifrele, veri, acik)
        cozulen, t_hc = olc(hibrit_coz, paket, gizli)
        assert cozulen == veri

        if boyut in OLCULEN_BOYUTLAR:
            bloklar, t_rs = olc(bayt_sifrele, veri, acik)
            cozulen, t_rc = olc(bayt_coz, bloklar, gizli)
            assert cozulen == veri
            blok_basi_sif = t_rs / len(bloklar)
            blok_basi_coz = t_rc / len(bloklar)
            rsa = f"{sure_yaz(t_rs)} / {sure_yaz(t_rc)}"
        else:
            rsa = f"~{sure_yaz(blok_sayisi * blok_basi_sif)} / ~{sure_yaz(blok_sayisi * blok_basi_coz)}"

        print(f"{boyut_yaz(boyut):>7}  {blok_sayisi:>6}  {rsa:>22}  {blok_sayisi * k:>11,}  "
              f"{sure_yaz(t_hs) + ' / ' + sure_yaz(t_hc):>20}  {len(paket):>12,}")

    print("\n~ tahmini: ölçülen blok başına süre x blok sayısı.")
    print("Sadece RSA'da çıktı her 245 bayt için 256 bayt (%4,5 büyüme), hibritte sabit 292 bayt ek.")
    print("Hibrit çözmenin neredeyse tamamı tek bir RSA bloğunu (AES anahtarını) çözmek.")


if __name__ == "__main__":
    main()
