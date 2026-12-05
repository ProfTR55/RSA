"""Ek özellik testleri: RSA + AES hibrit şifreleme.

Çalıştırma:  python test_hibrit.py
pytest ile de çalışır:  python -m pytest test_hibrit.py
"""

import secrets
import sys
import time

from hibrit import BASLIK_BAYT, hibrit_coz, hibrit_sifrele, paket_ek_yuku
from test_mesajlar import _anahtar, _baska_anahtar, _mesaj_listesi


def _cozulemez(paket: bytes, gizli, orijinal: bytes) -> bool:
    """Paket hata veriyorsa ya da orijinalden farklı veri çıkıyorsa True."""
    try:
        return hibrit_coz(paket, gizli) != orijinal
    except ValueError:
        return True


def test_farkli_mesajlar_hibrit():
    acik, gizli = _anahtar()
    for ad, mesaj in _mesaj_listesi(acik.n):
        veri = mesaj.encode("utf-8")
        assert hibrit_coz(hibrit_sifrele(veri, acik), gizli) == veri, ad


def test_buyuk_ikili_veri():
    acik, gizli = _anahtar()
    for boyut in (0, 1, 1000, 1_000_000):
        veri = secrets.token_bytes(boyut)
        assert hibrit_coz(hibrit_sifrele(veri, acik), gizli) == veri, boyut


def test_paket_boyutu():
    acik, _ = _anahtar()
    veri = b"x" * 1000
    paket = hibrit_sifrele(veri, acik)
    assert paket_ek_yuku(acik.n) == 8 + 256 + 12 + 16 == 292     # başlık + RSA blok + nonce + etiket
    assert len(paket) == len(veri) + 292


def test_ayni_veri_her_seferinde_farkli_paket():
    acik, gizli = _anahtar()
    p1 = hibrit_sifrele(b"Ayni veri", acik)
    p2 = hibrit_sifrele(b"Ayni veri", acik)
    assert p1 != p2          # AES anahtarı, nonce ve RSA dolgusu her seferinde yeni
    assert hibrit_coz(p1, gizli) == hibrit_coz(p2, gizli) == b"Ayni veri"


def test_yanlis_anahtar_cozemez():
    acik, _ = _anahtar()
    _, baska_gizli = _baska_anahtar()
    paket = hibrit_sifrele(b"Sadece dogru anahtar acar", acik)
    assert _cozulemez(paket, baska_gizli, b"Sadece dogru anahtar acar")


def test_aes_kismi_degisirse_kesin_fark_edilir():
    acik, gizli = _anahtar()
    paket = bytearray(hibrit_sifrele(b"Bu veri degistirilmemeli", acik))
    paket[-20] ^= 1          # şifreli verinin içinden tek bir bit (son 16 bayt etiket)
    try:
        hibrit_coz(bytes(paket), gizli)
        assert False, "değişiklik fark edilmedi"
    except ValueError as hata:
        assert "AES doğrulaması" in str(hata)     # GCM etiketi yakaladı


def test_sifreli_anahtar_degisirse_fark_edilir():
    acik, gizli = _anahtar()
    paket = bytearray(hibrit_sifrele(b"veri", acik))
    paket[BASLIK_BAYT + 100] ^= 1                 # RSA ile şifreli AES anahtarından bir bit
    assert _cozulemez(bytes(paket), gizli, b"veri")


def test_hibrit_olmayan_dosya_reddedilir():
    _, gizli = _anahtar()
    for bozuk in (b"", b"RIFF\x00\x00\x00\x00WAVEfmt ", b"RSAAES"):
        try:
            hibrit_coz(bozuk, gizli)
            assert False, "hata vermeliydi"
        except ValueError:
            pass


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print("Anahtarlar üretiliyor (2048 bit, iki çift)...")
    _anahtar()
    _baska_anahtar()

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
        print(f"  {durum:<6} {ad:<50} {sure:8.1f} ms")
    print(f"\n{gecen}/{len(testler)} test geçti")
    if gecen != len(testler):
        sys.exit(1)


if __name__ == "__main__":
    main()
