"""Görev 5: Kodun farklı mesajlarla test edilmesi.

Çalıştırma:  python test_mesajlar.py
pytest ile de çalışır:  python -m pytest test_mesajlar.py
"""

import random
import sys
import time
from functools import lru_cache

from asal import asal_mi_deneme, eratosten_elegi, fermat_testi, miller_rabin
from anahtar import AcikAnahtar, GizliAnahtar, anahtar_uret
from matematik import ebob, mod_ters, mod_us
from sifreleme import DOLGU_EK_BAYT, blok_bayt_sayisi, coz, sayi_coz, sayi_sifrele, sifrele

ANAHTAR_BIT = 2048

PARAGRAF = (
    "RSA, 1977 yılında Rivest, Shamir ve Adleman tarafından yayımlanan açık "
    "anahtarlı bir şifreleme yöntemidir. Güvenliği, iki büyük asal sayının "
    "çarpımını çarpanlarına ayırmanın çok zor olmasına dayanır. Açık anahtar "
    "herkesle paylaşılır, gizli anahtar ise sadece alıcıda kalır. "
)
UZUN_METIN = "".join(f"{i}. paragraf: {PARAGRAF}" for i in range(1, 5))


@lru_cache(maxsize=None)
def _anahtar() -> tuple[AcikAnahtar, GizliAnahtar]:
    return anahtar_uret(ANAHTAR_BIT)


@lru_cache(maxsize=None)
def _baska_anahtar() -> tuple[AcikAnahtar, GizliAnahtar]:
    return anahtar_uret(ANAHTAR_BIT)


def _mesaj_listesi(n: int) -> list[tuple[str, str]]:
    parca = blok_bayt_sayisi(n) - DOLGU_EK_BAYT        # 2048 bit için 245 bayt
    return [
        ("Kısa ASCII", "Merhaba hocam"),
        ("Türkçe karakterler", "Şifreli mesaj: ğüşıöç ĞÜŞİÖÇ"),
        ("Tek karakter", "A"),
        ("Boş mesaj", ""),
        ("Rakamlar", "0123456789"),
        ("Özel karakterler", "!@#$%^&*()_+-=[]{};:'\",.<>/?\\|`~"),
        ("Satır sonu ve sekme", "1. satır\n2. satır\tsekme"),
        ("Emoji (4 baytlık UTF-8)", "RSA \U0001F510 test \U0001F642"),
        (f"Tam bir blok ({parca} bayt)", "x" * parca),
        (f"Bir blok + 1 bayt ({parca + 1})", "x" * (parca + 1)),
        ("Blok sınırında bölünen 'ş'", "a" * (parca - 1) + "ş"),
        ("Uzun metin (çok blok)", UZUN_METIN),
    ]


# ------------------------------------------------------------- asal testleri
def test_eratosten_elegi():
    assert eratosten_elegi(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
    assert len(eratosten_elegi(100)) == 25
    assert len(eratosten_elegi(10_000)) == 1229          # bilinen değer: π(10^4) = 1229


def test_asal_yontemleri_ayni_sonucu_veriyor():
    elek = set(eratosten_elegi(5000))
    for n in range(5001):
        beklenen = n in elek
        assert asal_mi_deneme(n) == beklenen, n
        assert miller_rabin(n) == beklenen, n


def test_bilinen_buyuk_sayilar():
    mersenne_asallari = [2**31 - 1, 2**61 - 1, 2**89 - 1, 2**127 - 1, 2**521 - 1, 2**1279 - 1]
    for p in mersenne_asallari:
        assert miller_rabin(p)
    assert not miller_rabin(2**32 + 1)        # 641 × 6700417 (Euler, 1732)
    assert not miller_rabin(2**67 - 1)        # 193707721 × 761838257287 (Cole, 1903)
    assert not miller_rabin((2**61 - 1) * (2**89 - 1))
    assert asal_mi_deneme(2**31 - 1)
    assert not asal_mi_deneme(2**32 + 1)


def test_carmichael_fermati_kandirir_miller_rabini_kandiramaz():
    # 9624742921 = 1171 × 2341 × 3511. Çarpanları 1000'den büyük olduğu için
    # küçük asal elemesine takılmaz, onu Miller-Rabin turları yakalamak zorunda.
    for n in [561, 1105, 1729, 2465, 2821, 6601, 8911, 9624742921]:
        assert fermat_testi(n), n             # Fermat yanılıyor: "asal" diyor
        assert not miller_rabin(n), n         # Miller-Rabin doğru: bileşik
        assert not asal_mi_deneme(n), n


# ---------------------------------------------------------- matematik testleri
def test_mod_us_pow_ile_ayni():
    rnd = random.Random(1)
    for _ in range(300):
        taban, us, mod = rnd.getrandbits(512), rnd.getrandbits(512), rnd.getrandbits(512) | 1
        assert mod_us(taban, us, mod) == pow(taban, us, mod)
    assert mod_us(5, 0, 7) == 1
    assert mod_us(0, 5, 7) == 0
    assert mod_us(5, 3, 1) == 0


def test_mod_ters():
    assert mod_ters(17, 3120) == 2753
    assert mod_ters(3, 11) == 4               # 3 × 4 = 12 ≡ 1 (mod 11)
    rnd = random.Random(2)
    for _ in range(300):
        m = rnd.getrandbits(256) | 1
        e = rnd.getrandbits(64) | 1
        if ebob(e, m) == 1:
            assert (e * mod_ters(e, m)) % m == 1
            assert mod_ters(e, m) == pow(e, -1, m)
    try:
        mod_ters(6, 9)                        # EBOB(6, 9) = 3, ters yok
        assert False, "hata vermeliydi"
    except ValueError:
        pass


# ---------------------------------------------------------------- RSA testleri
def test_ders_kitabi_ornegi():
    p, q, e = 61, 53, 17
    n, phi = p * q, (p - 1) * (q - 1)
    d = mod_ters(e, phi)
    assert (n, phi, d) == (3233, 3120, 2753)
    acik, gizli = AcikAnahtar(n, e), GizliAnahtar(n, e, d, p, q)
    assert sayi_sifrele(65, acik) == 2790
    assert sayi_coz(2790, gizli) == 65


def test_kucuk_anahtarda_butun_m_degerleri():
    # 0..3232 arasındaki HER sayı doğru çözülmeli. Bunların içinde 61'in ve 53'ün
    # katları da var (n ile ortak böleni olan m), RSA onlarda da çalışır.
    acik = AcikAnahtar(3233, 17)
    gizli = GizliAnahtar(3233, 17, 2753, 61, 53)
    for m in range(3233):
        assert sayi_coz(sayi_sifrele(m, acik), gizli) == m, m


def test_anahtar_ozellikleri():
    acik, gizli = _anahtar()
    phi = (gizli.p - 1) * (gizli.q - 1)
    assert gizli.p != gizli.q
    assert gizli.p * gizli.q == gizli.n == acik.n
    assert gizli.n.bit_length() == ANAHTAR_BIT
    assert miller_rabin(gizli.p) and miller_rabin(gizli.q)
    assert ebob(gizli.e, phi) == 1
    assert (gizli.e * gizli.d) % phi == 1


def test_farkli_mesajlar():
    acik, gizli = _anahtar()
    for ad, mesaj in _mesaj_listesi(acik.n):
        assert coz(sifrele(mesaj, acik), gizli) == mesaj, ad


def test_ayni_mesaj_her_seferinde_farkli_sifrelenir():
    acik, gizli = _anahtar()
    c1 = sifrele("Aynı mesaj", acik)
    c2 = sifrele("Aynı mesaj", acik)
    assert c1 != c2                           # rastgele dolgu sayesinde
    assert coz(c1, gizli) == coz(c2, gizli) == "Aynı mesaj"


def test_yanlis_anahtar_cozemez():
    acik, _ = _anahtar()
    _, baska_gizli = _baska_anahtar()
    mesaj = "Bu mesajı sadece doğru anahtar açar"
    sifreli = sifrele(mesaj, acik)
    try:
        sonuc = coz(sifreli, baska_gizli)
    except ValueError:
        return                                # beklenen: dolgu kontrolü yakaladı
    assert sonuc != mesaj


def test_bozulan_sifreli_metin_fark_edilir():
    acik, gizli = _anahtar()
    mesaj = "Tek bit değişirse ne olur?"
    sifreli = sifrele(mesaj, acik)
    sifreli[0] ^= 1                           # şifreli bloğun son bitini çevir
    try:
        sonuc = coz(sifreli, gizli)
    except ValueError:
        return
    assert sonuc != mesaj


# ------------------------------------------------------------ çalıştırıcı
def mesaj_tablosu_yazdir() -> None:
    acik, gizli = _anahtar()
    print(f"\nFARKLI MESAJLARLA TEST ({ANAHTAR_BIT} bit anahtar, e = {acik.e})")
    print(f"{'Mesaj türü':<32}{'Karakter':>9}{'Bayt':>7}{'Blok':>6}"
          f"{'Şifreleme':>12}{'Çözme':>10}  Sonuç")
    print("-" * 84)
    for ad, mesaj in _mesaj_listesi(acik.n):
        bas = time.perf_counter()
        sifreli = sifrele(mesaj, acik)
        t_sif = (time.perf_counter() - bas) * 1000
        bas = time.perf_counter()
        cozulen = coz(sifreli, gizli)
        t_coz = (time.perf_counter() - bas) * 1000
        sonuc = "OK" if cozulen == mesaj else "HATA"
        print(f"{ad:<32}{len(mesaj):>9}{len(mesaj.encode('utf-8')):>7}{len(sifreli):>6}"
              f"{t_sif:>9.1f} ms{t_coz:>7.1f} ms  {sonuc}")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print(f"Anahtarlar üretiliyor ({ANAHTAR_BIT} bit, iki çift)...")
    bas = time.perf_counter()
    _anahtar()
    _baska_anahtar()
    print(f"Hazır ({time.perf_counter() - bas:.2f} sn)\n")

    testler = [(ad, f) for ad, f in globals().items() if ad.startswith("test_") and callable(f)]
    gecen = 0
    for ad, fonksiyon in testler:
        bas = time.perf_counter()
        try:
            fonksiyon()
            durum = "OK"
            gecen += 1
        except AssertionError as hata:
            durum = f"HATA {hata}"
        sure = (time.perf_counter() - bas) * 1000
        print(f"  {durum:<6} {ad:<60} {sure:8.1f} ms")
    print(f"\n{gecen}/{len(testler)} test geçti")

    mesaj_tablosu_yazdir()
    if gecen != len(testler):
        sys.exit(1)


if __name__ == "__main__":
    main()
