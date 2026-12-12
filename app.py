# =====================================================================
# Burç Tahmin Anketi ve Analiz Sistemi
# UBTE1201 Dönem Projesi
# Çalıştırmak için terminale:  python -m streamlit run app.py
# =====================================================================

import csv                      # Yanıtları CSV dosyasına yazmak için
import os                       # Dosyanın var olup olmadığını kontrol etmek için
from datetime import datetime   # Yanıtın tarih ve saatini kaydetmek için

import pandas as pd             # CSV dosyasını okuyup analiz etmek için
import streamlit as st          # Web sayfasını oluşturmak için


# ---------------------------------------------------------------------
# 1) AYARLAR VE SABİT VERİLER
# ---------------------------------------------------------------------

DOSYA = "yanitlar.csv"   # Tüm yanıtlar bu dosyada saklanır

ELEMENTLER = ["Ateş", "Toprak", "Hava", "Su"]
NITELIKLER = ["Öncü", "Sabit", "Değişken"]

# Her burç bir element ile bir niteliğin birleşimidir (4 x 3 = 12 burç)
BURC_TABLOSU = {
    ("Ateş", "Öncü"): "Koç",     ("Ateş", "Sabit"): "Aslan",   ("Ateş", "Değişken"): "Yay",
    ("Toprak", "Öncü"): "Oğlak", ("Toprak", "Sabit"): "Boğa",  ("Toprak", "Değişken"): "Başak",
    ("Hava", "Öncü"): "Terazi",  ("Hava", "Sabit"): "Kova",    ("Hava", "Değişken"): "İkizler",
    ("Su", "Öncü"): "Yengeç",    ("Su", "Sabit"): "Akrep",     ("Su", "Değişken"): "Balık",
}

BURCLAR = ["Koç", "Boğa", "İkizler", "Yengeç", "Aslan", "Başak",
           "Terazi", "Akrep", "Yay", "Oğlak", "Kova", "Balık"]

# Görünüm için: her burcun sembolü ve kısa tanımı
BURC_SEMBOLLERI = {
    "Koç": "♈", "Boğa": "♉", "İkizler": "♊", "Yengeç": "♋",
    "Aslan": "♌", "Başak": "♍", "Terazi": "♎", "Akrep": "♏",
    "Yay": "♐", "Oğlak": "♑", "Kova": "♒", "Balık": "♓",
}

BURC_TANIMLARI = {
    "Koç": "Cesur, enerjik ve her işe ilk atılan.",
    "Boğa": "Sabırlı, güvenilir ve konforuna düşkün.",
    "İkizler": "Meraklı, konuşkan ve çok yönlü.",
    "Yengeç": "Duygusal, koruyucu ve sevdiklerine bağlı.",
    "Aslan": "Kendinden emin, cömert ve ilgi odağı.",
    "Başak": "Düzenli, detaycı ve yardımsever.",
    "Terazi": "Uyumlu, adil ve güzellikten hoşlanan.",
    "Akrep": "Tutkulu, kararlı ve sezgileri güçlü.",
    "Yay": "Özgür ruhlu, iyimser ve maceracı.",
    "Oğlak": "Disiplinli, hırslı ve sorumluluk sahibi.",
    "Kova": "Yenilikçi, bağımsız ve sıra dışı.",
    "Balık": "Hayalperest, şefkatli ve sanatçı ruhlu.",
}

ELEMENT_EMOJILERI = {"Ateş": "🔥", "Toprak": "🌿", "Hava": "🌬️", "Su": "💧"}

# İlk 4 soru elementi belirler.
# ÖNEMLİ: Şıklar her soruda şu sırada yazılır -> Ateş, Toprak, Hava, Su
ELEMENT_SORULARI = [
    ("1. Boş bir hafta sonunu nasıl geçirirsin?",
     ["Macera ya da spor yaparım",
      "Evimi düzenler, işlerimi bitiririm",
      "Arkadaşlarla buluşup sohbet ederim",
      "Sevdiklerimle sakin bir gün geçiririm"]),
    ("2. Bir sorunla karşılaşınca ilk ne yaparsın?",
     ["Hemen harekete geçerim",
      "Adım adım plan yaparım",
      "Başkalarıyla konuşup fikir alırım",
      "Sezgilerime güvenirim"]),
    ("3. Arkadaşların seni nasıl tanımlar?",
     ["Enerjik ve cesur",
      "Güvenilir ve sabırlı",
      "Meraklı ve sosyal",
      "Duygusal ve şefkatli"]),
    ("4. Seni en çok ne mutlu eder?",
     ["Bir işte başarılı olmak",
      "Huzur ve güven içinde olmak",
      "Yeni şeyler öğrenmek",
      "Derin, samimi bağlar kurmak"]),
]

# Son 3 soru niteliği belirler.
# ÖNEMLİ: Şıklar her soruda şu sırada yazılır -> Öncü, Sabit, Değişken
NITELIK_SORULARI = [
    ("5. Bir grupta genelde hangi roldesin?",
     ["İşi başlatan",
      "İşi sonuna kadar götüren",
      "Duruma göre uyum sağlayan"]),
    ("6. Planlar son anda değişirse ne yaparsın?",
     ["Hemen yeni plan kurarım",
      "Rahatsız olurum, eski planı isterim",
      "Akışına bırakırım"]),
    ("7. Yeni bir işe nasıl başlarsın?",
     ["Hızlı başlarım, sonra sıkılabilirim",
      "Yavaş başlarım ama bırakmam",
      "Birkaç işe birden başlarım"]),
]

# CSV dosyasının sütun başlıkları
BASLIKLAR = (["tarih"]
             + [f"soru{i}" for i in range(1, 8)]
             + ["tahmin_element", "tahmin_nitelik", "tahmin_burc",
                "gercek_burc", "burc_tuttu", "element_tuttu"])


# ---------------------------------------------------------------------
# 2) GÖRÜNÜM (CSS ile renkler ve animasyonlar)
#    Bu bölüm sadece süs içindir; anketin çalışma mantığını etkilemez.
# ---------------------------------------------------------------------

STIL = """
<style>
/* Arka plan: mor bir gece gökyüzü */
.stApp {
    background: radial-gradient(ellipse at top, #2b1760 0%, #0b0618 65%);
    isolation: isolate;
}
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] {
    background: transparent !important;
}

/* Yanıp sönen yıldızlar (iki katman, farklı hızlarda) */
.stApp::before, .stApp::after {
    content: "";
    position: fixed;
    inset: 0;
    z-index: -1;
    pointer-events: none;
}
.stApp::before {
    background-image:
        radial-gradient(1.5px 1.5px at 25px 35px, #ffffff, transparent),
        radial-gradient(1px 1px at 90px 120px, #e9d5ff, transparent),
        radial-gradient(2px 2px at 160px 60px, #ffffff, transparent),
        radial-gradient(1px 1px at 210px 180px, #ffffff, transparent),
        radial-gradient(1.5px 1.5px at 60px 210px, #f5d0fe, transparent);
    background-size: 240px 240px;
    animation: parilti 3s ease-in-out infinite alternate;
}
.stApp::after {
    background-image:
        radial-gradient(1px 1px at 130px 20px, #ffffff, transparent),
        radial-gradient(1.5px 1.5px at 40px 150px, #ffffff, transparent),
        radial-gradient(1px 1px at 190px 230px, #e9d5ff, transparent),
        radial-gradient(2px 2px at 240px 100px, #fde68a, transparent);
    background-size: 280px 280px;
    animation: parilti 4.5s ease-in-out infinite alternate-reverse;
}
@keyframes parilti { from { opacity: 0.2; } to { opacity: 1; } }

/* Üst kısım: süzülen burç sembolleri ve parlayan başlık */
.banner { text-align: center; padding: 0.5rem 0 1rem; }
.semboller span {
    display: inline-block;
    font-size: 1.5rem;
    margin: 0 0.2rem;
    color: #e9d5ff;
    text-shadow: 0 0 12px #c084fc;
    animation: suzul 3s ease-in-out infinite;
}
@keyframes suzul {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
}
.parlak-baslik {
    font-family: "Playfair Display", serif;
    font-size: 2.6rem;
    font-weight: 700;
    margin: 0.6rem 0 0.2rem;
    background: linear-gradient(90deg, #f0abfc, #c084fc, #fde68a, #c084fc, #f0abfc);
    background-size: 300% auto;
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
    animation: isilti 6s linear infinite;
}
@keyframes isilti { to { background-position: 300% center; } }
.alt-yazi { color: #d8c4f5; margin: 0; }

/* Soruların bulunduğu kart */
[data-testid="stForm"] {
    background: rgba(28, 18, 53, 0.75);
    border: 1px solid rgba(192, 132, 252, 0.45);
    border-radius: 20px;
    box-shadow: 0 0 35px rgba(192, 132, 252, 0.18);
    backdrop-filter: blur(6px);
}
[data-testid="stForm"] [data-testid="stWidgetLabel"] p {
    font-size: 1.05rem;
    font-weight: 600;
}

/* Nabız gibi parlayan gönder düğmesi */
[data-testid="stFormSubmitButton"] button {
    animation: nabiz 2s ease-in-out infinite;
}
@keyframes nabiz {
    0%, 100% { box-shadow: 0 0 12px rgba(192, 132, 252, 0.5); }
    50% { box-shadow: 0 0 30px rgba(240, 171, 252, 0.95); }
}

/* Sonuç kartı */
.sonuc-karti {
    text-align: center;
    padding: 2rem 1.5rem;
    margin: 1rem 0;
    border-radius: 24px;
    background: linear-gradient(135deg, #4c1d95, #7e22ce 55%, #db2777);
    box-shadow: 0 0 45px rgba(192, 132, 252, 0.55);
    animation: belir 0.8s ease-out;
}
@keyframes belir {
    from { opacity: 0; transform: scale(0.85) translateY(20px); }
    to { opacity: 1; transform: none; }
}
.sonuc-karti .ust-yazi { margin: 0; color: #f5edff; opacity: 0.85; }
.sonuc-karti .buyuk-sembol {
    display: inline-block;
    font-size: 5rem;
    line-height: 1.2;
    text-shadow: 0 0 25px #ffffff;
    animation: suzul 3s ease-in-out infinite;
}
.sonuc-karti .burc-adi {
    font-family: "Playfair Display", serif;
    font-size: 2.4rem;
    font-weight: 700;
    color: #ffffff;
    margin: 0.2rem 0;
}
.sonuc-karti .etiket {
    display: inline-block;
    padding: 0.25rem 0.9rem;
    margin: 0.3rem;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.18);
    color: #ffffff;
}
.sonuc-karti .tanim { color: #ffffff; font-size: 1.1rem; margin-top: 0.8rem; }

/* Analiz sayfasındaki kutular */
[data-testid="stMetric"], [data-testid="stExpander"] details {
    background: rgba(28, 18, 53, 0.75);
    border: 1px solid rgba(192, 132, 252, 0.4);
    border-radius: 18px;
}
[data-testid="stMetric"] { padding: 1rem 1.2rem; }

/* Kenar menü */
[data-testid="stSidebar"] {
    background: rgba(15, 9, 32, 0.92);
    border-right: 1px solid rgba(192, 132, 252, 0.25);
}

/* Telefon ekranında başlığı küçült */
@media (max-width: 640px) {
    .parlak-baslik { font-size: 2rem; }
    .semboller span { font-size: 1.1rem; margin: 0 0.1rem; }
}
</style>
"""


def ust_kisim(baslik, alt_yazi):
    """Sayfanın en üstüne süzülen sembolleri ve parlayan başlığı koyar."""
    semboller = ""
    for sira, burc in enumerate(BURCLAR):
        # Her sembol biraz gecikmeli hareket eder, böylece dalga gibi görünür
        semboller += f'<span style="animation-delay: {sira * 0.25}s">{BURC_SEMBOLLERI[burc]}</span>'
    st.html(f"""
    <div class="banner">
        <div class="semboller">{semboller}</div>
        <div class="parlak-baslik">{baslik}</div>
        <p class="alt-yazi">{alt_yazi}</p>
    </div>
    """)


# ---------------------------------------------------------------------
# 3) YARDIMCI FONKSİYONLAR
# ---------------------------------------------------------------------

def en_cok_secilen(liste):
    """Listede en çok tekrar eden değeri döndürür.
    Eşitlik olursa daha önceki soruda seçilen değer kazanır."""
    en_yuksek = max(liste.count(x) for x in liste)
    for x in liste:
        if liste.count(x) == en_yuksek:
            return x


def burcun_elementi(burc):
    """Verilen burcun hangi elemente ait olduğunu tablodan bulur."""
    for (element, nitelik), ad in BURC_TABLOSU.items():
        if ad == burc:
            return element


def yaniti_kaydet(satir):
    """Bir yanıtı CSV dosyasının sonuna ekler.
    Dosya henüz yoksa önce başlık satırını yazar."""
    dosya_var = os.path.exists(DOSYA)
    # utf-8-sig: Excel'in Türkçe karakterleri doğru göstermesi için
    with open(DOSYA, "a", newline="", encoding="utf-8-sig") as f:
        yazici = csv.writer(f)
        if not dosya_var:
            yazici.writerow(BASLIKLAR)
        yazici.writerow(satir)


# ---------------------------------------------------------------------
# 4) ANKET SAYFASI
# ---------------------------------------------------------------------

def anket_sayfasi():
    ust_kisim("Burç Tahmin Anketi",
              "7 soruyu cevapla, yıldızlar senin için konuşsun ✨")

    # st.form: Kullanıcı düğmeye basana kadar cevaplar gönderilmez
    with st.form("anket_formu"):
        element_cevaplari = []
        for soru, secenekler in ELEMENT_SORULARI:
            # index=None: Başlangıçta hiçbir şık seçili olmaz
            element_cevaplari.append(st.radio(soru, secenekler, index=None))

        nitelik_cevaplari = []
        for soru, secenekler in NITELIK_SORULARI:
            nitelik_cevaplari.append(st.radio(soru, secenekler, index=None))

        gercek_burc = st.selectbox("Son olarak: gerçek burcun ne?", BURCLAR,
                                   index=None, placeholder="Burcunu seç")

        gonder = st.form_submit_button("🔮 Burcumu tahmin et", type="primary", width="stretch")

    # Düğmeye basılmadıysa burada dur
    if not gonder:
        return

    # Boş bırakılan soru var mı? (Seçilmeyen soru None olarak gelir)
    if None in element_cevaplari + nitelik_cevaplari + [gercek_burc]:
        st.warning("Lütfen tüm soruları cevapla.")
        return

    # Her cevabın kaçıncı şık olduğunu bulup elemente çeviriyoruz.
    # zip: Her soruyu kendi cevabıyla eşleştirir.
    secilen_elementler = []
    for (soru, secenekler), cevap in zip(ELEMENT_SORULARI, element_cevaplari):
        sira = secenekler.index(cevap)          # 0, 1, 2 veya 3
        secilen_elementler.append(ELEMENTLER[sira])

    secilen_nitelikler = []
    for (soru, secenekler), cevap in zip(NITELIK_SORULARI, nitelik_cevaplari):
        sira = secenekler.index(cevap)          # 0, 1 veya 2
        secilen_nitelikler.append(NITELIKLER[sira])

    # En çok seçilen element ve nitelikten burcu buluyoruz
    element = en_cok_secilen(secilen_elementler)
    nitelik = en_cok_secilen(secilen_nitelikler)
    tahmin = BURC_TABLOSU[(element, nitelik)]

    # Tahmin tuttu mu?
    burc_tuttu = "Evet" if tahmin == gercek_burc else "Hayır"
    element_tuttu = "Evet" if element == burcun_elementi(gercek_burc) else "Hayır"

    # Sonucu süslü bir kartta göster
    st.html(f"""
    <div class="sonuc-karti">
        <p class="ust-yazi">Yıldızlara göre sen bir...</p>
        <div class="buyuk-sembol">{BURC_SEMBOLLERI[tahmin]}</div>
        <div class="burc-adi">{tahmin}</div>
        <span class="etiket">{ELEMENT_EMOJILERI[element]} {element}</span>
        <span class="etiket">✨ {nitelik}</span>
        <p class="tanim">{BURC_TANIMLARI[tahmin]}</p>
    </div>
    """)

    if burc_tuttu == "Evet":
        st.balloons()
        st.success("Bildik! 🎉 Gerçek burcun da " + gercek_burc + ".")
    else:
        st.info(f"Gerçek burcun {BURC_SEMBOLLERI[gercek_burc]} {gercek_burc}. "
                "Bu sefer tutmadı, ama yanıtın analize eklendi.")

    # Yanıtı dosyaya kaydet
    tarih = datetime.now().strftime("%Y-%m-%d %H:%M")
    satir = ([tarih] + element_cevaplari + nitelik_cevaplari
             + [element, nitelik, tahmin, gercek_burc, burc_tuttu, element_tuttu])
    yaniti_kaydet(satir)


# ---------------------------------------------------------------------
# 5) ANALİZ SAYFASI
# ---------------------------------------------------------------------

def analiz_sayfasi():
    ust_kisim("Sonuçlar ve Analiz", "Tahminler ne kadar tuttu? 📊")

    if not os.path.exists(DOSYA):
        st.info("Henüz yanıt yok. Önce anketi doldurun.")
        return

    veri = pd.read_csv(DOSYA, encoding="utf-8-sig")

    # Genel sayılar
    toplam = len(veri)
    burc_orani = (veri["burc_tuttu"] == "Evet").mean() * 100
    element_orani = (veri["element_tuttu"] == "Evet").mean() * 100

    sol, orta, sag = st.columns(3)
    sol.metric("Toplam yanıt", toplam)
    orta.metric("Burç tutma oranı", f"%{burc_orani:.1f}",
                help="Rastgele tahminde beklenen: %8,3 (12'de 1)")
    sag.metric("Element tutma oranı", f"%{element_orani:.1f}",
               help="Rastgele tahminde beklenen: %25 (4'te 1)")

    # Burç dağılımları
    st.subheader("Gerçek burç dağılımı")
    st.bar_chart(veri["gercek_burc"].value_counts(), color="#C084FC")

    st.subheader("Tahmin edilen burç dağılımı")
    st.bar_chart(veri["tahmin_burc"].value_counts(), color="#F0ABFC")

    # Her soruda hangi şık yüzde kaç seçilmiş
    st.subheader("Soru bazında cevap yüzdeleri")
    tum_sorular = ELEMENT_SORULARI + NITELIK_SORULARI
    for i, (soru, secenekler) in enumerate(tum_sorular, start=1):
        with st.expander(soru):
            yuzdeler = veri[f"soru{i}"].value_counts(normalize=True) * 100
            st.bar_chart(yuzdeler, horizontal=True, color="#C084FC")

    # Ham veri ve indirme
    st.subheader("Tüm yanıtlar")
    st.dataframe(veri)
    with open(DOSYA, "rb") as f:
        st.download_button("Yanıtları CSV olarak indir", f, file_name="yanitlar.csv")


# ---------------------------------------------------------------------
# 6) SAYFA SEÇİMİ (programın başladığı yer)
# ---------------------------------------------------------------------

st.set_page_config(page_title="Burç Tahmin Anketi", page_icon="🔮")
st.html(STIL)   # Renkleri ve animasyonları sayfaya ekle

st.sidebar.markdown("## 🔮 Menü")
sayfa = st.sidebar.radio("Sayfa seç", ["Anketi doldur", "Sonuçları gör"])

if sayfa == "Anketi doldur":
    anket_sayfasi()
else:
    analiz_sayfasi()