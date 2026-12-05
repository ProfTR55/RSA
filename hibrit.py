"""Ek özellik: RSA + AES hibrit şifreleme.

Sadece RSA ile büyük veri şifrelemek pratik değil. 2048 bitlik anahtarla
bir blokta en fazla 245 bayt şifrelenebiliyor ve her bloğun çözülmesi
yaklaşık 23 ms sürüyor. Sadece AES de yetmez, çünkü AES'te iki tarafın
aynı gizli anahtarı önceden güvenli bir yoldan paylaşmış olması gerekir.

Hibrit yöntem ikisinin iyi tarafını birleştirir (TLS ve PGP de böyle çalışır):
  1) Her mesaj için rastgele 32 baytlık bir AES-256 anahtarı üretilir.
  2) Veri bu anahtarla AES-256-GCM ile şifrelenir (hızlı, boyut sınırı yok).
  3) Sadece 32 baytlık AES anahtarı alıcının açık RSA anahtarıyla şifrelenir.
     Bu tek bir RSA bloğu ve bizim sifreleme.py fonksiyonlarımızla yapılıyor.
Alıcı önce gizli RSA anahtarıyla AES anahtarını, sonra AES ile veriyi çözer.

Paket yapısı (2048 bitlik anahtarda toplam ek yük 292 bayt):
  "RSAAES" (6) | k (2) | RSA ile şifreli AES anahtarı (k = 256) | nonce (12) | şifreli veri | etiket (16)

AES için kendi kodumuzu değil standart cryptography kütüphanesini
kullanıyoruz. Simetrik şifreyi sıfırdan yazmak bu ödevin kapsamı dışında
ve güvenlik açısından da önerilmiyor. RSA kısmının tamamı bizim kodumuz.
"""

import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from anahtar import AcikAnahtar, GizliAnahtar
from sifreleme import bayt_coz, bayt_sifrele, blok_bayt_sayisi

SIHIRLI = b"RSAAES"                  # dosyanın bizim paket biçimimizde olduğunu gösterir
BASLIK_BAYT = len(SIHIRLI) + 2       # imza + 2 baytlık k
AES_ANAHTAR_BAYT = 32                # 256 bit, yani AES-256
NONCE_BAYT = 12                      # GCM için standart nonce uzunluğu (96 bit)
ETIKET_BAYT = 16                     # GCM doğrulama etiketi (128 bit)


def paket_ek_yuku(n: int) -> int:
    """Paketin verinin kendisi dışındaki boyutu (2048 bit için 292 bayt)."""
    return BASLIK_BAYT + blok_bayt_sayisi(n) + NONCE_BAYT + ETIKET_BAYT


def hibrit_sifrele(veri: bytes, acik: AcikAnahtar) -> bytes:
    """Veriyi AES-256-GCM ile, AES anahtarını RSA ile şifreleyip tek pakette döndürür."""
    aes_anahtari = secrets.token_bytes(AES_ANAHTAR_BAYT)     # her mesaja yeni anahtar
    nonce = secrets.token_bytes(NONCE_BAYT)

    k = blok_bayt_sayisi(acik.n)
    sifreli_anahtar = bayt_sifrele(aes_anahtari, acik)       # 32 bayt < 245, tek blok
    anahtar_blogu = sifreli_anahtar[0].to_bytes(k, "big")

    baslik = SIHIRLI + k.to_bytes(2, "big")
    # Başlık ve şifreli anahtar da GCM doğrulamasına katılıyor (ek doğrulanan veri).
    # Biri bunları değiştirirse etiket tutmaz ve çözme reddedilir.
    sifreli_veri = AESGCM(aes_anahtari).encrypt(nonce, veri, baslik + anahtar_blogu)
    return baslik + anahtar_blogu + nonce + sifreli_veri


def hibrit_coz(paket: bytes, gizli: GizliAnahtar) -> bytes:
    """hibrit_sifrele()'nin tersi: önce RSA ile AES anahtarı, sonra AES ile veri."""
    if not paket.startswith(SIHIRLI):
        raise ValueError("Bu dosya bir hibrit (RSA + AES) paketi değil")
    k = int.from_bytes(paket[len(SIHIRLI):BASLIK_BAYT], "big")
    if k != blok_bayt_sayisi(gizli.n):
        raise ValueError("Paket başka uzunlukta bir RSA anahtarı için şifrelenmiş")
    if len(paket) < BASLIK_BAYT + k + NONCE_BAYT + ETIKET_BAYT:
        raise ValueError("Paket eksik veya bozuk")

    baslik = paket[:BASLIK_BAYT]
    anahtar_blogu = paket[BASLIK_BAYT:BASLIK_BAYT + k]
    nonce = paket[BASLIK_BAYT + k:BASLIK_BAYT + k + NONCE_BAYT]
    sifreli_veri = paket[BASLIK_BAYT + k + NONCE_BAYT:]

    aes_anahtari = bayt_coz([int.from_bytes(anahtar_blogu, "big")], gizli)   # RSA ile çöz
    if len(aes_anahtari) != AES_ANAHTAR_BAYT:
        raise ValueError("Şifre çözülemedi: AES anahtarı hatalı uzunlukta")
    try:
        return AESGCM(aes_anahtari).decrypt(nonce, sifreli_veri, baslik + anahtar_blogu)
    except InvalidTag:
        raise ValueError("AES doğrulaması başarısız: veri değiştirilmiş veya bozulmuş")
