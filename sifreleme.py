"""Görev 3 ve 4: RSA ile şifreleme ve şifre çözme.

RSA'nın kendisi tek satır:
  şifreleme : c = m^e mod n   (açık anahtarla, herkes yapabilir)
  çözme     : m = c^d mod n   (gizli anahtarla, sadece anahtar sahibi)

Ama m bir tamsayı olmalı ve m < n olmalı. Bir metni şifrelemek için:
  metin -> UTF-8 baytları -> parçalara böl -> her parçaya dolgu ekle
        -> bloğu tamsayıya çevir -> m^e mod n
Dolgu (PKCS#1 v1.5) iki iş görür: aynı mesaj her seferinde farklı şifreli
metin verir ve bloğun başındaki sıfır baytlar kaybolmaz.
"""

import json
import secrets
from pathlib import Path

from anahtar import AcikAnahtar, GizliAnahtar
from matematik import mod_us

DOLGU_EK_BAYT = 11      # 00 + 02 + en az 8 rastgele bayt + 00 = 11 bayt


def blok_bayt_sayisi(n: int) -> int:
    """n'nin bayt cinsinden uzunluğu (k). 2048 bitlik n için 256 bayt."""
    return (n.bit_length() + 7) // 8


def sayi_sifrele(m: int, acik: AcikAnahtar) -> int:
    """RSA'nın çekirdeği: c = m^e mod n."""
    if not 0 <= m < acik.n:
        raise ValueError("m, 0 ile n-1 arasında olmalı")
    return mod_us(m, acik.e, acik.n)


def sayi_coz(c: int, gizli: GizliAnahtar) -> int:
    """RSA'nın çekirdeği: m = c^d mod n."""
    if not 0 <= c < gizli.n:
        raise ValueError("c, 0 ile n-1 arasında olmalı")
    return mod_us(c, gizli.d, gizli.n)


def dolgu_ekle(veri: bytes, k: int) -> bytes:
    """PKCS#1 v1.5 şifreleme dolgusu, toplam k bayt:

        00 | 02 | PS (rastgele, sıfır olmayan baytlar) | 00 | veri

    Baştaki 00 sayesinde bloğun tamsayı değeri n'den küçük kalır.
    02 bu bloğun şifreleme dolgusu olduğunu gösterir. PS her seferinde
    rastgele olduğu için aynı mesaj farklı şifreli metin verir. PS'de 0
    olmaması şart, çünkü çözerken verinin başladığı yeri PS'den sonraki
    ilk 00 baytından buluyoruz.
    """
    ps_uzunluk = k - 3 - len(veri)
    if ps_uzunluk < 8:
        raise ValueError("Veri bu anahtar için çok uzun")
    ps = bytes(secrets.randbelow(255) + 1 for _ in range(ps_uzunluk))    # her bayt 1..255
    return b"\x00\x02" + ps + b"\x00" + veri


def dolgu_kaldir(blok: bytes) -> bytes:
    """dolgu_ekle()'nin tersi. Dolgu yapısı bozuksa hata verir.

    Yanlış anahtarla çözülen blok rastgele baytlara döner ve neredeyse hiç
    00 02 ile başlamaz, yanlış anahtar bu kontrolde yakalanır.
    """
    hata = "Şifre çözülemedi: dolgu hatalı (yanlış anahtar veya bozuk veri)"
    if len(blok) < DOLGU_EK_BAYT or blok[0] != 0x00 or blok[1] != 0x02:
        raise ValueError(hata)
    ayirici = blok.find(b"\x00", 2)
    if ayirici < 10:            # PS en az 8 bayt (indeks 2..9), ayırıcı en erken 10'da
        raise ValueError(hata)
    return blok[ayirici + 1:]


def bayt_sifrele(veri: bytes, acik: AcikAnahtar) -> list[int]:
    """Bayt dizisini RSA ile şifreler, her blok için bir tamsayı döndürür."""
    k = blok_bayt_sayisi(acik.n)
    parca_boyu = k - DOLGU_EK_BAYT                 # 2048 bit için 245 bayt
    if parca_boyu < 1:
        raise ValueError("Anahtar çok küçük, dolgu sığmıyor")
    parcalar = [veri[i:i + parca_boyu] for i in range(0, len(veri), parca_boyu)]
    if not parcalar:
        parcalar = [b""]                          # boş mesaj da bir blok olarak şifrelenir
    sifreli = []
    for parca in parcalar:
        blok = dolgu_ekle(parca, k)
        m = int.from_bytes(blok, "big")           # k baytlık blok -> tamsayı
        sifreli.append(sayi_sifrele(m, acik))
    return sifreli


def bayt_coz(sifreli: list[int], gizli: GizliAnahtar) -> bytes:
    """bayt_sifrele()'nin tersi."""
    k = blok_bayt_sayisi(gizli.n)
    sonuc = bytearray()
    for c in sifreli:
        m = sayi_coz(c, gizli)
        blok = m.to_bytes(k, "big")               # baştaki 00 baytı geri gelir
        sonuc += dolgu_kaldir(blok)
    return bytes(sonuc)


def sifrele(mesaj: str, acik: AcikAnahtar) -> list[int]:
    """Metni şifreler. Türkçe karakterler UTF-8 ile bayta çevrilir."""
    return bayt_sifrele(mesaj.encode("utf-8"), acik)


def coz(sifreli: list[int], gizli: GizliAnahtar) -> str:
    """Şifreli blokları çözüp metni geri verir."""
    return bayt_coz(sifreli, gizli).decode("utf-8")


def sifreli_kaydet(sifreli: list[int], n: int, yol: str | Path) -> Path:
    """Şifreli blokları JSON dosyasına hex olarak yazar (her blok k bayt)."""
    k = blok_bayt_sayisi(n)
    veri = {
        "yontem": "RSA + PKCS#1 v1.5 dolgu",
        "n_bit": n.bit_length(),
        "blok_bayt": k,
        "blok_sayisi": len(sifreli),
        "bloklar": [c.to_bytes(k, "big").hex() for c in sifreli],
    }
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(veri, indent=2), encoding="utf-8")
    return yol


def sifreli_yukle(yol: str | Path) -> list[int]:
    veri = json.loads(Path(yol).read_text(encoding="utf-8"))
    return [int(blok, 16) for blok in veri["bloklar"]]
