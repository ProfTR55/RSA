"""RSA'nın kullandığı temel sayı teorisi fonksiyonları.

Bu dosyadaki fonksiyonlar RSA'nın matematik iskeletidir:
  ebob()                -> e seçilirken EBOB(e, φ(n)) = 1 kontrolü
  genisletilmis_oklid() -> gizli üs d'yi bulmak için
  mod_ters()            -> d = e^-1 mod φ(n)
  mod_us()              -> şifreleme (m^e mod n) ve çözme (c^d mod n)

Hiçbiri hazır kütüphane kullanmıyor. Python'un pow(a, b, m) fonksiyonu
mod_us() ile aynı işi yapar, testlerde ikisinin aynı sonucu verdiği
kontrol ediliyor.
"""


def ebob(a: int, b: int) -> int:
    """Öklid algoritması ile en büyük ortak bölen.

    EBOB(a, b) = EBOB(b, a mod b) eşitliği kullanılır. Kalan 0 olunca
    elimizde kalan sayı EBOB'dur.
    Örnek: EBOB(3120, 17): (3120, 17) -> (17, 9) -> (9, 8) -> (8, 1) -> (1, 0) = 1
    """
    while b != 0:
        a, b = b, a % b
    return a


def genisletilmis_oklid(a: int, b: int, adimlar: list | None = None) -> tuple[int, int, int]:
    """a*x + b*y = EBOB(a, b) eşitliğini sağlayan (EBOB, x, y) üçlüsünü döndürür.

    Normal Öklid gibi bölmeye devam eder ama her kalanı a ve b cinsinden
    yazmayı da takip eder: kalan = a*x + b*y. Kalan 1 olduğunda
    1 = a*x + b*y olur, yani y sayısı b'nin mod a'ya göre tersidir.

    adimlar listesi verilirse her bölme adımı oraya kaydedilir
    (demo'da tabloyu yazdırmak için).
    """
    eski_r, r = a, b
    eski_x, x = 1, 0          # a = a*1 + b*0
    eski_y, y = 0, 1          # b = a*0 + b*1
    while r != 0:
        bolum = eski_r // r
        kalan = eski_r - bolum * r
        yeni_x = eski_x - bolum * x
        yeni_y = eski_y - bolum * y
        if adimlar is not None:
            # eski_r = bolum * r + kalan  ve  kalan = a*yeni_x + b*yeni_y
            adimlar.append((eski_r, bolum, r, kalan, yeni_x, yeni_y))
        eski_r, r = r, kalan
        eski_x, x = x, yeni_x
        eski_y, y = y, yeni_y
    return eski_r, eski_x, eski_y


def mod_ters(e: int, m: int, adimlar: list | None = None) -> int:
    """e * d ≡ 1 (mod m) olacak şekilde d'yi bulur.

    genisletilmis_oklid(m, e) bize m*x + e*y = 1 verir. Bu eşitliğin
    mod m'ye göre karşılığı e*y ≡ 1 olduğu için d = y mod m.
    y negatif çıkabilir, % m onu 0..m-1 aralığına taşır.
    """
    g, _, y = genisletilmis_oklid(m, e, adimlar)
    if g != 1:
        raise ValueError(f"{e} sayısının mod {m} tersi yok, çünkü EBOB({e}, {m}) = {g}")
    return y % m


def mod_us(taban: int, us: int, mod: int, adimlar: list | None = None) -> int:
    """Hızlı modüler üs alma (kare al ve çarp yöntemi): taban^us mod mod.

    Üssü ikilik tabanda düşünürüz. Örnek: 17 = 10001 (ikilik), yani
    taban^17 = taban^16 * taban^1. Her turda tabanın karesini alırız
    (taban, taban^2, taban^4, taban^8, taban^16 ...) ve üssün o turdaki
    biti 1 ise o değeri sonuca çarparız.

    2048 bitlik bir d için d kere çarpmak imkânsızdır (yaklaşık 2^2048
    çarpma). Bu yöntem en fazla 2 x 2048 çarpma yapar. Her çarpmadan
    sonra mod alındığı için sayılar hiçbir zaman mod'dan büyümez.
    """
    if us < 0:
        raise ValueError("Üs negatif olamaz")
    if mod == 1:
        return 0
    sonuc = 1
    taban = taban % mod
    while us > 0:
        bit = us & 1                         # üssün en sağdaki biti
        if bit == 1:
            sonuc = (sonuc * taban) % mod
        if adimlar is not None:
            adimlar.append((bit, taban, sonuc))
        taban = (taban * taban) % mod        # bir sonraki tur için kare
        us >>= 1                             # üssü bir bit sağa kaydır
    return sonuc
