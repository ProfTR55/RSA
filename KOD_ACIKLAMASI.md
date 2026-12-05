# Python ile RSA Kodlama: Kaynak Kod Açıklaması

Bu doküman, 5. Grup olarak hazırladığımız "Python ile RSA Kodlama" ödevinin kaynak kod açıklaması.

Bu program RSA'yı hazır bir kriptografi kütüphanesi kullanmadan, sadece Python'un standart kütüphanesiyle sıfırdan uyguluyor. Asal sayıları kendi testlerimizle buluyoruz, gizli anahtarı kendi yazdığımız genişletilmiş Öklid fonksiyonuyla hesaplıyoruz. Şifreleme ve çözmede de Python'un `pow` fonksiyonu yerine kendi hızlı üs alma fonksiyonumuzu kullanıyoruz. RSA kısmı için Python 3.10 veya üstü yeterli, ek paket gerekmiyor.

Ödevin istediklerine ek olarak RSA'nın yanına AES ekledik. `hibrit.py` gerçek sistemlerde olduğu gibi veriyi AES-256-GCM ile, AES anahtarını da bizim RSA kodumuzla şifreliyor (bölüm 11). Bu ek kısım için `cryptography` paketi gerekiyor (`pip install -r requirements.txt`).

## 1. Görevler hangi dosyada

| Görev | Dosya | Ana fonksiyonlar |
|---|---|---|
| Python ile asal sayı belirleme | `asal.py` | `eratosten_elegi`, `asal_mi_deneme`, `miller_rabin`, `asal_uret` |
| RSA anahtarlarının üretilmesi | `anahtar.py`, `matematik.py` | `anahtar_uret`, `ebob`, `genisletilmis_oklid`, `mod_ters` |
| Şifreleme fonksiyonunun yazılması | `sifreleme.py` | `sifrele`, `bayt_sifrele`, `dolgu_ekle`, `sayi_sifrele` |
| Şifre çözme fonksiyonunun yazılması | `sifreleme.py` | `coz`, `bayt_coz`, `dolgu_kaldir`, `sayi_coz` |
| Kodun farklı mesajlarla test edilmesi | `test_mesajlar.py` | 13 test ve 12 mesajlık sonuç tablosu |
| Ek: RSA + AES hibrit şifreleme | `hibrit.py`, `test_hibrit.py` | `hibrit_sifrele`, `hibrit_coz`, 8 test |

Bunlara ek olarak `main.py` her şeyi komut satırından kullanmayı sağlıyor ve küçük sayılarla adım adım çalışan bir demo içeriyor. `deney_asal.py` iki asallık testinin hızını, `deney_hibrit.py` de sadece RSA ile hibrit yöntemin hızını karşılaştırıyor.

Dosyalar birbirine tek yönde bağlı. `matematik.py` hiçbir dosyaya bağlı değil, `asal.py` onu kullanıyor, `anahtar.py` bu ikisini kullanıyor, `sifreleme.py` de anahtar ve matematik dosyalarını kullanıyor. `hibrit.py` en üstte, `sifreleme.py`'nin fonksiyonlarını kullanıyor.

## 2. Çalıştırma

```
cd rsa_kodlama
python main.py demo
python main.py anahtar-uret --bit 2048
python main.py sifrele --mesaj "Merhaba hocam"
python main.py coz
python main.py asal-test 561
python main.py asal-listele 100
python main.py asal-uret --bit 512
python main.py us-al 77 17 3233
python main.py mod-ters 17 3120
python test_mesajlar.py
python deney_asal.py
python main.py hibrit-sifrele --mesaj "Merhaba hocam"
python main.py hibrit-coz
python test_hibrit.py
python deney_hibrit.py
```

Hibrit komutları dosya da şifreleyebiliyor, örneğin `python main.py hibrit-sifrele --dosya kayit.wav` ve çözerken `python main.py hibrit-coz --cikti geri.wav`. İki test dosyası birlikte `python -m pytest` ile de çalışıyor.

`sifrele` varsayılan olarak `anahtarlar/acik_anahtar.json` dosyasını kullanıyor ve sonucu `sifreli.json` dosyasına yazıyor. `coz` da varsayılan olarak `anahtarlar/gizli_anahtar.json` ve `sifreli.json` dosyalarını okuyor. Yukarıdaki sırayla çalıştırınca ek parametre gerekmiyor. Demo'ya başka sayılar da verilebilir, örneğin `python main.py demo --p 101 --q 113 --mesaj "HOCAM"`. n 255'ten küçük çıkarsa (mesela p = 11, q = 13) baytlar sığmadığı için `--sayi 42` gibi tek bir sayı şifrelenebilir.

## 3. RSA'nın fikri ve neden çalıştığı

RSA'da iki anahtar var. Açık anahtar (n, e) herkese verilir ve sadece şifrelemeye yarar. Gizli anahtar (n, d) sadece alıcıda durur ve şifreyi açar. Mesaj bir m tamsayısına çevrildikten sonra işlem tek satır:

```
şifreleme : c = m^e mod n
çözme     : m = c^d mod n
```

**Neden geri m çıkıyor?** d, e·d ≡ 1 (mod φ(n)) olacak şekilde seçiliyor, yani bir k tamsayısı için e·d = 1 + k·φ(n). O zaman

```
c^d = (m^e)^d = m^(e·d) = m^(1 + k·φ(n)) = m · (m^φ(n))^k ≡ m · 1^k = m   (mod n)
```

Burada Euler teoremi kullanılıyor: m ile n aralarında asalsa m^φ(n) ≡ 1 (mod n). m, p'nin ya da q'nun katı olduğunda da sonuç değişmiyor, bu Çin kalan teoremiyle mod p ve mod q ayrı ayrı incelenerek gösteriliyor. Bunu sadece kâğıt üstünde bırakmadık: `test_kucuk_anahtarda_butun_m_degerleri` testi n = 3233 için 0'dan 3232'ye kadar bütün m değerlerini, 61'in ve 53'ün katları dahil, şifreleyip geri çözüyor.

**Neden güvenli?** n herkese açık ama d'yi bulmak için φ(n) = (p−1)(q−1) gerekiyor, φ(n) için de p ve q. Yani RSA'yı kırmak n'yi çarpanlarına ayırmaya dayanıyor. Demo'nun son adımı bunu gösteriyor: 3233'ün çarpanları anında bulunuyor (53 × 61) ve d hesaplanıyor. 2048 bitlik bir n için aynı yol yaklaşık 2^1023 bölme ister.

Ders kitaplarındaki klasik örnek hem demoda hem testlerde var:

| p | q | n | φ(n) | e | d | m | c = m^e mod n | c^d mod n |
|---|---|---|---|---|---|---|---|---|
| 61 | 53 | 3233 | 3120 | 17 | 2753 | 65 | 2790 | 65 |

## 4. matematik.py: üç temel araç

### ebob(a, b)

Öklid algoritması EBOB(a, b) = EBOB(b, a mod b) eşitliğine dayanıyor. Kalan sıfır olana kadar sayılar kaydırılıyor:

```python
while b != 0:
    a, b = b, a % b
return a
```

Anahtar üretiminde e ile φ(n)'nin aralarında asal olduğunu, yani d'nin var olduğunu kontrol etmek için kullanılıyor.

### genisletilmis_oklid(a, b) ve mod_ters(e, m)

Normal Öklid sadece EBOB'u veriyor. Genişletilmiş sürüm her kalanı a ve b cinsinden de yazıyor: kalan = a·x + b·y. Kalan 1'e indiğinde 1 = a·x + b·y elde ediliyor. a = φ(n) ve b = e alınırsa bu eşitliğin mod φ(n) karşılığı e·y ≡ 1 oluyor, yani d = y mod φ(n).

`mod_ters` tam olarak bunu yapıyor. `genisletilmis_oklid(m, e)` çağırıp y'yi alıyor, y negatif çıkabileceği için `y % m` ile 0 ile m−1 arasına taşıyor. EBOB 1 değilse ters yok ve fonksiyon hata veriyor.

φ = 3120, e = 17 için demonun bastığı tablo:

```
3120 = 183 × 17 + 9      9 = 3120·(1)  + 17·(−183)
  17 =   1 × 9  + 8      8 = 3120·(−1) + 17·(184)
   9 =   1 × 8  + 1      1 = 3120·(2)  + 17·(−367)
   8 =   8 × 1  + 0
d = −367 mod 3120 = 2753      kontrol: 17 × 2753 = 46801 = 15 × 3120 + 1
```

Sağ sütun fonksiyonun içindeki x ve y değişkenlerinin değeri. Her satırda kalan = 3120·x + 17·y doğru, örneğin 3120 − 17·183 = 9. Kalan 1 olan satırda 17'nin katsayısı −367, mod 3120'de bu 2753 ediyor. Fonksiyonu özyinelemeli değil döngüyle yazdık. e = 65537 ile zaten birkaç adımda bitiyor ama fonksiyon genel, büyük ve rastgele iki sayıda adım sayısı Python'un 1000'lik özyineleme sınırını geçebilirdi.

### mod_us(taban, us, mod): hızlı modüler üs alma

RSA'nın bütün işi `taban^us mod mod` hesaplamak. Üs 2048 bitlik d olunca tabanı üs kadar kez çarpmak imkânsız, yaklaşık 2^2048 çarpma demek. Kare al ve çarp yöntemi üssü ikilik tabanda okuyor:

```python
sonuc = 1
taban = taban % mod
while us > 0:
    if us & 1:                          # üssün en sağdaki biti 1 mi?
        sonuc = (sonuc * taban) % mod
    taban = (taban * taban) % mod       # taban, taban^2, taban^4, taban^8 ...
    us >>= 1                            # sıradaki bite geç
```

Örnek olarak 77^17 mod 3233 ("MERHABA"nın ilk harfi M = 77). 17 = 10001₂ olduğu için 77^17 = 77^16 · 77^1. Bitler sağdan sola okunuyor:

| Tur | Bit | taban = 77^(2^tur) mod 3233 | sonuç |
|---|---|---|---|
| 0 | 1 | 77 | 77 |
| 1 | 0 | 2696 | 77 |
| 2 | 0 | 632 | 77 |
| 3 | 0 | 1765 | 77 |
| 4 | 1 | 1846 | 77 × 1846 mod 3233 = 3123 |

Elle kontrol: 77² = 5929 = 3233 + 2696, 2696² = 7268416 ve bunun 3233'e bölümünden kalan 632. 2048 bitlik bir üs için en fazla 2048 kare ve 2048 çarpma yapılıyor. Her çarpmadan sonra mod alındığı için ara sonuçlar n'den büyümüyor. Python'un `pow(a, b, m)` fonksiyonu da aynı işi yapıyor. `test_mod_us_pow_ile_ayni` testi 300 rastgele 512 bitlik örnekte ikisinin aynı sonucu verdiğini kontrol ediyor.

## 5. Görev 1: Asal sayı belirleme (asal.py)

Programda asallığa üç farklı yerden bakılıyor çünkü üç ayrı ihtiyaç var: bir sayıya kadar bütün asalları listelemek, küçük bir sayıyı kesin test etmek ve 1024 bitlik bir sayıyı hızlı test etmek.

### eratosten_elegi(limit)

2'den başlayıp her asalın katları işaretleniyor, işaretlenmeden kalanlar asal. Katları silmeye i·i'den başlıyoruz çünkü 2i, 3i gibi daha küçük katlar daha küçük asallar tarafından zaten silinmiş oluyor. Dış döngü de i·i ≤ limit olduğu sürece dönüyor. Liste yerine `bytearray` kullandık, her sayı 1 bayt yer tutuyor ve 10 milyona kadar eleme 10 MB bellekle yapılabiliyor. Elek iki yerde kullanılıyor: `asal-listele` komutunda ve Miller-Rabin'den önceki hızlı elemede (1000'e kadar 168 asal, `KUCUK_ASALLAR`).

### en_kucuk_bolen(n) ve asal_mi_deneme(n): deneme bölmesi

n önce 2'ye, sonra 3, 5, 7 diye tek sayılara bölünüyor. √n'de durmanın sebebi şu: n = a·b ise a ile b'den en az biri √n'den büyük olamaz, ikisi de büyük olsaydı çarpımları n'yi geçerdi. Kodda √n hesaplamak yerine `bolen * bolen <= n` koşulu var, böylece büyük sayılarda ondalıklı hesap hatası olmuyor. `en_kucuk_bolen` bileşik sayının bölenini de verdiği için `asal-test 561` çıktısında 561 = 3 × 187 görünüyor.

Bu yöntem kesin sonuç veriyor ama süresi √n ile, yani 2^(bit/2) ile büyüyor. Aşağıdaki deney bunu ölçüyor.

### fermat_testi(n)

Fermat'ın küçük teoremine göre n asalsa a^(n−1) ≡ 1 (mod n). Tersi doğru değil. 561 = 3 · 11 · 17 bileşik olduğu halde 2^560 mod 561 = 1. Bu tür sayılara Carmichael sayısı deniyor ve n ile aralarında asal her taban için Fermat testini kandırıyorlar. Bu fonksiyon anahtar üretiminde kullanılmıyor, sadece Miller-Rabin'in neden gerektiğini göstermek için var.

### miller_rabin(n): RSA için kullandığımız test

Fikir şu: p asalsa x² ≡ 1 (mod p) denkleminin sadece iki çözümü var, x = 1 ve x = −1 (yani p − 1). Bileşik sayılarda başka çözümler de olabiliyor ve Miller-Rabin bunları arıyor.

n − 1 sayısı 2^s · d olarak yazılıyor (d tek). Rastgele bir a seçilip şu dizi hesaplanıyor:

```
a^d, a^(2d), a^(4d), ..., a^(2^(s−1)·d)      (mod n)
```

Her terim bir öncekinin karesi. n asalsa dizi ya 1 ile başlıyor ya da bir yerde −1'e ulaşıyor. İkisi de olmazsa a, n'nin bileşik olduğunun "tanığı" oluyor ve n kesin bileşik.

561 için elle hesap: 560 = 2^4 · 35, a = 2.

```
2^35 mod 561 = 263
263² mod 561 = 166
166² mod 561 = 67
67²  mod 561 = 1
```

Dizi −1'e (560) hiç uğramadan 1'e düştü. 67² ≡ 1 ama 67 ne 1 ne de −1, yani 1'in asal modülde olamayacak bir karekökü bulundu ve 561 bileşik. Fermat testi sadece en sona (2^560 = 1) baktığı için kandırılıyor, Miller-Rabin aradaki adımlara da bakıyor.

Koddaki küçük bir ayrıntı: fonksiyon önce sayıyı 1000'e kadar olan 168 asala bölüyor. Rastgele tek adayların yaklaşık %84'ü bu asallardan birine bölündüğü için pahalı üs alma işlemine gelmeden eleniyor. 561 de bu yüzden 3'e bölünerek eleniyor. Asıl Miller-Rabin turlarının çalıştığını görmek için testlerde 9624742921 = 1171 × 2341 × 3511 kullandık. Bu, çarpanlarının hepsi 1000'den büyük olan bir Carmichael sayısı. Onun dizisi 2524391446 → 32891049 → 1 ve aynı şekilde yakalanıyor.

Bileşik bir sayının tek turu geçme olasılığı en fazla 1/4, 40 turu geçme olasılığı en fazla 4^−40 ≈ 8 × 10^−25. Tanık olarak kullanılan a değerleri `secrets.randbelow(n - 3) + 2` ile 2 ile n−2 arasından seçiliyor.

### asal_uret(bit)

```python
aday = secrets.randbits(bit)
aday |= (1 << (bit - 1)) | (1 << (bit - 2))   # en üst iki bit 1
aday |= 1                                      # tek sayı
```

`secrets` modülü işletim sisteminin kriptografik rastgele sayı üreticisini kullanıyor. `random` modülü tahmin edilebilir olduğu için anahtar üretiminde kullanılmamalı.

En alttaki bit 1 yapılıyor çünkü çift sayılar asal olamaz. En üstteki iki bitin 1 yapılmasının sebebi daha ince: iki tane 1024 bitlik asal çarpıldığında n'nin tam 2048 bit olmasını istiyoruz. Sadece en üst bit 1 olsaydı p ve q 2^1023 ile 2^1024 arasında olurdu ve çarpımları bazen 2047 bit çıkardı. Olasılık hesabıyla bu oran 2·ln 2 − 1 ≈ %39 ediyor ve bit uzunluğuna bağlı değil. 64 bitlik 200.000 rastgele sayı çiftiyle denediğimizde de %38,7 çıktı. İki bit 1 olunca p, q ≥ 1,5 · 2^1023 oluyor ve çarpım ≥ 2,25 · 2^2046 > 2^2047, yani her zaman tam 2048 bit.

4 bitlik küçük bir örnekle: sadece üst bit 1 ise p ve q 8 ile 15 arasında, çarpım 64 ile 225 arasında ve 64 = 1000000₂ sadece 7 bit. Üst iki bit 1 ise p ve q 12 ile 15 arasında, çarpım 144 ile 225 arasında ve hep 8 bit.

Asal sayı teoremine göre 1024 bit civarında yaklaşık her ln(2^1024) ≈ 710 sayıdan biri asal. Sadece tek sayılara baktığımız için ortalama her 355 adaydan biri asal çıkıyor, döngü birkaç yüz kez dönüyor.

### Deney: deneme bölmesi ve Miller-Rabin (deney_asal.py)

Her bit uzunluğu için bir asal üretilip iki yöntemin süresi ölçüldü. Asal sayı deneme bölmesi için en kötü durum, çünkü √n'e kadar hiç bölen bulunamıyor. 44 bitten sonrası ölçülemeyecek kadar uzun sürdüğü için "her 2 bitte süre iki katına çıkar" kuralıyla tahmin edildi.

| Bit | Deneme bölmesi | Miller-Rabin |
|---|---|---|
| 16 | 0,01 ms | 0,07 ms |
| 24 | 0,10 ms | 0,11 ms |
| 32 | 2,01 ms | 0,23 ms |
| 40 | 32,00 ms | 0,30 ms |
| 44 | 110,90 ms | 0,33 ms |
| 64 | 113,6 sn (tahmini) | 0,59 ms |
| 128 | 1,5 × 10^4 yıl (tahmini) | 1,42 ms |
| 512 | 9,7 × 10^61 yıl (tahmini) | 24,04 ms |
| 1024 | 1,1 × 10^139 yıl (tahmini) | 139,82 ms |

Küçük sayılarda deneme bölmesi daha hızlı, çünkü Miller-Rabin'in sabit bir başlangıç maliyeti var (168 küçük asala bölme ve 40 tur). Yaklaşık 24 bitte ikisi eşitleniyor, sonra fark hızla açılıyor. 1024 bitlik bir asal için deneme bölmesi evrenin yaşından (1,4 × 10^10 yıl) kat kat uzun sürerken Miller-Rabin 140 ms'de bitiriyor. RSA anahtarında Miller-Rabin kullanmamızın sebebi bu.

## 6. Görev 2: RSA anahtarlarının üretilmesi (anahtar.py)

`anahtar_uret(bit=2048)` şu adımları uyguluyor:

```python
p = asal_uret(p_bit)              # 1024 bit
q = asal_uret(q_bit)              # 1024 bit
if p == q: continue               # p = q olursa n = p², karekök alınıp kırılır
phi = (p - 1) * (q - 1)
if ebob(e, phi) != 1: continue    # e'nin tersi yok, yeni asallarla baştan
n = p * q
d = mod_ters(e, phi)
```

**φ(n) neden (p−1)(q−1)?** φ(n), 1'den n'ye kadar n ile aralarında asal olan sayıların sayısı. p asal olduğu için φ(p) = p − 1, çünkü p'den küçük her pozitif sayı p ile aralarında asal. p ile q farklı asallar olduğunda φ(p·q) = φ(p)·φ(q) = (p−1)(q−1). Örnekte φ(3233) = 60 · 52 = 3120.

**e neden 65537?** 65537 = 2^16 + 1 asal bir sayı ve ikilik gösteriminde sadece iki tane 1 var (10000000000000001₂). Kare al ve çarp yönteminde çarpma sayısını 1 bitleri belirlediği için şifreleme çok hızlı: 17 tur ve iki çarpma. e = 3 gibi daha küçük değerler de hızlı ama dolgusuz kullanımda küçük bir mesajda m³ < n kalabiliyor. O zaman mod işlemi hiç devreye girmiyor ve şifreli metnin küpkökü alınarak mesaj bulunuyor. 65537 hem hızlı hem de bu tür risklerden uzak, pratikte de standart değer bu. e asal olduğu için EBOB(e, φ) ≠ 1 durumu sadece 65537, p−1'i ya da q−1'i bölüyorsa ortaya çıkıyor. Bu çok nadir, olursa kod yeni asallarla baştan deniyor.

**p, q ve φ(n) neden gizli?** p ve q bilinirse φ(n), φ(n) bilinirse d hemen hesaplanıyor. p ve q'yu gizli anahtar dosyasında saklıyoruz, çünkü dosya yüklenirken p · q = n kontrolü yapılıyor. Gerçek RSA anahtar dosyaları da p ve q'yu saklıyor, onlarla çözme Çin kalan teoremi sayesinde 3–4 kat hızlanıyor. Biz kodu sade tutmak için bu hızlandırmayı yapmadık.

Anahtarlar iki JSON dosyasına yazılıyor:

```
acik_anahtar.json   {"tur": "RSA_ACIK",  "bit": 2048, "n": ..., "e": 65537}
gizli_anahtar.json  {"tur": "RSA_GIZLI", "bit": 2048, "n": ..., "e": 65537, "d": ..., "p": ..., "q": ...}
```

Python'un tamsayıları sınırsız büyüklükte olduğu için 617 basamaklı n doğrudan JSON'a yazılabiliyor. Yüklerken `tur` alanı kontrol ediliyor. Şifrelemeye yanlışlıkla gizli anahtar dosyası verilirse program "Şifrelemek için AÇIK anahtar kullanılır" hatası veriyor. 2048 bitlik bir anahtar çifti ölçümlerimizde 0,6 ile 0,9 saniye arasında üretildi. Asal bulmak rastgele olduğu için süre her seferinde biraz değişiyor.

## 7. Görev 3: Şifreleme (sifreleme.py)

RSA bir tamsayı şifreliyor ve o tamsayının n'den küçük olması gerekiyor. Metni önce bu kurala uyan tamsayılara çevirmek lazım:

```
"Merhaba hocam"
   | UTF-8 (ş, ğ, ü gibi harfler 2 bayt)
   v
4d 65 72 68 61 62 61 20 68 6f 63 61 6d                  13 bayt
   | 245 baytlık parçalara böl, her parçaya dolgu ekle
   v
00 02 [240 rastgele bayt, hiçbiri 0 değil] 00 4d 65 ... 6d    256 bayt
   | int.from_bytes(blok, "big")
   v
m   (n'den küçük bir tamsayı)
   | c = m^e mod n
   v
c   256 baytlık hex olarak sifreli.json'a yazılıyor
```

**Blok boyu neden 245?** 2048 bitlik n'nin bayt cinsinden uzunluğu k = 256. Dolgu en az 11 bayt tutuyor (00, 02, en az 8 rastgele bayt, 00), geriye 256 − 11 = 245 bayt veri kalıyor. Daha uzun mesajlar 245 baytlık parçalara bölünüp her parça ayrı bir blok olarak şifreleniyor.

**Dolgu (PKCS#1 v1.5) neden var?** Ders kitabındaki saf RSA'da aynı m her zaman aynı c'yi veriyor. Demo bunu gösteriyor: "MERHABA" bayt bayt şifrelenince iki A harfi de 2790 oluyor ve saldırgan hangi harflerin aynı olduğunu görebiliyor. Bu, frekans analizine kapı açıyor. Dolgudaki rastgele baytlar her şifrelemede değiştiği için aynı mesaj her seferinde farklı bir şifreli metin veriyor. `test_ayni_mesaj_her_seferinde_farkli_sifrelenir` bunu kontrol ediyor. İkinci faydası, bloğun başındaki 00 baytı sayesinde bloğun tamsayı değeri kesinlikle n'den küçük kalıyor. Üçüncüsü, çözerken bloğun yapısı kontrol edilebildiği için yanlış anahtar fark ediliyor.

Rastgele baytların hiçbiri 0 olamaz, `secrets.randbelow(255) + 1` hep 1 ile 255 arası değer veriyor. Sebebi çözerken verinin başladığı yeri dolgudan sonraki ilk 00 baytından buluyor olmamız.

Şifreleme fonksiyonunun kendisi:

```python
k = blok_bayt_sayisi(acik.n)                   # 256
parca_boyu = k - DOLGU_EK_BAYT                 # 245
parcalar = [veri[i:i + parca_boyu] for i in range(0, len(veri), parca_boyu)]
if not parcalar:
    parcalar = [b""]                           # boş mesaj da bir blok olsun
for parca in parcalar:
    blok = dolgu_ekle(parca, k)
    m = int.from_bytes(blok, "big")
    sifreli.append(sayi_sifrele(m, acik))      # mod_us(m, e, n)
```

`int.from_bytes(blok, "big")` baytları büyük basamak önde olacak şekilde tek bir tamsayıya çeviriyor. PKCS#1 standardı da bu sırayı kullanıyor. `sayi_sifrele` şifrelemeden önce 0 ≤ m < n kuralını kontrol ediyor.

Bölme bayt düzeyinde yapılıyor, karakter düzeyinde değil. Bu yüzden 2 baytlık bir 'ş' iki bloğa bölünebiliyor, ilk baytı bir blokta, ikincisi sonrakinde. Çözerken bütün baytlar önce birleştirilip sonra UTF-8'e çevrildiği için harf bozulmuyor. Bunu "Blok sınırında bölünen 'ş'" testiyle özellikle denedik.

## 8. Görev 4: Şifre çözme

```python
for c in sifreli:
    m = sayi_coz(c, gizli)              # m = c^d mod n
    blok = m.to_bytes(k, "big")         # baştaki 00 geri geliyor
    sonuc += dolgu_kaldir(blok)
return bytes(sonuc).decode("utf-8")
```

`to_bytes(k)` önemli bir adım. Tamsayı değerinde baştaki sıfırlar görünmüyor ama uzunluğu k = 256 olarak sabit verdiğimiz için baştaki 00 geri geliyor ve blok şifrelemedeki hâline dönüyor.

`dolgu_kaldir` üç şeyi kontrol ediyor: ilk bayt 00 mı, ikinci bayt 02 mi, rastgele kısmın bittiğini gösteren 00 en erken 10. sırada mı (en az 8 rastgele bayt olmalı). Yanlış anahtarla çözülen blok rastgele baytlardan oluşuyor ve bu kurallara tesadüfen uyması on binlerce denemede bir olabilecek bir şey. Yanlış anahtar böylece yakalanıyor ve program "dolgu hatalı" hatası veriyor. `test_yanlis_anahtar_cozemez` ve `test_bozulan_sifreli_metin_fark_edilir` bunu deniyor.

**Çözme neden şifrelemeden yaklaşık 100 kat yavaş?** Ölçümlerde şifreleme blok başına 0,2 ms, çözme 23 ms sürüyor. Sebep üslerin uzunluğu. e = 65537 sadece 17 bit ve iki tane 1 biti var. d ise yaklaşık 2048 bit ve bitlerinin aşağı yukarı yarısı 1 (ölçtüğümüz anahtarda 2048 bitin 988'i). Kare al ve çarp döngüsü e için 17 kez dönüp sonuca iki kez çarpma yaparken, d için yaklaşık 2048 kez dönüp bin civarında çarpma yapıyor.

## 9. main.py ve demo

`main.py` on bir alt komut sunuyor: `anahtar-uret`, `sifrele`, `coz`, `asal-test`, `asal-listele`, `asal-uret`, `us-al`, `mod-ters`, `demo` ve ek özellik için `hibrit-sifrele` ile `hibrit-coz`. `cryptography` paketi sadece hibrit komutları çalışınca yükleniyor, bu yüzden paket kurulu olmasa da RSA komutları çalışıyor. Komutlar sadece ilgili modüllerin fonksiyonlarını çağırıp sonucu yazdırıyor, hesap mantığının hepsi diğer dosyalarda. Hatalar (yanlış anahtar, eksik dosya, uygun olmayan sayı) yakalanıp "HATA: ..." diye tek satırla gösteriliyor.

`demo` komutu küçük sayılarla bütün akışı adım adım basıyor: asalların kontrolü, n, φ(n), e seçimi, genişletilmiş Öklid tablosu, kare al ve çarp tablosu, şifreleme, çözme. Ardından iki ek bölüm geliyor. "ZAYIFLIK" bölümü bayt bayt şifrelemede aynı harfin hep aynı değeri verdiğini gösteriyor. "SALDIRGAN GÖZÜYLE" bölümü küçük n'nin çarpanlarına ayrılıp d'nin bulunabildiğini gösteriyor. Sayılar elle kontrol edilebilecek kadar küçük. `us-al` ve `mod-ters` komutları da kare al ve çarp ile genişletilmiş Öklid tablolarını istenen sayılar için ayrı ayrı basıyor, örneğin `python main.py us-al 77 17 3233` ve `python main.py mod-ters 7 40`. Böylece bu tablolar sunum sırasında verilen herhangi bir sayıyla da gösterilebiliyor.

## 10. Görev 5: Farklı mesajlarla test (test_mesajlar.py)

`python test_mesajlar.py` önce iki ayrı 2048 bitlik anahtar çifti üretiyor (ikincisi yanlış anahtar testi için), sonra 13 testi çalıştırıyor ve en sonda 12 farklı mesajı şifreleyip çözerek bir tablo basıyor. Aynı dosya `python -m pytest test_mesajlar.py` ile de çalışıyor.

| Test | Ne kontrol ediyor |
|---|---|
| `test_eratosten_elegi` | 30'a kadar asallar doğru mu, 100'e kadar 25, 10.000'e kadar 1229 asal çıkıyor mu |
| `test_asal_yontemleri_ayni_sonucu_veriyor` | 0–5000 arası her sayıda deneme bölmesi, elek ve Miller-Rabin aynı cevabı veriyor mu |
| `test_bilinen_buyuk_sayilar` | 2^31−1'den 2^1279−1'e kadar Mersenne asalları asal, 2^32+1 ve 2^67−1 bileşik bulunuyor mu |
| `test_carmichael_fermati_kandirir_miller_rabini_kandiramaz` | 561, 1105, 1729 ... 9624742921 için Fermat "asal", Miller-Rabin "bileşik" diyor mu |
| `test_mod_us_pow_ile_ayni` | kendi üs alma fonksiyonumuz 300 örnekte Python'un `pow` fonksiyonuyla aynı sonucu veriyor mu |
| `test_mod_ters` | 17'nin mod 3120 tersi 2753 mü, 300 rastgele örnekte e·d ≡ 1 mi, EBOB ≠ 1 iken hata veriyor mu |
| `test_ders_kitabi_ornegi` | p = 61, q = 53, e = 17 için d = 2753 ve 65 → 2790 → 65 |
| `test_kucuk_anahtarda_butun_m_degerleri` | n = 3233 için 0..3232 arası bütün m değerleri geri çözülüyor mu |
| `test_anahtar_ozellikleri` | p ≠ q, p·q = n, n tam 2048 bit, p ve q asal, EBOB(e, φ) = 1, e·d mod φ = 1 |
| `test_farkli_mesajlar` | 12 mesajın hepsi şifrelenip doğru çözülüyor mu |
| `test_ayni_mesaj_her_seferinde_farkli_sifrelenir` | aynı mesajın iki şifresi farklı mı, ikisi de doğru çözülüyor mu |
| `test_yanlis_anahtar_cozemez` | başka bir anahtar çiftinin gizli anahtarı mesajı açamıyor mu |
| `test_bozulan_sifreli_metin_fark_edilir` | şifreli metinde tek bit değişince çözme başarısız oluyor mu |

2^32 + 1'in 641 × 6700417 olduğunu Euler göstermişti, 2^67 − 1'in 193707721 × 761838257287 olduğunu da 1903'te Frank Nelson Cole. Bu iki sayıyı tarihî örnekler olduğu için test listesine koyduk.

Son çalıştırmada 13 testin 13'ü geçti. Mesaj tablosu (2048 bit anahtar, e = 65537):

| Mesaj türü | Karakter | Bayt | Blok | Şifreleme | Çözme | Sonuç |
|---|---|---|---|---|---|---|
| Kısa ASCII | 13 | 13 | 1 | 0,2 ms | 22,4 ms | OK |
| Türkçe karakterler | 28 | 41 | 1 | 0,2 ms | 23,0 ms | OK |
| Tek karakter | 1 | 1 | 1 | 0,2 ms | 23,1 ms | OK |
| Boş mesaj | 0 | 0 | 1 | 0,3 ms | 22,9 ms | OK |
| Rakamlar | 10 | 10 | 1 | 0,2 ms | 24,4 ms | OK |
| Özel karakterler | 32 | 32 | 1 | 0,2 ms | 23,3 ms | OK |
| Satır sonu ve sekme | 23 | 25 | 1 | 0,2 ms | 23,0 ms | OK |
| Emoji (4 baytlık UTF-8) | 12 | 18 | 1 | 0,2 ms | 23,3 ms | OK |
| Tam bir blok | 245 | 245 | 1 | 0,2 ms | 22,9 ms | OK |
| Bir blok + 1 bayt | 246 | 246 | 2 | 0,4 ms | 45,9 ms | OK |
| Blok sınırında bölünen 'ş' | 245 | 246 | 2 | 0,4 ms | 45,7 ms | OK |
| Uzun metin | 1148 | 1284 | 6 | 1,0 ms | 137,0 ms | OK |

Karakter ve bayt sütunlarının farklı olduğu satırlar UTF-8'in etkisini gösteriyor. Türkçe harfler 2, emojiler 4 bayt tutuyor. 245 bayt tek bloğa sığıyor, 246 bayt iki blok oluyor.

## 11. Ek özellik: RSA + AES hibrit şifreleme (hibrit.py)

Ödevin istediği kısım 10. bölümde bitiyor, bu bölüm bizim eklediğimiz özellik. RSA'yı tek başına büyük veri için kullanmak pratik değil. 2048 bitlik anahtarla bir blokta en fazla 245 bayt şifrelenebiliyor ve her bloğu çözmek 23–37 ms sürüyor. Tek başına AES de yetmiyor. AES simetrik bir algoritma, yani şifreleyenle çözenin aynı gizli anahtara sahip olması gerekiyor ve bu anahtarı karşı tarafa güvenli bir yoldan ulaştırmak ayrı bir problem. Hibrit yöntem iki sorunu birlikte çözüyor. TLS (https) ve PGP gibi gerçek sistemler de böyle çalışıyor.

Şifreleme dört adımda yapılıyor:

1. `secrets.token_bytes(32)` ile rastgele 32 baytlık (256 bit) bir AES anahtarı üretiliyor. Bu anahtar sadece bu mesaj için kullanılıyor.
2. Veri bu anahtarla AES-256-GCM kipinde şifreleniyor. GCM şifreli verinin yanında 16 baytlık bir doğrulama etiketi de üretiyor.
3. 32 baytlık AES anahtarı alıcının açık RSA anahtarıyla, bizim `bayt_sifrele` fonksiyonumuzla şifreleniyor. 32 bayt 245'ten küçük olduğu için tek bir RSA bloğu yetiyor.
4. Hepsi tek bir pakette birleştiriliyor.

2048 bitlik anahtarda paketin yapısı:

| Kısım | Boyut | Açıklama |
|---|---|---|
| İmza "RSAAES" | 6 bayt | dosyanın bizim paket biçimimizde olduğunu gösteriyor |
| k | 2 bayt | RSA blok uzunluğu (256) |
| Şifreli AES anahtarı | 256 bayt | RSA ile şifrelenmiş 32 baytlık anahtar |
| Nonce | 12 bayt | her şifrelemede yeni ve rastgele |
| Şifreli veri | veri kadar | AES-256-GCM çıktısı |
| Etiket | 16 bayt | GCM doğrulama etiketi |

Verinin dışındaki toplam ek yük sabit 292 bayt. Çözme ters sırayla işliyor: önce gizli RSA anahtarıyla tek blok çözülüp AES anahtarı elde ediliyor, sonra AES-GCM etiketi doğrulayıp veriyi çözüyor.

**Nonce nedir?** GCM'de aynı anahtarla aynı nonce iki kez kullanılırsa güvenlik bozuluyor. Biz her mesaj için hem yeni anahtar hem yeni nonce ürettiğimiz için bu risk hiç oluşmuyor. 12 bayt (96 bit) GCM için standart uzunluk.

**Etiket ve ek doğrulanan veri.** GCM şifreli verinin değişip değişmediğini 16 baytlık etiketle kesin olarak anlıyor. Başlığı ve şifreli AES anahtarını da etikete dahil ettik (ek doğrulanan veri, İngilizcesi AAD). Paketin herhangi bir baytı değişirse çözme "AES doğrulaması başarısız" hatasıyla reddediliyor. Saf RSA'da bozulma sadece dolgu kontrolüne takılırsa fark ediliyordu, burada fark edilmesi kesin. `test_aes_kismi_degisirse_kesin_fark_edilir` bunu deniyor.

**Neden AES'i de sıfırdan yazmadık?** Ödevin konusu RSA ve onun tamamını kendimiz yazdık. AES ek bir katman. Simetrik şifreyi kendin yazmak güvenlik açısından önerilmiyor (yan kanal açıkları, kip hataları), bu yüzden kriptografide standart olan `cryptography` paketinin `AESGCM` sınıfını kullandık.

Ölçüm sonuçları (`python deney_hibrit.py`, 2048 bit anahtar, süreler şifreleme / çözme):

| Veri | Blok | Sadece RSA | Hibrit (RSA + AES) | Sadece RSA çıktı | Hibrit çıktı |
|---|---|---|---|---|---|
| 1 KB | 5 | 0,8 ms / 117,7 ms | 1,2 ms / 24,1 ms | 1.280 B | 1.292 B |
| 10 KB | 41 | 5,5 ms / 962,7 ms | 0,3 ms / 23,7 ms | 10.496 B | 10.292 B |
| 50 KB | 205 | 27,5 ms / 7,5 sn | 0,3 ms / 23,5 ms | 52.480 B | 50.292 B |
| 1 MB | 4082 | ~0,5 sn / ~2,5 dk (tahmini) | 2,5 ms / 40,4 ms | 1.044.992 B | 1.000.292 B |
| 10 MB | 40817 | ~5,5 sn / ~24,9 dk (tahmini) | 9,6 ms / 51,7 ms | 10.449.152 B | 10.000.292 B |

Hibrit çözmenin süresi veri büyüse de neredeyse sabit kalıyor, çünkü zamanın çoğu tek bir RSA bloğunu, yani AES anahtarını çözmeye gidiyor. 480.044 baytlık bir konuşma kaydını (WAV dosyası) da bu yolla denedik. Şifreleme 1,5 ms, çözme 23,9 ms sürdü ve çözülen dosyanın SHA-256 özeti orijinaliyle aynı çıktı. Sadece RSA ile aynı dosya 1960 blok ediyor ve çözmesi yaklaşık 45 saniye sürüyor.

`test_hibrit.py` 8 test içeriyor:
- 12 mesajın hibrit şifrelenip çözülmesi
- 0 bayttan 1 MB'a kadar rastgele ikili veri
- paketteki ek yükün tam 292 bayt olması
- aynı verinin her seferinde farklı paket vermesi
- yanlış anahtarın paketi çözememesi
- AES kısmında tek bit değişince bunun kesin fark edilmesi
- şifreli anahtar değişince bunun fark edilmesi
- paket olmayan dosyaların reddedilmesi

Son çalıştırmada 8 testin 8'i de geçti.

## 12. Sınırlar ve gerçek dünyadaki karşılıkları

**PKCS#1 v1.5 yerine OAEP.** Kullandığımız dolgu standart ama eski. Çözme hatalarını dışarıya farklı mesajlarla bildiren sistemlere karşı Bleichenbacher (1998) saldırısı biliniyor. Yeni sistemlerde OAEP dolgusu öneriliyor. Biz yapısı daha kolay anlaşıldığı için v1.5'i seçtik.

**İmza yok.** RSA şifrelemesi mesajı gizler ama kimin gönderdiğini kanıtlamaz. Hibrit modda AES-GCM verinin değiştirilmediğini garanti ediyor ama göndereni yine doğrulamıyor, çünkü açık anahtarla herkes paket üretebilir. Bunun için ayrıca dijital imza gerekir (mesajın özeti gönderenin gizli anahtarıyla imzalanır, açık anahtarıyla doğrulanır).

**Çin kalan teoremi ile hızlandırma yok.** p ve q kullanılarak çözme 3–4 kat hızlandırılabilir. Kodu sade tutmak için yapmadık.

**Sabit zamanlı değil.** `mod_us` bit 1 olduğunda fazladan çarpma yapıyor. Çok hassas zaman ölçümüyle d'nin bitleri hakkında bilgi sızabilir (zamanlama yan kanal saldırısı). Öğretim amaçlı bir kod için kabul edilebilir.

**Gizli anahtar dosyası şifresiz.** Gerçek sistemlerde gizli anahtar parolayla şifrelenmiş olarak saklanır.

**Büyük veri.** Sadece RSA ile büyük dosya şifrelemek yavaş. 480.044 baytlık bir WAV dosyası 1960 blok ediyor ve çözmesi yaklaşık 45 saniye sürüyor. Bu sorunu ek özellik olarak yazdığımız hibrit şifrelemeyle çözdük (bölüm 11), aynı dosya orada 24 ms'de çözülüyor.

**Anahtar uzunluğu.** NIST SP 800-57'ye göre 2048 bitlik RSA yaklaşık 112 bitlik güvenlik sağlıyor ve 2030'a kadar kabul ediliyor, sonrası için 3072 bit öneriliyor. Büyük bir kuantum bilgisayar Shor algoritmasıyla n'yi çarpanlarına ayırabileceği için uzun vadede kuantuma dayanıklı algoritmalara geçiş planlanıyor.

## 13. Tasarım kararları: soru ve cevap

Projede verdiğimiz kararların gerekçelerini soru-cevap şeklinde topladık.

**RSA'yı kırmak neden zor?** n herkese açık ama d'yi hesaplamak için φ(n), onun için de p ve q gerekiyor. 2048 bitlik bir sayıyı çarpanlarına ayırmanın bilinen hızlı bir yolu yok. Demo'da 3233'ü anında ayırıp d'yi bulduk. Aynı yol 2048 bitte yaklaşık 2^1023 bölme ister.

**Neden deneme bölmesi değil de Miller-Rabin?** Deneme bölmesi √n kadar adım istiyor. Deneyde 44 bitte 111 ms sürdü ve her 2 bitte iki katına çıkıyor, 1024 bitte tahmini 10^139 yıl. Miller-Rabin 1024 bitlik bir asalı 140 ms'de test ediyor.

**Miller-Rabin olasılıksal, ya yanılırsa?** 40 turda yanılma olasılığı en fazla 4^−40, yaklaşık 10^−24. Yanılsaydı φ(n) yanlış hesaplanır ve bazı mesajlar doğru çözülmezdi. Bu olasılık bilgisayarda bir donanım hatası çıkma olasılığından bile çok daha küçük.

**Fermat testi neden yetmiyor?** Carmichael sayıları yüzünden. 561 bileşik ama 2^560 mod 561 = 1. Miller-Rabin aradaki kareleri de kontrol ediyor ve 67² ≡ 1 iken 67'nin ±1 olmadığını görüp 561'in bileşik olduğunu anlıyor.

**d nasıl bulunuyor?** Genişletilmiş Öklid ile. 3120 ve 17 için bölme adımlarını yapıp her kalanı 3120·x + 17·y olarak yazdık. Kalan 1 olduğunda y = −367 çıktı ve d = −367 mod 3120 = 2753. Kontrol: 17 × 2753 = 46801 = 15 × 3120 + 1.

**e neden 65537?** Asal ve ikilikte sadece iki tane 1 biti var, bu yüzden şifreleme 17 turda bitiyor. e = 3 gibi çok küçük değerler dolgusuz kullanımda küçük mesajlarda küpkök saldırısına açık.

**Dolguya neden ihtiyaç var?** Saf RSA deterministik, aynı mesaj hep aynı şifreyi veriyor. Demo'da iki A harfinin ikisi de 2790 oldu. Rastgele dolgu bunu engelliyor, ayrıca bloğun n'den küçük kalmasını ve yanlış anahtarın fark edilmesini sağlıyor.

**Blok boyu neden 245 bayt?** 2048 bitlik n 256 bayt ediyor, dolgu en az 11 bayt tutuyor, 256 − 11 = 245.

**Mesaj n'den büyük olsaydı ne olurdu?** m ≥ n olursa çözme bize m değil m mod n verirdi ve bilgi kaybolurdu. Bu yüzden m < n şart ve uzun mesajlar bloklara bölünüyor. `sayi_sifrele` bu kuralı kontrol ediyor.

**m ile n aralarında asal değilse RSA çalışır mı?** Çalışıyor. n = 3233 için 61'in ve 53'ün katları dahil 0'dan 3232'ye kadar bütün değerleri test ettik.

**Şifreleme neden çözmeden hızlı?** e 17 bit, d yaklaşık 2048 bit. Kare al ve çarp döngüsü üssün bit sayısı kadar dönüyor. Ölçümde şifreleme 0,2 ms, çözme 23 ms.

**Python'da pow varken neden kendi üs alma fonksiyonumuzu yazdık?** Algoritmanın nasıl çalıştığını göstermek için. Testte 300 rastgele örnekte `pow` ile aynı sonucu verdiğini kontrol ettik. `pow` C ile yazıldığı için biraz daha hızlı ama yaptığı iş aynı.

**Neden random değil de secrets?** `random` modülü Mersenne Twister kullanıyor ve art arda 624 çıktısı görülürse sonraki çıktıları tahmin edilebiliyor. `secrets` işletim sisteminin kriptografik rastgele sayı üreticisini kullanıyor. Anahtar üretiminde tahmin edilebilir sayı kullanmak anahtarı tahmin edilebilir yapar.

**Neden hibrit? Sadece AES yetmez miydi?** AES'te iki tarafın aynı anahtarı bilmesi gerekiyor ve o anahtarı göndermek için yine güvenli bir yol lazım. RSA'da açık anahtar herkese verilebiliyor. Hibritte RSA sadece 32 baytlık anahtarı taşıyor, veriyi hızlı olan AES şifreliyor. 10 MB veride sadece RSA ile çözme tahminen 25 dakika sürüyor, hibritte 52 ms.

**AES anahtarı nerede saklanıyor?** Hiçbir yerde. Her mesaj için yeniden üretiliyor ve paketin içinde RSA ile şifrelenmiş olarak taşınıyor. Onu sadece gizli RSA anahtarının sahibi çıkarabiliyor.

**GCM etiketi ne işe yarıyor?** Şifreli veri, başlık ya da şifreli anahtar değiştirilirse çözme kesin olarak reddediliyor. Yani hibrit modda gizliliğin yanında bütünlük de sağlanıyor.

**AES neden sıfırdan yazılmadı?** Ödevin konusu RSA ve onu tamamen kendimiz yazdık. Simetrik şifreyi kendin yazmak güvenlik açısından önerilmiyor, bu yüzden AES için standart `cryptography` paketini kullandık.

**Hibrit yöntem ses ya da resim gibi dosyalarda da çalışıyor mu?** Evet. `hibrit-sifrele --dosya` her türlü dosyayı şifreliyor ve boyut sınırı yok. 480 KB'lık bir konuşma kaydıyla denedik, çözülen dosya birebir aynı çıktı. Parola paylaşmaya da gerek kalmıyor: açık anahtarı olan herkes şifreleyebiliyor, sadece gizli anahtarın sahibi açabiliyor.
