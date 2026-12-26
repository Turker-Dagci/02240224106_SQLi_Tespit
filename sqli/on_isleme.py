"""Eğitimde ve arka uçta ortak kullanılan metin ön işleme."""
import re

# Maskelemede olduğu gibi kalan SQL sözcükleri; diğer adlar @ simgesine iner.
SQL_SOZCUKLERI = set("""
select from where and or not in is null like between union all distinct as on join inner left right
full outer cross group by order having limit offset top fetch first next rows row only percent asc desc
insert into values update set delete drop create alter table database view index procedure exec execute
declare begin end if then else case when cast convert char chr nchar varchar nvarchar int concat count
sum avg min max sleep benchmark waitfor delay pg_sleep dbms_pipe receive_message dbms_lock dual
extractvalue updatexml regexp_substring rlike regexp exists any some truncate add column constraint
primary key foreign references default check unique grant revoke user password master sysdatabases
information_schema tables columns mysql load_file outfile dumpfile md5 elt iif generate_series
make_set crypt_key repeat substring ascii length utl_inaddr get_host_address ctxsys drithsx
""".split())
# Bunlardan biri yoksa metin SQL parçası değil, düz bir değerdir (ad, adres...) ve maskelenmez.
SQL_BELIRTECI = re.compile(
    r"\b(select|insert|update|delete|drop|create|alter|union|where|exec|declare|waitfor|sleep|"
    r"benchmark|and|or|like|rlike|having|case|when|procedure|from)\b"
)
_BOSLUK = re.compile(r"\s+")
_NOKTALAMA_BOSLUGU = re.compile(r"\s*([^\w\s])\s*")
# İki yanı aynı olan karşılaştırma: 1=1, 'a'='a
_AYNI = re.compile(r"((?P<t>['\"]?)\b(?P<d>\w+)\b(?P=t))=(?P=t)(?P=d)\b")
_ONALTILIK = re.compile(r"0x[0-9a-f]+")
_SAYI = re.compile(r"\d+")
_AD = re.compile(r"[^\W\d]\w*")


def sadelestir(metin):
    """Harf büyüklüğü, boşluk ve sayı değeri farklarını siler.

    Sayılar 0'a inince 1=1 ile 1=2 ayırt edilemezdi; iki yanı aynı olan
    karşılaştırmalar bu yüzden önceden == ile işaretlenir.

    Veri setinde saldırılar hep küçük harfli ve parantez çevresi çift boşluklu,
    normal SQL ise büyük harfli. Bu biçim farkları silinmezse model saldırıyı
    değil, verinin nasıl hazırlandığını öğrenir.
    """
    metin = _BOSLUK.sub(" ", metin.lower()).strip()
    metin = _NOKTALAMA_BOSLUGU.sub(r"\1", metin)
    metin = _AYNI.sub(lambda m: m[1] + "=" + m[0][len(m[1]):], metin)
    return _SAYI.sub("0", _ONALTILIK.sub("0x0", metin))


def maskele(sade_metin):
    """SQL içeren metinde tablo, sütun ve değer adlarını @ ile değiştirir.

    Saldırıyı belirleyen sorgunun yapısıdır. Adlar maskelenmezse model veri
    setindeki İngilizce adları ezberler ve aynı saldırıyı başka adlarla kaçırır.
    """
    if not SQL_BELIRTECI.search(sade_metin):
        return sade_metin
    return _AD.sub(lambda m: m[0] if m[0] in SQL_SOZCUKLERI else "@", sade_metin)


def model_metni(metin):
    """Modele giren son biçim."""
    return maskele(sadelestir(metin))
