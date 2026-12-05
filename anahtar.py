"""Görev 2: RSA anahtarlarının üretilmesi.

Adımlar:
  1) İki farklı büyük asal üret: p ve q          (asal.py, Miller-Rabin)
  2) n = p * q                                   (modül, herkes bilir)
  3) φ(n) = (p - 1) * (q - 1)                    (Euler fi fonksiyonu, gizli)
  4) e = 65537 seç, EBOB(e, φ(n)) = 1 olmalı     (açık üs)
  5) d = e^-1 mod φ(n)                           (gizli üs, genişletilmiş Öklid)

Açık anahtar (n, e), gizli anahtar (n, d). p ve q bilinirse φ(n) ve d
hemen hesaplanır, bu yüzden p, q ve φ(n) de gizli tutulur.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from asal import asal_uret
from matematik import ebob, mod_ters

E_VARSAYILAN = 65537       # 2^16 + 1: asal, ikilikte sadece iki tane 1 biti var
VARSAYILAN_BIT = 2048
MIN_BIT = 128              # dolgu için n en az 12 bayt olmalı, altı anlamsız


@dataclass
class AcikAnahtar:
    n: int
    e: int


@dataclass
class GizliAnahtar:
    n: int
    e: int
    d: int
    p: int
    q: int

    def acik_anahtar(self) -> AcikAnahtar:
        return AcikAnahtar(n=self.n, e=self.e)


def anahtar_uret(bit: int = VARSAYILAN_BIT, e: int = E_VARSAYILAN) -> tuple[AcikAnahtar, GizliAnahtar]:
    """bit uzunluğunda bir RSA anahtar çifti üretir."""
    if bit < MIN_BIT:
        raise ValueError(f"Anahtar en az {MIN_BIT} bit olmalı")
    p_bit = bit // 2
    q_bit = bit - p_bit
    while True:
        p = asal_uret(p_bit)
        q = asal_uret(q_bit)
        if p == q:
            continue                   # p = q olursa n = p^2, kolayca kırılır
        phi = (p - 1) * (q - 1)
        if ebob(e, phi) != 1:
            continue                   # e'nin tersi yok, başka asallarla dene
        n = p * q
        d = mod_ters(e, phi)
        return AcikAnahtar(n=n, e=e), GizliAnahtar(n=n, e=e, d=d, p=p, q=q)


def anahtarlari_kaydet(acik: AcikAnahtar, gizli: GizliAnahtar, klasor: str | Path) -> tuple[Path, Path]:
    """Anahtarları iki ayrı JSON dosyasına yazar."""
    klasor = Path(klasor)
    klasor.mkdir(parents=True, exist_ok=True)
    acik_yol = klasor / "acik_anahtar.json"
    gizli_yol = klasor / "gizli_anahtar.json"

    acik_veri = {"tur": "RSA_ACIK", "bit": acik.n.bit_length(), "n": acik.n, "e": acik.e}
    gizli_veri = {
        "tur": "RSA_GIZLI", "bit": gizli.n.bit_length(),
        "n": gizli.n, "e": gizli.e, "d": gizli.d, "p": gizli.p, "q": gizli.q,
    }
    acik_yol.write_text(json.dumps(acik_veri, indent=2), encoding="utf-8")
    gizli_yol.write_text(json.dumps(gizli_veri, indent=2), encoding="utf-8")
    return acik_yol, gizli_yol


def _json_oku(yol: str | Path) -> dict:
    return json.loads(Path(yol).read_text(encoding="utf-8"))


def acik_anahtar_yukle(yol: str | Path) -> AcikAnahtar:
    veri = _json_oku(yol)
    if veri.get("tur") != "RSA_ACIK":
        raise ValueError(f"{yol} bir açık anahtar dosyası değil. Şifrelemek için AÇIK anahtar kullanılır.")
    return AcikAnahtar(n=int(veri["n"]), e=int(veri["e"]))


def gizli_anahtar_yukle(yol: str | Path) -> GizliAnahtar:
    veri = _json_oku(yol)
    if veri.get("tur") != "RSA_GIZLI":
        raise ValueError(f"{yol} bir gizli anahtar dosyası değil. Çözmek için GİZLİ anahtar kullanılır.")
    gizli = GizliAnahtar(
        n=int(veri["n"]), e=int(veri["e"]), d=int(veri["d"]),
        p=int(veri["p"]), q=int(veri["q"]),
    )
    if gizli.p * gizli.q != gizli.n:
        raise ValueError("Gizli anahtar bozuk: p * q, n'ye eşit değil")
    return gizli
