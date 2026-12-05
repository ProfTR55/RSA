"""Python ile RSA: komut satırı programı.

Komutlar:
  python main.py anahtar-uret --bit 2048
  python main.py sifrele --mesaj "Merhaba hocam"
  python main.py coz
  python main.py asal-test 561
  python main.py asal-listele 100
  python main.py asal-uret --bit 512
  python main.py us-al 77 17 3233
  python main.py mod-ters 17 3120
  python main.py demo
  python main.py hibrit-sifrele --mesaj "Merhaba hocam"     (ek: RSA + AES)
  python main.py hibrit-coz
"""

import argparse
import sys
import textwrap
import time
from pathlib import Path

from asal import (KUCUK_ASALLAR, MR_TUR_SAYISI, asal_mi_deneme, asal_uret, en_kucuk_bolen,
                  eratosten_elegi, fermat_testi, miller_rabin)
from anahtar import (AcikAnahtar, GizliAnahtar, acik_anahtar_yukle, anahtar_uret,
                     anahtarlari_kaydet, gizli_anahtar_yukle)
from matematik import ebob, mod_ters, mod_us
from sifreleme import (DOLGU_EK_BAYT, bayt_coz, bayt_sifrele, blok_bayt_sayisi,
                       sayi_coz, sayi_sifrele, sifreli_kaydet, sifreli_yukle)

DENEME_BOLME_BIT_SINIRI = 48      # bunun üstünde deneme bölmesi saniyeler/yıllar sürer
ASAL_LISTELE_SINIRI = 10_000_000


def kisalt(sayi: int, uc: int = 12) -> str:
    """Çok uzun sayıları baştan ve sondan kısaltarak gösterir."""
    s = str(sayi)
    if len(s) <= 2 * uc + 3:
        return s
    return f"{s[:uc]}...{s[-uc:]} ({len(s)} basamak)"


def _veriyi_goster(veri: bytes, cikti: str | None) -> None:
    """Çözülen veriyi dosyaya yazar ya da metinse ekrana basar."""
    if cikti:
        Path(cikti).write_bytes(veri)
        print(f"Kaydedildi    : {cikti}")
        return
    try:
        metin = veri.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Çözülen veri metin değil (örneğin bir ses dosyası), --cikti ile dosyaya yazdırın")
    print("Mesaj         :")
    print(metin)


def _veri_oku(args: argparse.Namespace) -> bytes:
    if args.mesaj is not None:
        return args.mesaj.encode("utf-8")
    return Path(args.dosya).read_bytes()


# ----------------------------------------------------------------- anahtar-uret
def komut_anahtar_uret(args: argparse.Namespace) -> None:
    if args.bit < 2048:
        print(f"Uyarı: {args.bit} bit sadece deneme içindir, gerçek kullanımda en az 2048 bit önerilir.")
    print(f"{args.bit} bitlik RSA anahtarı üretiliyor...")
    bas = time.perf_counter()
    acik, gizli = anahtar_uret(args.bit)
    sure = time.perf_counter() - bas

    phi = (gizli.p - 1) * (gizli.q - 1)
    print(f"  p            : {kisalt(gizli.p)}  ({gizli.p.bit_length()} bit asal)")
    print(f"  q            : {kisalt(gizli.q)}  ({gizli.q.bit_length()} bit asal)")
    print(f"  n = p × q    : {kisalt(gizli.n)}  ({gizli.n.bit_length()} bit)")
    print(f"  φ(n)         : {kisalt(phi)}")
    print(f"  e            : {gizli.e}   EBOB(e, φ(n)) = {ebob(gizli.e, phi)}")
    print(f"  d            : {kisalt(gizli.d)}  ({gizli.d.bit_length()} bit)")
    print(f"  Kontrol      : (e × d) mod φ(n) = {(gizli.e * gizli.d) % phi}")
    print(f"  Süre         : {sure:.2f} sn")

    acik_yol, gizli_yol = anahtarlari_kaydet(acik, gizli, args.klasor)
    print(f"Açık anahtar  -> {acik_yol}")
    print(f"Gizli anahtar -> {gizli_yol}  (bu dosyayı kimseyle paylaşma)")


# ---------------------------------------------------------------------- sifrele
def komut_sifrele(args: argparse.Namespace) -> None:
    acik = acik_anahtar_yukle(args.anahtar)
    veri = _veri_oku(args)

    bas = time.perf_counter()
    sifreli = bayt_sifrele(veri, acik)
    sure = time.perf_counter() - bas
    sifreli_kaydet(sifreli, acik.n, args.cikti)

    k = blok_bayt_sayisi(acik.n)
    ilk_blok = sifreli[0].to_bytes(k, "big").hex()
    print(f"Anahtar       : {acik.n.bit_length()} bit, e = {acik.e}")
    print(f"Mesaj         : {len(veri)} bayt")
    print(f"Blok yapısı   : {k} bayt blok, blok başına en fazla {k - DOLGU_EK_BAYT} bayt veri")
    print(f"Blok sayısı   : {len(sifreli)}")
    print(f"İlk blok (hex): {ilk_blok[:48]}...")
    print(f"Süre          : {sure * 1000:.1f} ms")
    print(f"Şifreli dosya : {args.cikti}")


# -------------------------------------------------------------------------- coz
def komut_coz(args: argparse.Namespace) -> None:
    gizli = gizli_anahtar_yukle(args.anahtar)
    sifreli = sifreli_yukle(args.girdi)

    bas = time.perf_counter()
    veri = bayt_coz(sifreli, gizli)
    sure = time.perf_counter() - bas

    print(f"Blok sayısı   : {len(sifreli)}")
    print(f"Çözülen veri  : {len(veri)} bayt")
    print(f"Süre          : {sure * 1000:.1f} ms")
    _veriyi_goster(veri, args.cikti)


# ------------------------------------------------------- hibrit (RSA + AES)
def _hibrit_modulu():
    # cryptography sadece burada yükleniyor: RSA komutları onsuz da çalışsın
    try:
        import hibrit
    except ImportError:
        raise ValueError("Hibrit şifreleme için cryptography gerekli: pip install -r requirements.txt")
    return hibrit


def komut_hibrit_sifrele(args: argparse.Namespace) -> None:
    hibrit = _hibrit_modulu()
    acik = acik_anahtar_yukle(args.anahtar)
    veri = _veri_oku(args)

    bas = time.perf_counter()
    paket = hibrit.hibrit_sifrele(veri, acik)
    sure = time.perf_counter() - bas
    Path(args.cikti).write_bytes(paket)

    k = blok_bayt_sayisi(acik.n)
    print(f"Veri          : {len(veri)} bayt")
    print(f"AES anahtarı  : rastgele {hibrit.AES_ANAHTAR_BAYT} bayt (AES-256), "
          f"RSA ile şifrelendi -> {k} bayt")
    print(f"Paket         : başlık {hibrit.BASLIK_BAYT} + şifreli anahtar {k} + nonce {hibrit.NONCE_BAYT}"
          f" + şifreli veri {len(veri)} + etiket {hibrit.ETIKET_BAYT} = {len(paket)} bayt")
    print(f"Süre          : {sure * 1000:.1f} ms")
    print(f"Paket dosyası : {args.cikti}")


def komut_hibrit_coz(args: argparse.Namespace) -> None:
    hibrit = _hibrit_modulu()
    gizli = gizli_anahtar_yukle(args.anahtar)
    paket = Path(args.girdi).read_bytes()

    bas = time.perf_counter()
    veri = hibrit.hibrit_coz(paket, gizli)
    sure = time.perf_counter() - bas

    print(f"Paket         : {len(paket)} bayt")
    print("Adımlar       : AES anahtarı RSA ile çözüldü, AES-GCM etiketi doğrulandı")
    print(f"Çözülen veri  : {len(veri)} bayt")
    print(f"Süre          : {sure * 1000:.1f} ms")
    _veriyi_goster(veri, args.cikti)


# -------------------------------------------------------------------- asal-test
def _mr_aciklama(n: int, asal: bool) -> str:
    """Miller-Rabin sonucunun hangi aşamada belli olduğunu söyler."""
    for p in KUCUK_ASALLAR:                 # miller_rabin() ile aynı ön eleme
        if n == p:
            return "1000'den küçük asallar listesinde"
        if n % p == 0:
            return f"ön eleme: {p} ile bölünüyor, tur gerekmedi"
    return f"{MR_TUR_SAYISI} turun hepsini geçti" if asal else "tanık bulundu"


def komut_asal_test(args: argparse.Namespace) -> None:
    n = args.sayi
    print(f"Sayı: {kisalt(n)} ({n.bit_length()} bit)")

    if n < 2:
        print("  2'den küçük sayılar asal değildir.")
        return

    if n.bit_length() <= DENEME_BOLME_BIT_SINIRI:
        bas = time.perf_counter()
        bolen = en_kucuk_bolen(n)
        sure = (time.perf_counter() - bas) * 1000
        sonuc = "ASAL" if bolen == n else f"BİLEŞİK ({n} = {bolen} × {n // bolen})"
        print(f"  Deneme bölmesi {sure:10.3f} ms   {sonuc}")
    else:
        print(f"  Deneme bölmesi       atlandı   {n.bit_length()} bit için yaklaşık "
              f"2^{n.bit_length() // 2 - 1} bölme gerekir")

    bas = time.perf_counter()
    fermat = fermat_testi(n)
    sure_f = (time.perf_counter() - bas) * 1000
    bas = time.perf_counter()
    mr = miller_rabin(n)
    sure_mr = (time.perf_counter() - bas) * 1000

    print(f"  Fermat (a=2)   {sure_f:10.3f} ms   {'ASAL' if fermat else 'BİLEŞİK'}")
    print(f"  Miller-Rabin   {sure_mr:10.3f} ms   {'ASAL' if mr else 'BİLEŞİK'} ({_mr_aciklama(n, mr)})")
    if fermat and not mr:
        print("  Not: Fermat testi yanıldı, bu sayı 2 tabanına göre sahte asal. "
              "561 gibi Carmichael sayıları n ile aralarında asal her tabanda yanıltır.")


# ----------------------------------------------------------------- asal-listele
def komut_asal_listele(args: argparse.Namespace) -> None:
    if args.limit > ASAL_LISTELE_SINIRI:
        raise ValueError(f"En fazla {ASAL_LISTELE_SINIRI:,} sayısına kadar listelenebilir")
    asallar = eratosten_elegi(args.limit)
    print(f"{args.limit} sayısına kadar {len(asallar)} asal var (Eratosten eleği):")
    if len(asallar) <= 300:
        print(textwrap.fill(" ".join(map(str, asallar)), width=78))
    else:
        bas = " ".join(map(str, asallar[:20]))
        son = " ".join(map(str, asallar[-10:]))
        print(f"{bas} ... {son}")


# --------------------------------------------------------------------- asal-uret
def komut_asal_uret(args: argparse.Namespace) -> None:
    bas = time.perf_counter()
    p = asal_uret(args.bit)
    sure = time.perf_counter() - bas
    print(f"{args.bit} bitlik asal sayı ({len(str(p))} basamak, {sure:.3f} sn):")
    print(textwrap.fill(str(p), width=78))


# -------------------------------------------------------------------------- demo
def _kucuk_e_sec(phi: int) -> int:
    """φ ile aralarında asal olan en küçük tek e (3, 5, 7, ...)."""
    e = 3
    while ebob(e, phi) != 1:
        e += 2
    return e


def _oklid_tablosu(e: int, m: int, girinti: str) -> int:
    """mod_ters(e, m) hesabını genişletilmiş Öklid tablosu olarak basar, d'yi döndürür."""
    adimlar = []
    d = mod_ters(e, m, adimlar)
    y_bir = None
    for bolunen, bolum, bolen, kalan, x, y in adimlar:
        satir = f"{girinti}  {bolunen:>8} = {bolum:>5} × {bolen:<8} + {kalan:<8}"
        if kalan != 0:
            satir += f"{kalan} = {m}·({x}) + {e}·({y})"
        if kalan == 1:
            y_bir = y
        print(satir.rstrip())
    print(f"{girinti}Kalan 1 olan satırda {e}'nin katsayısı {y_bir}, yani d = {y_bir} mod {m} = {d}")
    print(f"{girinti}Kontrol: {e} × {d} = {e * d} = {(e * d) // m} × {m} + {(e * d) % m}")
    return d


def _us_tablosu(taban: int, us: int, mod: int, girinti: str) -> int:
    """taban^us mod mod hesabını kare al ve çarp tablosu olarak basar, sonucu döndürür."""
    iz = []
    sonuc = mod_us(taban, us, mod, iz)
    gt = max(11, len(str(mod)))          # sütun genişlikleri büyük sayılarda da hizalı kalsın
    gs = max(5, len(str(mod)))
    print(f"{girinti}{taban}^{us} mod {mod}, üs ikilik tabanda {bin(us)[2:]} (bitler sağdan sola okunur):")
    print(f"{girinti}  bit   {'taban^(2^i)':>{gt}}   {'sonuç':>{gs}}")
    for bit, t, s in iz:
        print(f"{girinti}  {bit:>3}   {t:>{gt}}   {s:>{gs}}")
    print(f"{girinti}{taban}^{us} mod {mod} = {sonuc}")
    return sonuc


def komut_us_al(args: argparse.Namespace) -> None:
    if args.mod < 1 or args.us < 0:
        raise ValueError("mod en az 1, üs en az 0 olmalı")
    if args.us.bit_length() > 64:
        sonuc = mod_us(args.taban, args.us, args.mod)
        print(f"Üs {args.us.bit_length()} bit, tablo çok uzun olacağı için sadece sonuç: {kisalt(sonuc)}")
    else:
        sonuc = _us_tablosu(args.taban, args.us, args.mod, "")
    kontrol = pow(args.taban, args.us, args.mod)
    print(f"Python pow ile kontrol: {kisalt(kontrol)} ({'aynı' if kontrol == sonuc else 'FARKLI'})")


def komut_mod_ters(args: argparse.Namespace) -> None:
    e, m = args.e, args.m
    if not 1 < e < m:
        raise ValueError("1 < e < m olmalı")
    g = ebob(e, m)
    if g != 1:
        raise ValueError(f"EBOB({e}, {m}) = {g}, bu yüzden {e} sayısının mod {m} tersi yok")
    print(f"{e} sayısının mod {m} tersi (genişletilmiş Öklid):")
    _oklid_tablosu(e, m, "")


def komut_demo(args: argparse.Namespace) -> None:
    p, q = args.p, args.q
    for ad, sayi in (("p", p), ("q", q)):
        if not asal_mi_deneme(sayi):
            if sayi < 2:
                raise ValueError(f"{ad} = {sayi} asal değil")
            b = en_kucuk_bolen(sayi)
            raise ValueError(f"{ad} = {sayi} asal değil ({sayi} = {b} × {sayi // b})")
    if p == q:
        raise ValueError("p ve q farklı asallar olmalı")

    n = p * q
    phi = (p - 1) * (q - 1)

    if args.e is None:
        e = 17 if (17 < phi and ebob(17, phi) == 1) else _kucuk_e_sec(phi)
    else:
        e = args.e
        if not 1 < e < phi:
            raise ValueError(f"e, 1 ile φ(n) = {phi} arasında olmalı")
        if ebob(e, phi) != 1:
            raise ValueError(f"EBOB({e}, {phi}) = {ebob(e, phi)}, e ile φ(n) aralarında asal olmalı")

    if args.sayi is not None:
        if not 0 <= args.sayi < n:
            raise ValueError(f"Şifrelenecek sayı 0 ile n-1 = {n - 1} arasında olmalı")
        degerler = [args.sayi]
    else:
        if n <= 255:
            raise ValueError(f"n = {n}. Baytları (0-255) şifrelemek için n > 255 olmalı. "
                             f"Daha büyük p, q seçin ya da --sayi ile tek bir sayı şifreleyin.")
        degerler = list(args.mesaj.encode("utf-8"))

    print("RSA ADIM ADIM (küçük sayılarla, elle kontrol edilebilir)")
    print("=" * 64)
    print(f"ADIM 1  Asallar: p = {p}, q = {q} (deneme bölmesiyle ikisi de asal)")
    print(f"ADIM 2  n = p × q = {p} × {q} = {n}")
    print(f"ADIM 3  φ(n) = (p-1) × (q-1) = {p - 1} × {q - 1} = {phi}")
    print(f"ADIM 4  e = {e}, EBOB({e}, {phi}) = 1 olduğu için geçerli")

    print("ADIM 5  d = e^-1 mod φ(n), genişletilmiş Öklid ile:")
    d = _oklid_tablosu(e, phi, "        ")
    print(f"ADIM 6  Açık anahtar (n = {n}, e = {e})   Gizli anahtar (n = {n}, d = {d})")

    acik = AcikAnahtar(n=n, e=e)
    gizli = GizliAnahtar(n=n, e=e, d=d, p=p, q=q)

    print("ADIM 7  Şifreleme: c = m^e mod n")
    if args.sayi is None:
        print(f"        \"{args.mesaj}\" -> UTF-8 baytları: {degerler}")
    _us_tablosu(degerler[0], e, n, "        ")
    sifreli = [sayi_sifrele(m, acik) for m in degerler]
    print(f"        Bütün şifreli değerler: {sifreli}")

    print("ADIM 8  Çözme: m = c^d mod n")
    _us_tablosu(sifreli[0], d, n, "        ")
    cozulen = [sayi_coz(c, gizli) for c in sifreli]
    print(f"        Bütün çözülen değerler: {cozulen}")
    if args.sayi is None:
        print(f"        Baytlar -> metin: \"{bytes(cozulen).decode('utf-8')}\"")
    print(f"        Sonuç: {'OK, orijinal ile aynı' if cozulen == degerler else 'HATA, farklı'}")

    if args.sayi is None and len(set(degerler)) < len(degerler):
        print("ZAYIFLIK  Bayt bayt şifrelemede aynı bayt hep aynı şifreli değeri verir:")
        gorulen = {}
        for m, c in zip(degerler, sifreli):
            gorulen.setdefault(m, []).append(c)
        for m, cler in gorulen.items():
            if len(cler) > 1:
                print(f"          {m} ({chr(m) if 32 <= m < 127 else '?'}) -> {cler}")
        print("          Bu yüzden gerçek programda bloklar + rastgele dolgu kullanılıyor.")

    print("SALDIRGAN GÖZÜYLE  n açık anahtarda, saldırgan onu çarpanlarına ayırmayı dener:")
    b = en_kucuk_bolen(n)
    phi_k = (b - 1) * (n // b - 1)
    d_k = mod_ters(e, phi_k)
    print(f"          en_kucuk_bolen({n}) = {b} -> p = {b}, q = {n // b} -> φ = {phi_k} -> d = {d_k}")
    print("          Küçük n anında kırılır. 2048 bitlik n için aynı yol yaklaşık 2^1023 bölme ister.")


# ------------------------------------------------------------------------- main
def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # φ, × gibi karakterler Windows'ta da yazılsın

    parser = argparse.ArgumentParser(description="Python ile RSA (asal üretimi, anahtar, şifreleme, çözme)")
    sub = parser.add_subparsers(dest="komut", required=True)

    p = sub.add_parser("anahtar-uret", help="RSA anahtar çifti üret")
    p.add_argument("--bit", type=int, default=2048, help="Anahtar uzunluğu (varsayılan 2048)")
    p.add_argument("--klasor", default="anahtarlar", help="Anahtarların yazılacağı klasör")
    p.set_defaults(func=komut_anahtar_uret)

    p = sub.add_parser("sifrele", help="Mesajı açık anahtarla şifrele")
    p.add_argument("--anahtar", default="anahtarlar/acik_anahtar.json", help="Açık anahtar dosyası")
    kaynak = p.add_mutually_exclusive_group(required=True)
    kaynak.add_argument("--mesaj", help="Şifrelenecek metin")
    kaynak.add_argument("--dosya", help="Şifrelenecek dosya")
    p.add_argument("--cikti", default="sifreli.json", help="Şifreli çıktı dosyası")
    p.set_defaults(func=komut_sifrele)

    p = sub.add_parser("coz", help="Şifreli dosyayı gizli anahtarla çöz")
    p.add_argument("--anahtar", default="anahtarlar/gizli_anahtar.json", help="Gizli anahtar dosyası")
    p.add_argument("--girdi", default="sifreli.json", help="Şifreli dosya")
    p.add_argument("--cikti", help="Verilirse çözülen veri bu dosyaya yazılır")
    p.set_defaults(func=komut_coz)

    p = sub.add_parser("asal-test", help="Bir sayının asal olup olmadığını üç yöntemle test et")
    p.add_argument("sayi", type=int)
    p.set_defaults(func=komut_asal_test)

    p = sub.add_parser("asal-listele", help="Bir sayıya kadar bütün asalları listele")
    p.add_argument("limit", type=int)
    p.set_defaults(func=komut_asal_listele)

    p = sub.add_parser("asal-uret", help="Rastgele büyük asal üret")
    p.add_argument("--bit", type=int, default=512)
    p.set_defaults(func=komut_asal_uret)

    p = sub.add_parser("us-al", help="taban^us mod m hesabını kare al ve çarp tablosuyla göster")
    p.add_argument("taban", type=int)
    p.add_argument("us", type=int)
    p.add_argument("mod", type=int)
    p.set_defaults(func=komut_us_al)

    p = sub.add_parser("mod-ters", help="e sayısının mod m tersini genişletilmiş Öklid tablosuyla göster")
    p.add_argument("e", type=int)
    p.add_argument("m", type=int)
    p.set_defaults(func=komut_mod_ters)

    p = sub.add_parser("demo", help="Küçük sayılarla RSA'yı adım adım göster")
    p.add_argument("--p", type=int, default=61)
    p.add_argument("--q", type=int, default=53)
    p.add_argument("--e", type=int, default=None, help="Verilmezse 17, uygun değilse en küçük uygun e")
    p.add_argument("--mesaj", default="MERHABA")
    p.add_argument("--sayi", type=int, help="Mesaj yerine tek bir sayı şifrele (0 <= sayi < n)")
    p.set_defaults(func=komut_demo)

    p = sub.add_parser("hibrit-sifrele", help="Ek: veriyi AES ile, AES anahtarını RSA ile şifrele")
    p.add_argument("--anahtar", default="anahtarlar/acik_anahtar.json", help="Açık anahtar dosyası")
    kaynak = p.add_mutually_exclusive_group(required=True)
    kaynak.add_argument("--mesaj", help="Şifrelenecek metin")
    kaynak.add_argument("--dosya", help="Şifrelenecek dosya (boyut sınırı yok, ses dosyası da olur)")
    p.add_argument("--cikti", default="paket.bin", help="Hibrit paket dosyası")
    p.set_defaults(func=komut_hibrit_sifrele)

    p = sub.add_parser("hibrit-coz", help="Ek: hibrit paketi gizli anahtarla çöz")
    p.add_argument("--anahtar", default="anahtarlar/gizli_anahtar.json", help="Gizli anahtar dosyası")
    p.add_argument("--girdi", default="paket.bin", help="Hibrit paket dosyası")
    p.add_argument("--cikti", help="Verilirse çözülen veri bu dosyaya yazılır")
    p.set_defaults(func=komut_hibrit_coz)

    args = parser.parse_args()
    try:
        args.func(args)
    except (ValueError, FileNotFoundError) as hata:
        print(f"HATA: {hata}")
        sys.exit(1)


if __name__ == "__main__":
    main()
