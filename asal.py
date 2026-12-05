"""Görev 1: Python ile asal sayı belirleme.

Üç yöntem var, her biri farklı bir iş için:
  eratosten_elegi(N) : N'e kadar bütün asalları listeler (küçük sayılar için)
  asal_mi_deneme(n)  : tek bir sayıyı kesin olarak test eder ama √n'e kadar
                       bölme yaptığı için büyük sayılarda kullanılamaz
  miller_rabin(n)    : olasılıksal test, 1024 bitlik bir sayıyı milisaniyeler
                       içinde test eder. RSA anahtarı için kullandığımız yöntem
fermat_testi() sadece karşılaştırma için var (Carmichael sayılarında yanılır).
asal_uret(bit) rastgele aday seçip Miller-Rabin'den geçene kadar dener.
"""

import secrets

from matematik import mod_us

MR_TUR_SAYISI = 40      # yanılma olasılığı en fazla 4^-40 ≈ 10^-24


def eratosten_elegi(limit: int) -> list[int]:
    """limit dahil, limit'e kadar olan bütün asal sayıları döndürür.

    2'den başlar, her asalın katlarını listeden siler. Silinmeden kalanlar
    asaldır. Katları silmeye i*i'den başlarız çünkü daha küçük katlar
    (2i, 3i ...) daha küçük asallar tarafından zaten silinmiştir.
    """
    if limit < 2:
        return []
    asal_mi = bytearray([1]) * (limit + 1)     # her sayı için 1 bayt: 1 = asal adayı
    asal_mi[0] = 0
    asal_mi[1] = 0
    i = 2
    while i * i <= limit:
        if asal_mi[i]:
            for kat in range(i * i, limit + 1, i):
                asal_mi[kat] = 0
        i += 1
    return [sayi for sayi in range(limit + 1) if asal_mi[sayi]]


# Miller-Rabin'den önce hızlı eleme için ilk asallar: 2, 3, 5, ..., 997
KUCUK_ASALLAR = eratosten_elegi(1000)


def en_kucuk_bolen(n: int) -> int:
    """n'nin 1'den büyük en küçük böleni. n asalsa n'nin kendisi döner.

    Neden √n'e kadar? n = a * b ise a ile b'den en az biri √n'den küçük
    veya eşittir. √n'e kadar bölen yoksa √n'den büyük bölen de yoktur.
    2'den sonra sadece tek sayılara bakarız, çift bölen varsa 2 zaten böler.
    """
    if n % 2 == 0:
        return 2
    bolen = 3
    while bolen * bolen <= n:
        if n % bolen == 0:
            return bolen
        bolen += 2
    return n


def asal_mi_deneme(n: int) -> bool:
    """Deneme bölmesi ile kesin asallık testi."""
    if n < 2:
        return False
    return en_kucuk_bolen(n) == n


def fermat_testi(n: int, a: int = 2) -> bool:
    """Fermat testi: n asalsa a^(n-1) ≡ 1 (mod n) olmak zorundadır.

    Tersi doğru değil. 561 = 3 * 11 * 17 gibi Carmichael sayıları bileşik
    oldukları halde bu testi geçer. Miller-Rabin bu açığı kapatır.
    """
    if n < 2:
        return False
    if n in (2, 3):
        return True
    return mod_us(a, n - 1, n) == 1


def miller_rabin(n: int, tur: int = MR_TUR_SAYISI) -> bool:
    """Miller-Rabin asallık testi.

    n - 1 = 2^s * d (d tek) olarak yazılır. n asalsa her a için şu dizi
        a^d, a^(2d), a^(4d), ..., a^(2^(s-1) * d)   (mod n)
    ya 1 ile başlar ya da bir yerde n-1 (yani -1) değerine ulaşır.
    Bu olmazsa a, n'nin bileşik olduğunun 'tanığı'dır ve n kesin bileşiktir.
    Bileşik bir sayı tek turda en fazla 1/4 olasılıkla testi geçer,
    40 tur geçmesinin olasılığı en fazla 4^-40.
    """
    if n < 2:
        return False
    for p in KUCUK_ASALLAR:                # önce küçük asallara bölünüyor mu bak
        if n == p:
            return True
        if n % p == 0:
            return False

    d = n - 1
    s = 0
    while d % 2 == 0:                      # n - 1 = 2^s * d
        d //= 2
        s += 1

    for _ in range(tur):
        a = secrets.randbelow(n - 3) + 2   # 2 <= a <= n-2
        x = mod_us(a, d, n)
        if x == 1 or x == n - 1:
            continue                       # bu a tanık değil, sonraki tura geç
        tanik = True
        for _ in range(s - 1):
            x = (x * x) % n                # bir sonraki terim: kare al
            if x == n - 1:
                tanik = False
                break
        if tanik:
            return False                   # a, n'nin bileşik olduğunu kanıtladı
    return True                            # bütün turları geçti: asal


def asal_uret(bit: int) -> int:
    """Tam olarak 'bit' uzunluğunda rastgele bir asal sayı üretir.

    En üstteki iki bit 1 yapılır: böylece iki tane k bitlik asalın çarpımı
    her zaman tam 2k bit olur (sadece en üst bit 1 olsaydı çarpım bazen
    2k-1 bit çıkardı). En alttaki bit 1 yapılır çünkü çift sayılar asal olamaz.
    """
    if bit < 2:
        raise ValueError("Bit uzunluğu en az 2 olmalı")
    while True:
        aday = secrets.randbits(bit)
        aday |= (1 << (bit - 1)) | (1 << (bit - 2))   # en üst iki bit 1
        aday |= 1                                      # tek sayı
        if miller_rabin(aday):
            return aday
