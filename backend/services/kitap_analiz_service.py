import json
import re
from collections import Counter
from pathlib import Path

import yaml

from backend.services.kalip_yaml_service import (
    extract_kalip_yaml_meta,
    get_all_kalip_yaml_files,
    normalize_kalip_yaml_data,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR = BASE_DIR / "output"
ANALIZ_DIR = BASE_DIR / "backend" / "data"

ANALIZ_DOSYASI = ANALIZ_DIR / "kitap_soru_tipi_analizi.yaml"
PDF_OZET_CACHE = OUTPUT_DIR / "pdf_ozetleri_cache.json"


SORU_TIPI_KATALOGU = [
    {
        "id": "T01",
        "ad": "Es Gruplari Sayip Toplami Bulma",
        "kategori": "carpma",
        "aciklama": "Es nesne gruplarini saydirip toplam coklugu bulduran gorsel temelli soru tipi.",
        "anahtarlar": [
            "es grup", "grupland", "grup", "toplam", "nesne", "sayma cubuk", "tekrarli toplama"
        ],
    },
    {
        "id": "T02",
        "ad": "Ritmik Sayma ve Tekrarli Toplamadan Carpma",
        "kategori": "carpma",
        "aciklama": "Ritmik sayma ile tekrarlı toplama arasındaki iliskiyi carpma cumlesine donusturen soru tipi.",
        "anahtarlar": [
            "ritmik sayma", "ikiser", "beser", "onar", "tekrarli toplama", "carpma", "toplama ile carpma"
        ],
    },
    {
        "id": "T03",
        "ad": "Carpim Tablosu ve Oruntu Tamamlama",
        "kategori": "carpma",
        "aciklama": "Carpim tablosu, eksik carpim sonucu ve oruntu tamamlama odakli soru tipi.",
        "anahtarlar": [
            "carpim tablosu", "eksik", "oruntu", "tablo", "eslestirme", "uygun sayi", "balon"
        ],
    },
    {
        "id": "T04",
        "ad": "Carpmanin Degisme Ozelligi ve Esdegerlik",
        "kategori": "carpma",
        "aciklama": "Carpanlarin yer degistirse de sonucun ayni kaldigini fark ettiren karsilastirma soru tipi.",
        "anahtarlar": [
            "degisme ozelligi", "ayni sonuc", "karsilastirma", "esdeger", "iki farkli islem"
        ],
    },
    {
        "id": "T05",
        "ad": "Esit Paylastirma ile Bolme",
        "kategori": "bolme",
        "aciklama": "Verilen coklugu esit gruplara ayirip grup sayisi veya her gruptaki miktari bulduran soru tipi.",
        "anahtarlar": [
            "esit paylastirma", "esit dagitim", "bolme", "paylasma", "grup olusturma", "kac grup"
        ],
    },
    {
        "id": "T06",
        "ad": "Ardisik Cikarma ile Bolme Anlamlandirma",
        "kategori": "bolme",
        "aciklama": "Bolmeyi ardisik cikarma veya azalan nesne modeliyle kurduran soru tipi.",
        "anahtarlar": [
            "ardisik cikarma", "eksilen", "azalarak", "bolme", "kac kez", "kalan"
        ],
    },
    {
        "id": "T07",
        "ad": "Carpma Bolme Iliskisi ve Sonuc Kontrolu",
        "kategori": "carpma_bolme",
        "aciklama": "Bir bolme ya da carpma sonucunu ters islem veya iliski kurarak kontrol ettiren soru tipi.",
        "anahtarlar": [
            "carpma ve bolme arasindaki iliski", "kontrol", "ters islem", "muhakeme", "sonuc"
        ],
    },
    {
        "id": "T08",
        "ad": "Tek Adimli Gorsel Problem Cozme",
        "kategori": "problem",
        "aciklama": "Gorselden tek islem secerek toplama, cikarma ya da carpma ile sonuca goturen soru tipi.",
        "anahtarlar": [
            "problem cozme", "gunluk yasam", "gorsel", "tek adim", "toplama", "cikarma", "hangi islem"
        ],
    },
    {
        "id": "T09",
        "ad": "Iki Adimli Problem ve Islem Secimi",
        "kategori": "problem",
        "aciklama": "Metin ve gorsel yorumlayip iki adimda uygun islemleri seceyi gerektiren soru tipi.",
        "anahtarlar": [
            "iki adim", "problem", "yorumlama", "verilenler", "istenenler", "dogru cozumu kur"
        ],
    },
    {
        "id": "T10",
        "ad": "Eksik Terim ve Bilinmeyen Bulma",
        "kategori": "esitlik",
        "aciklama": "Eksik toplanan, eksilen, cikan veya carpan gibi bilinmeyenleri bulduran soru tipi.",
        "anahtarlar": [
            "eksik", "bilinmeyen", "eksik sayi", "eksik toplanan", "eksilen", "cikan", "eksik carpan"
        ],
    },
    {
        "id": "T11",
        "ad": "Eldeli Toplama ve Onluk Bozarak Cikarma",
        "kategori": "toplama_cikarma",
        "aciklama": "Basamak degeri duyarliligi gerektiren eldeli toplama ve onluk bozma soru tipi.",
        "anahtarlar": [
            "eldeli toplama", "onluk bozarak cikarma", "basamak degeri", "elde", "onluk"
        ],
    },
    {
        "id": "T12",
        "ad": "Islem Sonucu Karsilastirma, Eslestirme ve Sifreleme",
        "kategori": "muhakeme",
        "aciklama": "Islem sonucunu karsilastirma, dogru sonucu eslestirme veya sifre cozumleme yapan soru tipi.",
        "anahtarlar": [
            "eslestirme", "karsilastirma", "sifre", "islem sonuclarini karsilastirma", "islem sonucu"
        ],
    },
]

MIKRO_TIP_SABLONLARI = [
    {
        "id": "M01",
        "ad": "Gorselden Es Gruplari Sayip Toplam Bulma",
        "kategori": "carpma",
        "temsil_bicimi": "gorsel",
        "islem_yapisi": "es gruplardan toplam bulma",
        "soru_komutu": "Gorseldeki es gruplarin toplamini bul.",
        "anahtarlar": ["es grup", "grup", "toplam", "nesne"],
        "gorsel_tasarimi": {
            "duzen": "Ayni sayida nesne iceren ayri kutucuklar veya tabaklar",
            "zorunlu_ogeler": ["es grup sinirlari", "ayni tur nesneler", "net grup ayrimi"],
            "yerlesim_notu": "Gruplar satir veya sutun halinde esit araliklarla dizilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci once grup sayisini, sonra her gruptaki nesne sayisini belirler.",
            "beklenen_eylem": "Gruplari sayip tekrarli toplama veya carpma mantigi kurar.",
            "yanlis_okuma_riski": "Gruplari tek tek nesnelerle karistirma veya bir grubu atlama.",
        },
    },
    {
        "id": "M02",
        "ad": "Tekrarli Toplamayi Carpma Cumlesine Donusturme",
        "kategori": "carpma",
        "temsil_bicimi": "islem-donusumu",
        "islem_yapisi": "tekrarli toplama -> carpma",
        "soru_komutu": "Tekrarli toplama ifadesinin carpma cumlesini yaz.",
        "anahtarlar": ["tekrarli toplama", "carpma", "toplama ile carpma"],
        "gorsel_tasarimi": {
            "duzen": "Tekrarlanan toplamlarin alt alta ya da grup grup gosterimi",
            "zorunlu_ogeler": ["es tekrarlar", "toplama ifadesini destekleyen grup yapisi"],
            "yerlesim_notu": "Her tekrar ayni bicimde gosterilmeli, tekrar sayisi kolay sayilabilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci ayni toplamin kac kez tekrarlandigini gorselden ceker.",
            "beklenen_eylem": "Toplanan sayi ile tekrar sayisini carpma cumlesine cevirir.",
            "yanlis_okuma_riski": "Toplanan sayi ile tekrar sayisini yer degistirme.",
        },
    },
    {
        "id": "M03",
        "ad": "Ritmik Sayarak Sonucu Bulma",
        "kategori": "carpma",
        "temsil_bicimi": "ritmik sayma",
        "islem_yapisi": "ritmik sayma",
        "soru_komutu": "Ritmik sayarak toplam sonucu bul.",
        "anahtarlar": ["ritmik sayma", "ikiser", "beser", "onar"],
        "gorsel_tasarimi": {
            "duzen": "Art arda eklenen esit miktarlar ya da numarali duraklar",
            "zorunlu_ogeler": ["ardisik adimlar", "her adimda sabit artis"],
            "yerlesim_notu": "Soldan saga ilerleyen sirali bir akis hissi verilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci her adimi ritmik saymayla izler ve son degere ulasir.",
            "beklenen_eylem": "Sabit artis miktarini koruyarak atlamali sayma yapar.",
            "yanlis_okuma_riski": "Bir adimi atlama veya artis miktarini degistirme.",
        },
    },
    {
        "id": "M04",
        "ad": "Carpma Cumlesini Gorsel ile Eslestirme",
        "kategori": "carpma",
        "temsil_bicimi": "eslestirme",
        "islem_yapisi": "gorsel -> islem",
        "soru_komutu": "Gorsele uygun carpma cumlesini sec.",
        "anahtarlar": ["eslestirme", "gorsel", "carpma islemi ile eslestirme"],
        "gorsel_tasarimi": {
            "duzen": "Belirgin grup yapisina sahip tek ana gorsel",
            "zorunlu_ogeler": ["grup sayisi", "her grupta esit nesne"],
            "yerlesim_notu": "Gorsel tek bakista islem cumlesine donusebilecek kadar sade olmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci gorselden once grup sayisini sonra grup ici miktari ceker.",
            "beklenen_eylem": "Iki bilgiyi carpma cumlesindeki yerlere yerlestirir.",
            "yanlis_okuma_riski": "Carpanlari ters yorumlama veya toplama cumlesiyle karistirma.",
        },
    },
    {
        "id": "M05",
        "ad": "Carpim Tablosunda Eksik Sonucu Tamamlama",
        "kategori": "carpma",
        "temsil_bicimi": "tablo",
        "islem_yapisi": "eksik sonuc",
        "soru_komutu": "Carpim tablosundaki eksik sonucu bul.",
        "anahtarlar": ["carpim tablosu", "eksik", "uygun sayi"],
        "gorsel_tasarimi": {
            "duzen": "Satir ve sutunlardan olusan tablo veya oruntu serisi",
            "zorunlu_ogeler": ["eksik hucre", "referans hucreler", "duzenli sayi oruntusu"],
            "yerlesim_notu": "Eksik hucre etrafinda yeterli ipucu veren komsu hucreler bulunmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci satir-sutun ya da oruntu devamini inceleyerek eksigi bulur.",
            "beklenen_eylem": "Tablodaki iliskiyi kullanarak sonuca gider.",
            "yanlis_okuma_riski": "Yanlis satir veya sutunu referans alma.",
        },
    },
    {
        "id": "M06",
        "ad": "Eksik Carpani Bulma",
        "kategori": "carpma",
        "temsil_bicimi": "bilinmeyen",
        "islem_yapisi": "eksik carpan",
        "soru_komutu": "Verilen carpimda eksik carpani bul.",
        "anahtarlar": ["eksik carpan", "eksik", "carpma"],
        "gorsel_tasarimi": {
            "duzen": "Toplam sonuc ve bir carpanin verildigi yarim yapili gorsel",
            "zorunlu_ogeler": ["tam toplam", "bilinen grup ya da carpan", "eksik kisim icin bosluk"],
            "yerlesim_notu": "Eksik bilgi gorselde dogrudan sayilabilir ipucu vermeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci toplamdan ve bilinen carpan bilgisinden eksik carpani cikarir.",
            "beklenen_eylem": "Gorseli tersine okuyarak bilinmeyeni bulur.",
            "yanlis_okuma_riski": "Toplami carpanlardan biri sanma.",
        },
    },
    {
        "id": "M07",
        "ad": "Carpmanin Degisme Ozelligini Karsilastirma",
        "kategori": "carpma",
        "temsil_bicimi": "karsilastirma",
        "islem_yapisi": "esdeger carpma",
        "soru_komutu": "Iki carpma isleminin ayni sonucu verip vermedigini belirle.",
        "anahtarlar": ["degisme ozelligi", "ayni sonuc", "iki farkli islem"],
        "gorsel_tasarimi": {
            "duzen": "Ayni toplamı veren iki farkli grup yerlesimi yan yana",
            "zorunlu_ogeler": ["sol ve sag karsilastirma alani", "ayni cokluk", "farkli dizilim"],
            "yerlesim_notu": "Iki temsil ayni stil ile ama farkli yonelimle gosterilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci iki gorselin toplam cokluk acisindan ayni oldugunu fark eder.",
            "beklenen_eylem": "Carpanlarin yer degisse de sonucun degismedigini gerekcelendirir.",
            "yanlis_okuma_riski": "Dizilim farkini miktar farki sanma.",
        },
    },
    {
        "id": "M08",
        "ad": "Esit Paylastirmada Grup Sayisi Bulma",
        "kategori": "bolme",
        "temsil_bicimi": "gorsel-senaryo",
        "islem_yapisi": "bolme ile grup sayisi",
        "soru_komutu": "Esit paylastirmada kac grup olusacagini bul.",
        "anahtarlar": ["esit paylastirma", "kac grup", "paylasma"],
        "gorsel_tasarimi": {
            "duzen": "Toplam nesne ve sabit kapasiteye sahip kaplar",
            "zorunlu_ogeler": ["bos veya dolu kaplar", "toplam nesne havuzu", "esit dagitim ipucu"],
            "yerlesim_notu": "Kap sayisi ya da doldurma adimlari rahat takip edilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci nesneleri gorsel zihninde esit gruplara ayirir.",
            "beklenen_eylem": "Kac grup olustugunu sayar.",
            "yanlis_okuma_riski": "Her gruptaki miktari cevap sanma.",
        },
    },
    {
        "id": "M09",
        "ad": "Esit Paylastirmada Her Gruptaki Miktari Bulma",
        "kategori": "bolme",
        "temsil_bicimi": "gorsel-senaryo",
        "islem_yapisi": "bolme ile grup ici miktar",
        "soru_komutu": "Her gruba dusen nesne sayisini bul.",
        "anahtarlar": ["esit dagitim", "her grupta", "esit paylastirma", "bolme"],
        "gorsel_tasarimi": {
            "duzen": "Sabit sayida kisi/kap ve dagitilacak toplam nesne",
            "zorunlu_ogeler": ["paylasilacak toplam", "alici birimler", "esitlik vurgusu"],
            "yerlesim_notu": "Alici birimler ayni boyut ve es degerde gosterilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci toplam nesneyi alici sayisina gore esit boler.",
            "beklenen_eylem": "Bir birime dusen miktari bulur.",
            "yanlis_okuma_riski": "Alici sayisini cevap yerine yazma.",
        },
    },
    {
        "id": "M10",
        "ad": "Ardisik Cikarma ile Bolme Sonucu Bulma",
        "kategori": "bolme",
        "temsil_bicimi": "azalan model",
        "islem_yapisi": "ardisik cikarma",
        "soru_komutu": "Ardisik cikarma yaparak bolme sonucunu bul.",
        "anahtarlar": ["ardisik cikarma", "bolme", "kac kez"],
        "gorsel_tasarimi": {
            "duzen": "Azalan nesne gruplari veya adim adim eksilen yiginlar",
            "zorunlu_ogeler": ["baslangic coklugu", "her adimda ayni azalis", "kalan durum"],
            "yerlesim_notu": "Adimlar sira numarasi ya da oklarla baglanmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci her cikarma adimini sayarak kac kez eksiltildigini bulur.",
            "beklenen_eylem": "Azalis sayisini bolme sonucu olarak yorumlar.",
            "yanlis_okuma_riski": "Son kalan miktari sonuc sanma.",
        },
    },
    {
        "id": "M11",
        "ad": "Bolme Sonucunu Carpma ile Kontrol Etme",
        "kategori": "carpma_bolme",
        "temsil_bicimi": "kontrol",
        "islem_yapisi": "ters islem",
        "soru_komutu": "Bolme sonucunu carpma ile kontrol et.",
        "anahtarlar": ["kontrol", "carpma ve bolme arasindaki iliski", "ters islem"],
        "gorsel_tasarimi": {
            "duzen": "Bolme sonucu ve bunu dogrulayan grup modeli birlikte",
            "zorunlu_ogeler": ["bolme modeli", "ters islem gorseli", "ayni toplam"],
            "yerlesim_notu": "Iki temsil ard arda ya da yan yana baglantili verilmelidir.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci bulunan bolme sonucunu carpma modeliyle yeniden kurar.",
            "beklenen_eylem": "Carpma ile kontrol ederek dogrular.",
            "yanlis_okuma_riski": "Kontrol icin farkli toplam kullanma.",
        },
    },
    {
        "id": "M12",
        "ad": "Kalanli Durumu Fark Etme",
        "kategori": "bolme",
        "temsil_bicimi": "senaryo",
        "islem_yapisi": "kalan bulma",
        "soru_komutu": "Esit paylastirma sonunda kalan olup olmadigini bul.",
        "anahtarlar": ["kalan", "arti", "bolme"],
        "gorsel_tasarimi": {
            "duzen": "Esit dagitilmis gruplar ve artan nesneler",
            "zorunlu_ogeler": ["tam gruplar", "gruba girmeyen kalan nesneler"],
            "yerlesim_notu": "Kalan nesneler gruplardan ayri bir alanda gosterilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci once tam gruplari sonra artan nesneleri inceler.",
            "beklenen_eylem": "Kalan miktari ya da kalansiz durumu belirtir.",
            "yanlis_okuma_riski": "Kalani yeni bir grup gibi sayma.",
        },
    },
    {
        "id": "M13",
        "ad": "Tek Adimli Toplama Problemi",
        "kategori": "toplama",
        "temsil_bicimi": "senaryo",
        "islem_yapisi": "tek adimli toplama",
        "soru_komutu": "Verilen durumu tek bir toplama islemiyle coz.",
        "anahtarlar": ["toplama", "problem", "gunluk yasam"],
        "gorsel_tasarimi": {
            "duzen": "Birlesen iki ya da daha fazla nesne toplulugu",
            "zorunlu_ogeler": ["ayri baslangic gruplari", "birlesik toplam yorumu"],
            "yerlesim_notu": "Gruplar ilk durumda ayri, sonuc mantiginda birlikte algilanmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci ayri topluluklari birlestirir.",
            "beklenen_eylem": "Toplam coklugu bulur.",
            "yanlis_okuma_riski": "Sadece bir grubu sayma.",
        },
    },
    {
        "id": "M14",
        "ad": "Tek Adimli Cikarma Problemi",
        "kategori": "cikarma",
        "temsil_bicimi": "senaryo",
        "islem_yapisi": "tek adimli cikarma",
        "soru_komutu": "Verilen durumu tek bir cikarma islemiyle coz.",
        "anahtarlar": ["cikarma", "problem", "gunluk yasam"],
        "gorsel_tasarimi": {
            "duzen": "Baslangic toplami ve ayrilan/verilen kisimlar",
            "zorunlu_ogeler": ["baslangic cokluk", "cikan kisim", "kalan kisim"],
            "yerlesim_notu": "Ayrilan nesneler kalanlardan gorsel olarak ayrilmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci baslangictan ayrilani cikarir.",
            "beklenen_eylem": "Kalan miktari bulur.",
            "yanlis_okuma_riski": "Baslangic yerine kalan kismi esas alma.",
        },
    },
    {
        "id": "M15",
        "ad": "Iki Adimli Toplama Cikarma Problemi",
        "kategori": "problem",
        "temsil_bicimi": "senaryo",
        "islem_yapisi": "iki adimli islem secimi",
        "soru_komutu": "Iki asamada gerekli islemleri secip sonucu bul.",
        "anahtarlar": ["iki adim", "problem", "verilen bilgilerle problem cozme"],
        "gorsel_tasarimi": {
            "duzen": "Iki farkli olay veya ard arda iki durum",
            "zorunlu_ogeler": ["1. adim bilgisi", "2. adim bilgisi", "sirali olay akisi"],
            "yerlesim_notu": "Adimlar net siralamayla gosterilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci gorselden ilk ve ikinci islem bilgilerini ayri ayri ceker.",
            "beklenen_eylem": "Dogru sirayla iki islem uygular.",
            "yanlis_okuma_riski": "Adim sirasini karistirma.",
        },
    },
    {
        "id": "M16",
        "ad": "Eldeli Toplama Islemi Kurma",
        "kategori": "toplama",
        "temsil_bicimi": "islem",
        "islem_yapisi": "eldeli toplama",
        "soru_komutu": "Eldeli toplama gerektiren islemi coz.",
        "anahtarlar": ["eldeli toplama", "elde"],
        "gorsel_tasarimi": {
            "duzen": "Onluk ve birlikleri ayiran taban blok ya da nesne modeli",
            "zorunlu_ogeler": ["birlikler", "onluklar", "eldeyi tetikleyen birlik fazlasi"],
            "yerlesim_notu": "Birliklerin onluga donusmesi sezdirilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci birlikleri toplar ve onluk olustugunu fark eder.",
            "beklenen_eylem": "Eldeyi kullanarak sonucu kurar.",
            "yanlis_okuma_riski": "Yeni onlugu saymayi unutma.",
        },
    },
    {
        "id": "M17",
        "ad": "Onluk Bozarak Cikarma Islemi Kurma",
        "kategori": "cikarma",
        "temsil_bicimi": "islem",
        "islem_yapisi": "onluk bozarak cikarma",
        "soru_komutu": "Onluk bozarak cikarma islemini uygula.",
        "anahtarlar": ["onluk bozarak cikarma", "basamak degeri"],
        "gorsel_tasarimi": {
            "duzen": "Onluk cubuklar ve birliklere ayrilan model",
            "zorunlu_ogeler": ["onluk", "birlik", "bozulan onluk"],
            "yerlesim_notu": "Bozulan onluk on birlik olarak gorunur olmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci yeterli birlik olmadiginda bir onlugu bozar.",
            "beklenen_eylem": "Bozulan onlugun birliklerini kullanarak cikarmayi tamamlar.",
            "yanlis_okuma_riski": "Bozulan onlugu hala onluk olarak sayma.",
        },
    },
    {
        "id": "M18",
        "ad": "Eksik Toplanan veya Sonucu Bulma",
        "kategori": "toplama",
        "temsil_bicimi": "bilinmeyen",
        "islem_yapisi": "eksik terim",
        "soru_komutu": "Toplama islemindeki eksik terimi bul.",
        "anahtarlar": ["eksik", "eksik sayi", "eksik oge", "eksik toplanan"],
        "gorsel_tasarimi": {
            "duzen": "Toplam ve parcalardan biri verilip digeri bos birakilan model",
            "zorunlu_ogeler": ["toplam grup", "bilinen parca", "bos/eksik parca alani"],
            "yerlesim_notu": "Toplam ve parcalar arasindaki iliski kolay okunmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci toplamin icinden bilinen parcayi ayirir.",
            "beklenen_eylem": "Eksik toplanani bulur.",
            "yanlis_okuma_riski": "Toplami dogrudan cevap sanma.",
        },
    },
    {
        "id": "M19",
        "ad": "Eksilen ya da Cikani Bulma",
        "kategori": "cikarma",
        "temsil_bicimi": "bilinmeyen",
        "islem_yapisi": "ters cikarma",
        "soru_komutu": "Cikarma islemindeki bilinmeyen terimi bul.",
        "anahtarlar": ["eksilen", "cikan", "eksik sayi", "cikarma"],
        "gorsel_tasarimi": {
            "duzen": "Baslangic-kalan veya ayrilan-kalan iliskisini gosteren model",
            "zorunlu_ogeler": ["bilinen iki miktar", "eksik terim icin ipucu alani"],
            "yerlesim_notu": "Hangi miktarin baslangic hangisinin kalan oldugu net olmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci verilen iki bilgiden bilinmeyen cikarma terimini ceker.",
            "beklenen_eylem": "Eksilen ya da cikani ters dusunerek bulur.",
            "yanlis_okuma_riski": "Kalani cikan sanma.",
        },
    },
    {
        "id": "M20",
        "ad": "Islem Sonucunu Eslestirme",
        "kategori": "muhakeme",
        "temsil_bicimi": "eslestirme",
        "islem_yapisi": "sonuc eslestirme",
        "soru_komutu": "Islem ile sonucunu dogru eslestir.",
        "anahtarlar": ["islem sonuclarini eslestirme", "eslestirme", "dogru sonucu"],
        "gorsel_tasarimi": {
            "duzen": "Bir yanda islemler, diger yanda sonuclar",
            "zorunlu_ogeler": ["ayri iki sutun", "karismayi onleyen bosluk"],
            "yerlesim_notu": "Her islem satir bazinda rahat takip edilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci her islemi hesaplayip uygun sonucu bulur.",
            "beklenen_eylem": "Dogru eslestirmeleri yapar.",
            "yanlis_okuma_riski": "Yalnizca ilk rakama bakarak eslestirme.",
        },
    },
    {
        "id": "M21",
        "ad": "Islem Sonuclarini Karsilastirma",
        "kategori": "muhakeme",
        "temsil_bicimi": "karsilastirma",
        "islem_yapisi": "buyukluk karsilastirma",
        "soru_komutu": "Iki islem sonucunu karsilastir.",
        "anahtarlar": ["karsilastirma", "islemlerin sonuclarini karsilastirma", "buyuk", "kucuk"],
        "gorsel_tasarimi": {
            "duzen": "Yan yana iki islem veya iki sonuc kutusu",
            "zorunlu_ogeler": ["karsilastirilacak iki ifade", "buyuk-kucuk esit baglami"],
            "yerlesim_notu": "Gorsel denge iki tarafi esit onemde gostermeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci iki tarafi hesaplayip buyukluk iliskisi kurar.",
            "beklenen_eylem": "Buyuk, kucuk veya esit kararini verir.",
            "yanlis_okuma_riski": "Islem zorlugu yerine sonucun buyuklugune bakmayi unutma.",
        },
    },
    {
        "id": "M22",
        "ad": "Sifreli Islem Cozme",
        "kategori": "muhakeme",
        "temsil_bicimi": "sifre",
        "islem_yapisi": "kod cozumleme",
        "soru_komutu": "Islem sonuclarindan sifreyi coz.",
        "anahtarlar": ["sifre", "kod", "sifre bulma"],
        "gorsel_tasarimi": {
            "duzen": "Islem-sonuc-harf veya sembol tablosu",
            "zorunlu_ogeler": ["kod tablosu", "cozulecek sifre alani"],
            "yerlesim_notu": "Kodlama mantigi tek bakista gorulecek kadar net olmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci islemleri cozup sonuclari koda cevirir.",
            "beklenen_eylem": "Dogru sirayla sifreyi olusturur.",
            "yanlis_okuma_riski": "Kod sirasini karistirma.",
        },
    },
    {
        "id": "M23",
        "ad": "Gorselden Islem Turunu Secme",
        "kategori": "muhakeme",
        "temsil_bicimi": "gorsel",
        "islem_yapisi": "islem tanima",
        "soru_komutu": "Gorsele uygun islem turunu sec.",
        "anahtarlar": ["gorsellerle islem tanima", "gorsel", "hangi islem"],
        "gorsel_tasarimi": {
            "duzen": "Tek bir olay gorseli ama birden fazla islem yorumu ihtimali",
            "zorunlu_ogeler": ["olay once-sonra iliskisi", "miktar degisimi"],
            "yerlesim_notu": "Islem turunu ayirt ettiren degisim belirgin olmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci gorselde artma, azalma, gruplanma ya da paylasma olup olmadigini okur.",
            "beklenen_eylem": "Dogru islem turunu secer.",
            "yanlis_okuma_riski": "Sadece sayilara bakip baglami gozden kacirma.",
        },
    },
    {
        "id": "M24",
        "ad": "Verilen ve Istenenleri Ayirarak Problem Kurma",
        "kategori": "problem",
        "temsil_bicimi": "senaryo",
        "islem_yapisi": "verilen-istenen ayrimi",
        "soru_komutu": "Verilen bilgilerden dogru cozumu kur.",
        "anahtarlar": ["verilenler", "istenenler", "dogru cozumu kur", "problem cozme"],
        "gorsel_tasarimi": {
            "duzen": "Verilen bilgiler kutucuklari ve hedef/istenen bolumu",
            "zorunlu_ogeler": ["verilen bilgi alanlari", "istenen isaretlemesi"],
            "yerlesim_notu": "Bilgi kalabaligi olmadan ayiklanabilir bir duzen kurulmalı.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci hangi bilgilerin kullanilacagini gorsel isaretlerden anlar.",
            "beklenen_eylem": "Gereksiz bilgiyi eleyip dogru islemi kurar.",
            "yanlis_okuma_riski": "Tum bilgileri kullanmak zorundaymis gibi dusunme.",
        },
    },
    {
        "id": "M25",
        "ad": "Deste ve Duzineyi Sayiya Cevirme",
        "kategori": "sayi",
        "temsil_bicimi": "birim-donusumu",
        "islem_yapisi": "birim cevirisi",
        "soru_komutu": "Deste veya duzineyi sayisal karsiligina cevir.",
        "anahtarlar": ["deste", "duzine"],
        "gorsel_tasarimi": {
            "duzen": "10'lu veya 12'li paketler halinde nesne gosterimi",
            "zorunlu_ogeler": ["paket etiketleri", "tekil ve paketli nesne ayrimi"],
            "yerlesim_notu": "Paketlerin kacli oldugu gorselden fark edilebilir olmalı.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci paket sayisini birim degeri ile esler.",
            "beklenen_eylem": "Deste ya da duzineyi sayisal sonuca donusturur.",
            "yanlis_okuma_riski": "Deste ile duzineyi karistirma.",
        },
    },
    {
        "id": "M26",
        "ad": "Yuvarlama ile Sonucu Tahmin Etme",
        "kategori": "tahmin",
        "temsil_bicimi": "zihinden islem",
        "islem_yapisi": "yaklasik sonuc",
        "soru_komutu": "En yakin onluga yuvarlayip sonucu tahmin et.",
        "anahtarlar": ["yuvarlama", "tahmin", "en yakin onluk"],
        "gorsel_tasarimi": {
            "duzen": "Sayi dogrusu veya yuvarlama tablolu destek",
            "zorunlu_ogeler": ["onluk referanslari", "ara sayi konumu"],
            "yerlesim_notu": "Sayi iki onluk arasinda konumlandirilmis olmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci sayinin hangi onluga yakin oldugunu gorselden belirler.",
            "beklenen_eylem": "Yaklasik sonucu tahmin eder.",
            "yanlis_okuma_riski": "Bir onceki onluga otomatik yuvarlama.",
        },
    },
    {
        "id": "M27",
        "ad": "Yas Problemi veya Iliski Problemi",
        "kategori": "problem",
        "temsil_bicimi": "metin",
        "islem_yapisi": "iliski kurma",
        "soru_komutu": "Metindeki iliskiyi kullanarak sonucu bul.",
        "anahtarlar": ["yas problemleri", "iliski", "gunluk yasam problemleri"],
        "gorsel_tasarimi": {
            "duzen": "Kisi veya nesneler arasindaki iliskiyi gosteren basit bilgi kartlari",
            "zorunlu_ogeler": ["iki kisi/nesne", "yas-fark ya da iliski ipucu"],
            "yerlesim_notu": "Iliski metniyle uyumlu sembolik bir destek verilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci iliski bilgisini gorsel notlarla birlikte yorumlar.",
            "beklenen_eylem": "Fark ya da toplam iliskisini kurar.",
            "yanlis_okuma_riski": "Iliski yonunu ters anlama.",
        },
    },
    {
        "id": "M28",
        "ad": "Basamak Degeri ile Cikarma",
        "kategori": "cikarma",
        "temsil_bicimi": "islem",
        "islem_yapisi": "basamak degeri kullanim",
        "soru_komutu": "Basamak degerinden yararlanarak cikarma yap.",
        "anahtarlar": ["basamak degerleri ile cikarma", "basamak degeri"],
        "gorsel_tasarimi": {
            "duzen": "Onluk-birlik ayrimli tablo veya blok gosterimi",
            "zorunlu_ogeler": ["onluklar", "birlikler", "cikarma islemi baglami"],
            "yerlesim_notu": "Basamaklar karismayacak sekilde dikey veya sutunlu gosterilmeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci her basamagi ayri yorumlar.",
            "beklenen_eylem": "Basamak degerine gore cikarmayi tamamlar.",
            "yanlis_okuma_riski": "Onluk ve birlikleri topluca sayma.",
        },
    },
    {
        "id": "M29",
        "ad": "Esitlikte Eksik Sayiyi Bulma",
        "kategori": "esitlik",
        "temsil_bicimi": "esitlik",
        "islem_yapisi": "esitlik tamamlama",
        "soru_komutu": "Esitligi saglayan eksik sayiyi bul.",
        "anahtarlar": ["esitlik", "eksik sayi", "toplama ve cikarma ile esitlik"],
        "gorsel_tasarimi": {
            "duzen": "Iki tarafi dengeli esitlik modeli veya terazi benzeri temsil",
            "zorunlu_ogeler": ["sol taraf", "sag taraf", "eksik kutu"],
            "yerlesim_notu": "Iki tarafin esitlik iliskisi gorsel olarak vurgulanmali.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci iki tarafi dengeleyerek eksik sayiyi bulur.",
            "beklenen_eylem": "Esitligi koruyan degeri belirler.",
            "yanlis_okuma_riski": "Taraflardan sadece birini hesaplayip durma.",
        },
    },
    {
        "id": "M30",
        "ad": "Zihinden Islem ve Hizli Muhakeme",
        "kategori": "muhakeme",
        "temsil_bicimi": "zihinden islem",
        "islem_yapisi": "sonucu muhakeme etme",
        "soru_komutu": "Zihinden islem yaparak sonucu ya da en uygun secenegi bul.",
        "anahtarlar": ["zihinden islem", "muhakeme", "sonuclarini muhakeme etme"],
        "gorsel_tasarimi": {
            "duzen": "Minimal destekleyici gorsel veya islem kartlari",
            "zorunlu_ogeler": ["sayisal ipucu", "gereksiz detay olmamasi"],
            "yerlesim_notu": "Gorsel yardimci olmali, cozumu tamamen ele vermemeli.",
        },
        "gorsel_kullanim": {
            "cozum_adimi": "Ogrenci gorseli yalnizca hizli referans olarak kullanir.",
            "beklenen_eylem": "Zihinden muhakeme ile secenegi daraltir.",
            "yanlis_okuma_riski": "Gorselde olmayan fazladan bilgi varsayma.",
        },
    },
]


def _normalize_text(value) -> str:
    text = "" if value is None else str(value)
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    text = text.translate(tr_map).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _match_score(text: str, keywords: list[str]) -> int:
    score = 0
    for keyword in keywords:
        normalized = _normalize_text(keyword)
        if normalized and normalized in text:
            score += 1
    return score


def _load_cached_ozetler() -> list[dict]:
    if not PDF_OZET_CACHE.exists():
        return []
    try:
        data = json.loads(PDF_OZET_CACHE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _load_kalip_ozetleri() -> list[dict]:
    kayitlar = []
    for path in get_all_kalip_yaml_files():
        try:
            parsed = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        normalized = normalize_kalip_yaml_data(parsed, source_name=path.name) or {}
        meta = extract_kalip_yaml_meta(normalized)
        tanim = normalized.get("kalip_tanimi", {}) if isinstance(normalized, dict) else {}
        if not tanim:
            tanim = {
                "ozet": (normalized.get("meta") or {}).get("aciklama", ""),
                "ana_beceri": (normalized.get("tymm_uyum_kurallari", {}).get("izinli_icerik", {}) or {}).get("beceriler", []),
            }
        beceriler = (normalized.get("izinli_icerikler") or {}).get("beceriler", [])
        kayitlar.append(
            {
                "dosya": path.name,
                "meta_id": meta.get("id", path.stem),
                "ad": meta.get("ad", path.stem),
                "zorluk": meta.get("difficulty", meta.get("zorluk", "")),
                "kazanimlar": meta.get("kazanim_odagi", []) or [],
                "ozet": tanim.get("ozet", ""),
                "ana_beceri": tanim.get("ana_beceri", []) or [],
                "olculen_beceriler": beceriler or [],
            }
        )
    return kayitlar


def _build_page_text(ozet: dict) -> str:
    parts = [
        ozet.get("konu_basligi", ""),
        ozet.get("alt_konu", ""),
        ozet.get("sayfa_turu", ""),
        ozet.get("ozet", ""),
        " ".join(ozet.get("anahtar_kavramlar", []) or []),
        " ".join(ozet.get("ogrenme_amaclari", []) or []),
    ]
    return _normalize_text(" ".join(parts))


def _build_kalip_text(kalip: dict) -> str:
    parts = [
        kalip.get("meta_id", ""),
        kalip.get("ad", ""),
        kalip.get("zorluk", ""),
        kalip.get("ozet", ""),
        " ".join(kalip.get("kazanimlar", [])),
        " ".join(kalip.get("ana_beceri", [])),
        " ".join(kalip.get("olculen_beceriler", [])),
    ]
    return _normalize_text(" ".join(parts))


def _is_relevant_math_page(ozet: dict) -> bool:
    text = _build_page_text(ozet)
    gerekli = [
        "toplama", "cikarma", "carpma", "bolme", "problem", "esitlik",
        "ritmik", "yuvarlama", "tahmin", "deste", "duzine", "islem", "sayi"
    ]
    return any(kelime in text for kelime in gerekli)


def _infer_generic_variants(ozet: dict) -> list[dict]:
    text = _build_page_text(ozet)
    sayfa_no = ozet.get("sayfa_no", 0)
    alt_konu = ozet.get("alt_konu", "Bilinmiyor") or "Bilinmiyor"
    sayfa_turu = ozet.get("sayfa_turu", "Bilinmiyor") or "Bilinmiyor"
    variants = [
        {
            "tip_id": f"G{sayfa_no:03d}_A",
            "ad": f"{alt_konu} - {sayfa_turu} Uygulamasi",
            "kategori": "sayfa_tabanli",
            "temsil_bicimi": sayfa_turu,
            "islem_yapisi": alt_konu,
            "soru_komutu": f"{alt_konu} kazaniminin {sayfa_turu} tipinde uygulamasi.",
            "kaynak_sayfa": sayfa_no,
            "konu_basligi": ozet.get("konu_basligi", "Bilinmiyor") or "Bilinmiyor",
            "alt_konu": alt_konu,
            "sayfa_turu": sayfa_turu,
            "tespit_gerekcesi": "Sayfanin konu ve tur bilgisinden uretildi.",
            "eslesme_anahtarlari": [_normalize_text(alt_konu), _normalize_text(sayfa_turu)],
        }
    ]
    if any(k in text for k in ["gorsel", "nesne", "balon", "kubuk", "cicek", "vazo", "tabak", "folluk"]):
        variants.append(
            {
                "tip_id": f"G{sayfa_no:03d}_B",
                "ad": f"{alt_konu} - Gorsel Yorumlama Varyanti",
                "kategori": "sayfa_tabanli",
                "temsil_bicimi": "gorsel",
                "islem_yapisi": alt_konu,
                "soru_komutu": "Gorseli yorumlayip uygun sonuca ulas.",
                "kaynak_sayfa": sayfa_no,
                "konu_basligi": ozet.get("konu_basligi", "Bilinmiyor") or "Bilinmiyor",
                "alt_konu": alt_konu,
                "sayfa_turu": sayfa_turu,
                "tespit_gerekcesi": "Sayfa ozetinde gorsel/nesne temsili bulundu.",
                "eslesme_anahtarlari": [_normalize_text(alt_konu), "gorsel", "nesne"],
            }
        )
    if any(k in text for k in ["gunluk yasam", "problem", "senaryo", "arkadas", "ayse", "ali", "ece"]):
        variants.append(
            {
                "tip_id": f"G{sayfa_no:03d}_C",
                "ad": f"{alt_konu} - Senaryolu Problem Varyanti",
                "kategori": "sayfa_tabanli",
                "temsil_bicimi": "senaryo",
                "islem_yapisi": alt_konu,
                "soru_komutu": "Senaryodaki verilenleri kullanarak problemi coz.",
                "kaynak_sayfa": sayfa_no,
                "konu_basligi": ozet.get("konu_basligi", "Bilinmiyor") or "Bilinmiyor",
                "alt_konu": alt_konu,
                "sayfa_turu": sayfa_turu,
                "tespit_gerekcesi": "Sayfa ozetinde problem veya gunluk yasam baglami bulundu.",
                "eslesme_anahtarlari": [_normalize_text(alt_konu), "problem", "gunluk yasam"],
            }
        )
    return variants


def _generate_microtypes_for_page(ozet: dict) -> list[dict]:
    if not _is_relevant_math_page(ozet):
        return []

    text = _build_page_text(ozet)
    sayfa_no = ozet.get("sayfa_no", 0)
    konu = ozet.get("konu_basligi", "Bilinmiyor") or "Bilinmiyor"
    alt_konu = ozet.get("alt_konu", "Bilinmiyor") or "Bilinmiyor"
    sayfa_turu = ozet.get("sayfa_turu", "Bilinmiyor") or "Bilinmiyor"

    microtypes = []
    for sablon in MIKRO_TIP_SABLONLARI:
        score = _match_score(text, sablon["anahtarlar"])
        if score <= 0:
            continue
        microtypes.append(
            {
                "tip_id": f"{sablon['id']}_{sayfa_no:03d}",
                "kok_tipi": sablon["id"],
                "ad": sablon["ad"],
                "granularite": "mikro",
                "kategori": sablon["kategori"],
                "temsil_bicimi": sablon["temsil_bicimi"],
                "islem_yapisi": sablon["islem_yapisi"],
                "soru_komutu": sablon["soru_komutu"],
                "kaynak_sayfa": sayfa_no,
                "konu_basligi": konu,
                "alt_konu": alt_konu,
                "sayfa_turu": sayfa_turu,
                "gorsel_tasarimi": sablon.get("gorsel_tasarimi", {}),
                "gorsel_kullanim": sablon.get("gorsel_kullanim", {}),
                "tespit_gerekcesi": f"Sayfa ozeti anahtar eslesmesi skoru={score}",
                "eslesme_anahtarlari": sablon["anahtarlar"],
            }
        )

    microtypes.extend(_infer_generic_variants(ozet))

    tekil = []
    gorulen = set()
    for micro in microtypes:
        anahtar = (micro["ad"], micro.get("kaynak_sayfa"), micro.get("tip_id"))
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        tekil.append(micro)
    return tekil


def build_book_question_type_analysis(ozetler: list[dict] | None = None) -> dict:
    ozetler = ozetler or _load_cached_ozetler()
    kaliplar = _load_kalip_ozetleri()

    konu_sayaci = Counter(
        o.get("konu_basligi", "Bilinmiyor") or "Bilinmiyor"
        for o in ozetler
    )
    sayfa_turu_sayaci = Counter(
        o.get("sayfa_turu", "Bilinmiyor") or "Bilinmiyor"
        for o in ozetler
    )

    envanter = []
    for tip in SORU_TIPI_KATALOGU:
        page_hits = []
        for ozet in ozetler:
            score = _match_score(_build_page_text(ozet), tip["anahtarlar"])
            if score > 0:
                page_hits.append((score, ozet))
        page_hits.sort(key=lambda item: (-item[0], item[1].get("sayfa_no", 9999)))

        kalip_hits = []
        for kalip in kaliplar:
            score = _match_score(_build_kalip_text(kalip), tip["anahtarlar"])
            if score > 0:
                kalip_hits.append((score, kalip))
        kalip_hits.sort(key=lambda item: (-item[0], item[1].get("meta_id", "")))

        konu_basliklari = Counter()
        alt_konular = Counter()
        kazanimlar = Counter()
        for _, ozet in page_hits:
            konu_basliklari[ozet.get("konu_basligi", "Bilinmiyor") or "Bilinmiyor"] += 1
            alt_konular[ozet.get("alt_konu", "Bilinmiyor") or "Bilinmiyor"] += 1
            for kazanim in ozet.get("ogrenme_amaclari", []) or []:
                if isinstance(kazanim, str) and "MAT" in kazanim.upper():
                    kazanimlar[kazanim] += 1

        envanter.append(
            {
                "tip_id": tip["id"],
                "ad": tip["ad"],
                "kategori": tip["kategori"],
                "aciklama": tip["aciklama"],
                "tespit_edilen_yogunluk": len(page_hits),
                "kitap_kaniti": {
                    "ornek_sayfalar": [hit[1].get("sayfa_no") for hit in page_hits[:8]],
                    "konu_basliklari": [ad for ad, _ in konu_basliklari.most_common(4)],
                    "alt_konular": [ad for ad, _ in alt_konular.most_common(6)],
                    "ilgili_kazanimlar": [ad for ad, _ in kazanimlar.most_common(6)],
                },
                "eslesen_kaliplar": [
                    {
                        "id": hit[1].get("meta_id"),
                        "ad": hit[1].get("ad"),
                        "zorluk": hit[1].get("zorluk"),
                    }
                    for hit in kalip_hits[:8]
                ],
                "eslesme_anahtarlari": tip["anahtarlar"],
            }
        )

    mikro_tipler = []
    for ozet in ozetler:
        mikro_tipler.extend(_generate_microtypes_for_page(ozet))

    analiz = {
        "kitap_analizi": {
            "kaynak_dosya": PDF_OZET_CACHE.name,
            "toplam_sayfa": len(ozetler),
            "konu_dagilimi": [{ "konu": konu, "adet": adet } for konu, adet in konu_sayaci.most_common(12)],
            "sayfa_turu_dagilimi": [{ "tur": tur, "adet": adet } for tur, adet in sayfa_turu_sayaci.most_common()],
            "baskin_oruntuler": [
                "Carpma ve bolme anlatimlari gorsel alistirmalarla destekleniyor.",
                "Problem cozme sayfalarinda islem secimi ve verilen-istenen ayrimi one cikiyor.",
                "Toplama-cikarma unitesinde eksik terim, eldeli toplama ve onluk bozma odakli sorular yogun.",
                "Karsilastirma, eslestirme ve sifreleme etkinlikleri muhakeme boyutunu guclendiriyor.",
            ],
            "makro_soru_tipi_envanteri": envanter,
            "soru_tipi_envanteri": envanter,
            "mikro_soru_tipi_sayisi": len(mikro_tipler),
            "mikro_soru_tipleri": mikro_tipler,
        }
    }
    return analiz


def save_book_question_type_analysis(analiz: dict) -> Path:
    ANALIZ_DIR.mkdir(parents=True, exist_ok=True)
    ANALIZ_DOSYASI.write_text(
        yaml.safe_dump(analiz, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    return ANALIZ_DOSYASI


def get_or_create_book_question_type_analysis(ozetler: list[dict] | None = None) -> dict:
    analiz = build_book_question_type_analysis(ozetler=ozetler)
    save_book_question_type_analysis(analiz)
    return analiz


def _build_selection_text(kalip: dict, kalip_yaml_meta: dict | None = None) -> str:
    parts = [
        str(kalip.get("id", "")),
        kalip.get("ad", ""),
        kalip.get("zorluk", ""),
        kalip.get("aciklama", ""),
        kalip.get("ogrenme_amaci", ""),
        kalip.get("konu", ""),
    ]
    if kalip_yaml_meta:
        parts.extend(
            [
                kalip_yaml_meta.get("id", ""),
                kalip_yaml_meta.get("ad", ""),
                " ".join(kalip_yaml_meta.get("kazanim_odagi", []) or []),
            ]
        )
    return _normalize_text(" ".join(parts))


def select_best_question_types_for_kalip(
    kalip: dict,
    analiz: dict,
    kalip_yaml_meta: dict | None = None,
    limit: int = 3,
) -> list[dict]:
    secim_text = _build_selection_text(kalip, kalip_yaml_meta)
    yaml_meta_id = _normalize_text((kalip_yaml_meta or {}).get("id", ""))
    yaml_meta_ad = _normalize_text((kalip_yaml_meta or {}).get("ad", ""))
    results = []
    kitap_analizi = analiz.get("kitap_analizi", {})
    for tip in kitap_analizi.get("makro_soru_tipi_envanteri", kitap_analizi.get("soru_tipi_envanteri", [])):
        score = _match_score(secim_text, tip.get("eslesme_anahtarlari", []))
        eslesen_kaliplar = tip.get("eslesen_kaliplar", [])
        for eslesen in eslesen_kaliplar:
            if _normalize_text(eslesen.get("id", "")) and _normalize_text(eslesen.get("id", "")) == yaml_meta_id:
                score += 4
            if _normalize_text(eslesen.get("ad", "")) and _normalize_text(eslesen.get("ad", "")) == yaml_meta_ad:
                score += 3
        for kazanim in tip.get("kitap_kaniti", {}).get("ilgili_kazanimlar", []):
            if _normalize_text(kalip.get("ogrenme_amaci", "")) == _normalize_text(kazanim):
                score += 2
        if score <= 0:
            continue
        gerekceler = []
        if yaml_meta_id and any(_normalize_text(x.get("id", "")) == yaml_meta_id for x in eslesen_kaliplar):
            gerekceler.append("Ayni kalip ailesiyle dogrudan eslesiyor")
        if _match_score(secim_text, tip.get("eslesme_anahtarlari", [])) > 0:
            gerekceler.append("Kalip adi/aciklamasi ile kitap tipi arasinda anahtar kelime ortusmesi var")
        if any(_normalize_text(kalip.get("ogrenme_amaci", "")) == _normalize_text(k) for k in tip.get("kitap_kaniti", {}).get("ilgili_kazanimlar", [])):
            gerekceler.append("Ogrenme amaci kitapta bu soru tipiyle birlikte geciyor")
        results.append(
            {
                "tip_id": tip.get("tip_id"),
                "ad": tip.get("ad"),
                "granularite": "makro",
                "kategori": tip.get("kategori"),
                "uygunluk_skoru": score,
                "gerekce": "; ".join(gerekceler) if gerekceler else "Konu ve islem yapisi bu tipe yakin",
                "kitap_kaniti": {
                    "ornek_sayfalar": tip.get("kitap_kaniti", {}).get("ornek_sayfalar", [])[:5],
                    "alt_konular": tip.get("kitap_kaniti", {}).get("alt_konular", [])[:3],
                    "ilgili_kazanimlar": tip.get("kitap_kaniti", {}).get("ilgili_kazanimlar", [])[:3],
                },
            }
        )

    for tip in kitap_analizi.get("mikro_soru_tipleri", []):
        score = _match_score(secim_text, tip.get("eslesme_anahtarlari", []))
        if _normalize_text(tip.get("konu_basligi", "")) in secim_text:
            score += 1
        if _normalize_text(tip.get("alt_konu", "")) in secim_text:
            score += 2
        if score <= 0:
            continue
        results.append(
            {
                "tip_id": tip.get("tip_id"),
                "ad": tip.get("ad"),
                "granularite": "mikro",
                "kategori": tip.get("kategori"),
                "uygunluk_skoru": score,
                "gerekce": f"Kaynak sayfa {tip.get('kaynak_sayfa')} ve '{tip.get('alt_konu')}' alt konusuyla ortusuyor",
                "kitap_kaniti": {
                    "ornek_sayfalar": [tip.get("kaynak_sayfa")],
                    "alt_konular": [tip.get("alt_konu")],
                    "ilgili_kazanimlar": [],
                },
                "gorsel_tasarimi": tip.get("gorsel_tasarimi", {}),
                "gorsel_kullanim": tip.get("gorsel_kullanim", {}),
            }
        )
    results.sort(key=lambda item: (-item["uygunluk_skoru"], item["tip_id"]))
    secilenler = []
    mikro_adet = 0
    makro_adet = 0
    for item in results:
        if item.get("granularite") == "mikro" and mikro_adet >= max(2, limit):
            continue
        if item.get("granularite") == "makro" and makro_adet >= 2:
            continue
        secilenler.append(item)
        if item.get("granularite") == "mikro":
            mikro_adet += 1
        else:
            makro_adet += 1
        if len(secilenler) >= max(limit, 5):
            break
    return secilenler


def summarize_selected_question_types(secimler: list[dict]) -> str:
    if not secimler:
        return "Kalip icin belirgin bir soru tipi secilemedi."
    satirlar = []
    for secim in secimler:
        satirlar.append(
            f"- {secim['tip_id']} | {secim['ad']} | tur={secim.get('granularite', 'bilinmiyor')} | skor={secim['uygunluk_skoru']} | "
            f"sayfalar={secim['kitap_kaniti'].get('ornek_sayfalar', [])} | gerekce={secim['gerekce']}"
        )
    return "\n".join(satirlar)
