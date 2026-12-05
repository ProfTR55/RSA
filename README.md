# Python ile RSA Kodlama

RSA açık anahtarlı şifreleme algoritmasının Python ile sıfırdan yazılmış hâli. Asal sayı üretimi, anahtar üretimi, şifreleme ve şifre çözme hazır bir kriptografi kütüphanesi kullanılmadan, sadece Python'un standart kütüphanesiyle yazıldı. Ek olarak RSA'nın yanına AES eklendi ve gerçek sistemlerdeki gibi hibrit (RSA + AES) şifreleme yapıldı.

Bu depo "5. Grup – Python ile RSA Kodlama" ödevi için hazırlandı.

## Görevler

- [x] Python ile asal sayı belirleme: Eratosten eleği, deneme bölmesi, Miller-Rabin (`asal.py`)
- [x] RSA anahtarlarının üretilmesi: p, q, n, φ(n), e = 65537 ve genişletilmiş Öklid ile d (`anahtar.py`, `matematik.py`)
- [x] Şifreleme fonksiyonu: PKCS#1 v1.5 dolgulu blok şifreleme (`sifreleme.py`)
- [x] Şifre çözme fonksiyonu (`sifreleme.py`)
- [x] Kodun farklı mesajlarla test edilmesi: 13 test, 12 farklı mesaj (`test_mesajlar.py`)
- [x] Ek: RSA + AES-256-GCM hibrit şifreleme (`hibrit.py`, `test_hibrit.py`)

Kaynak kodun ayrıntılı açıklaması [KOD_ACIKLAMASI.md](KOD_ACIKLAMASI.md) dosyasında.

## Kurulum

Python 3.10 veya üstü gerekiyor. RSA kısmı ek paket istemiyor, hibrit şifreleme için:

```
pip install -r requirements.txt
```

## Kullanım

```
python main.py demo                                # küçük sayılarla adım adım RSA
python main.py anahtar-uret --bit 2048             # anahtarlar/ klasörüne açık ve gizli anahtar
python main.py sifrele --mesaj "Merhaba hocam"     # sifreli.json
python main.py coz                                 # mesajı geri verir
python main.py asal-test 561                       # üç yöntemle asallık testi
python main.py asal-listele 100
python main.py asal-uret --bit 512
python main.py hibrit-sifrele --dosya kayit.wav    # paket.bin (RSA + AES)
python main.py hibrit-coz --cikti geri.wav
```

Demo çıktısından bir bölüm (p = 61, q = 53, e = 17):

```
ADIM 5  d = e^-1 mod φ(n), genişletilmiş Öklid ile:
              3120 =   183 × 17       + 9       9 = 3120·(1) + 17·(-183)
                17 =     1 × 9        + 8       8 = 3120·(-1) + 17·(184)
                 9 =     1 × 8        + 1       1 = 3120·(2) + 17·(-367)
                 8 =     8 × 1        + 0
        Kalan 1 olan satırda 17'nin katsayısı -367, yani d = -367 mod 3120 = 2753
```

## Testler ve deneyler

```
python test_mesajlar.py      # 13 test ve 12 mesajlık tablo
python test_hibrit.py        # 8 test
python -m pytest             # ikisi birlikte
python deney_asal.py         # deneme bölmesi ile Miller-Rabin karşılaştırması
python deney_hibrit.py       # sadece RSA ile hibrit şifreleme karşılaştırması
```

Öne çıkan sonuçlar (2048 bit anahtar):

| Ölçüm | Sonuç |
|---|---|
| Anahtar üretimi | yaklaşık 0,5–0,9 sn |
| Bir bloğu şifreleme / çözme | 0,2 ms / 23 ms |
| 1024 bitlik bir asalı test etme | deneme bölmesiyle tahminen 10^139 yıl, Miller-Rabin ile 140 ms |
| 10 MB veriyi çözme | sadece RSA ile tahminen 25 dk, hibrit ile 52 ms |

## Dosyalar

| Dosya | İçerik |
|---|---|
| `matematik.py` | EBOB, genişletilmiş Öklid, modüler ters, hızlı modüler üs alma |
| `asal.py` | Eratosten eleği, deneme bölmesi, Fermat ve Miller-Rabin testleri, asal üretimi |
| `anahtar.py` | anahtar çifti üretimi, JSON olarak kaydetme ve yükleme |
| `sifreleme.py` | PKCS#1 v1.5 dolgu, blok şifreleme ve çözme |
| `hibrit.py` | RSA + AES-256-GCM hibrit şifreleme |
| `main.py` | komut satırı arayüzü ve adım adım demo |
| `test_mesajlar.py`, `test_hibrit.py` | testler |
| `deney_asal.py`, `deney_hibrit.py` | hız deneyleri |

## Not

Bu proje öğretim amaçlı. Gerçek kullanımda OAEP dolgusu, sabit zamanlı işlemler ve parolayla korunan anahtar dosyaları gerekir, ayrıntılar KOD_ACIKLAMASI.md'nin "Sınırlar" bölümünde. Gizli anahtarın bulunduğu `anahtarlar/` klasörü `.gitignore` ile depo dışında tutuluyor.
