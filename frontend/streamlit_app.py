import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="KVKK & PII Safety Proxy", page_icon="🛡️", layout="wide")

# --- 12 FARKLI TEST VE STRES SENARYOSU ---
ORNEK_SENARYOLAR = {
    "1. Bankacılık & Kredi Talebi": (
        "Müşterimiz Ahmet Yılmaz (TC: 12345678901, Tel: 05321234567) için İstanbul Kadıköy "
        "şubemizdeki Marmara Teknoloji hesabına ait kredi limit artış onay mektubu taslağı yazar mısın?"
    ),
    "2. IBAN & Finansal Transfer": (
        "Tedavi ödemesi kapsamında Canan Arslan adına kayıtlı TR330006100519786457841326 "
        "IBAN numarasına 45.000 TL aktarılması için muhasebe departmanına talimat metni oluştur."
    ),
    "3. Çoklu Kişi & İK Sözleşme": (
        "İK departmanından Zeynep Kaya (zeynep.kaya@ornek.com.tr) ve Mehmet Demir (TC: 98765432109), "
        "Ankara Çankaya ofisindeki yeni iş sözleşmesi evraklarını tamamladı. Özet bilgi notu hazırla."
    ),
    "4. Müşteri Şikayeti & E-Ticaret": (
        "05559876543 numaralı telefondan ulaşan Burak Öztürk (burak.ozturk@mail.com), "
        "İzmir Bornova adresine teslim edilmesi gereken kargosunun geciktiğini bildirdi. Özür yanıtı yaz."
    ),
    "5. Kurumsal Denetim & Log Özeti": (
        "Denetçi Selin Yıldız tarafından yapılan incelemede, Anadolu Finans A.Ş. sistemlerinde "
        "11223344556 kimlik numaralı kullanıcının yetki talebi incelenmiştir. Denetim bulgusunu özetle."
    ),
    "6. Temiz Metin (Mevzuat Kontrolü)": (
        "6698 sayılı Kişisel Verilerin Korunması Kanunu kapsamında açık rıza ve aydınlatma metni "
        "yükümlülükleri nelerdir? Kurumsal bilgi güvenliği açısından maddeler halinde açıklar mısın?"
    ),
    "7. Türkçe Ekler & Kesme İşaretleri": (
        "Avukat Elif Korkmaz'ın hazırladığı dilekçede, Müvekkil Hakan Şahin'e ait 44556677889 numaralı "
        "kaydın Bursa Nilüfer'deki Merkez Bankası şubesine iletildiği belirtiliyor. Özetler misin?"
    ),
    "8. Boşluklu IBAN & Sabit Hat": (
        "Ödemenin TR12 0006 2000 1234 5678 9012 34 hesabına yapılması ve dekontun "
        "+90 533 444 55 66 numarasına iletilmesi konusunda Mustafa Aydın bilgilendirildi."
    ),
    "9. Sağlık & Özel Nitelikli Veri": (
        "Hasta Deniz Aksoy (TC: 33445566778) için Uzm. Dr. Kerem Yılmazer tarafından Acıbadem "
        "Hastanesi kardiyoloji bölümünde düzenlenen epikriz raporunu hasta yakınına özetle."
    ),
    "10. Hukuk & Dava Dosyası": (
        "İstanbul 4. Asliye Ticaret Mahkemesi'nin 2026/412 E. sayılı dosyasında davalı "
        "Kuzey Lojistik Ltd. Şti. vekili Av. Serkan Tunç'un savunma dilekçesini maddeler halinde özetle."
    ),
    "11. Küçük Harfli İsim Yazımı": (
        "müşterimiz emre karaca (tc: 55667788990, tel: 05421112233) antalya muratpaşa "
        "adresindeki aboneliğini iptal etmek istediğini belirtti. iptal teyit mesajı yaz."
    ),
    "12. Sayısal Çeldiriciler (False Positive Testi)": (
        "22.11.2026 tarihinde oluşturulan 998877665 numaralı sipariş için toplam 125.500 TL "
        "tutarında fatura kesilmiştir. Kargo kodu 00123456789 olarak güncellenmiştir. Bilgi notu yaz."
    ),
}

# --- YAN MENÜ (SIDEBAR) ---
with st.sidebar:
    st.header("⚙️ Proxy Ayarları")

    secilen_mod = st.radio(
        "LLM Çalışma Modu:",
        options=["Simüle Mod (Sunum / Çevrimdışı)", "Canlı Gemini API"],
        index=0,
        help="İnternet kesintisi veya API yoğunluğu durumunda Simüle Mod kesintisiz çalışır.",
    )

    api_key = ""
    if secilen_mod == "Canlı Gemini API":
        api_key = st.text_input(
            "Google Gemini API Anahtarı:", type="password", placeholder="AIzaSy..."
        )
        st.caption(
            "Canlı API yanıt vermezse sistem otomatik olarak Simüle Mod yedeğine geçer."
        )
    else:
        st.success(
            "Çevrimdışı demo aktif. API anahtarı veya internet bağlantısı gerekmez."
        )

    st.divider()
    st.subheader("📋 Test & Stres Senaryoları")
    st.caption("12 farklı senaryodan birini seçip yükleyin:")

    secilen_senaryo_adi = st.selectbox(
        "Senaryo Seçimi:",
        options=list(ORNEK_SENARYOLAR.keys()),
        label_visibility="collapsed",
    )

    if st.button("📥 Seçili Senaryoyu Yükle", use_container_width=True):
        st.session_state["metin_kutusu"] = ORNEK_SENARYOLAR[secilen_senaryo_adi]
        st.session_state.pop("proxy_sonuc", None)

# --- ANA EKRAN ---
st.title("🛡️ LLM Güvenlik Proxy: KVKK & PII Maskeleme")
st.markdown(
    "Kullanıcı istemleri **Regex + Türkçe BERT NER** ile yerel olarak maskelenir, "
    "anonimleştirilmiş metin LLM katmanına iletilir ve dönen yanıt tekrar çözümlenir."
)
st.divider()

if "metin_kutusu" not in st.session_state:
    st.session_state["metin_kutusu"] = ORNEK_SENARYOLAR["1. Bankacılık & Kredi Talebi"]

kullanici_metni = st.text_area(
    "1. İstemci Girdisi (Hassas Veri İçeren Prompt):", key="metin_kutusu", height=130
)

if st.button(
    "🚀 Güvenli Proxy Üzerinden Gönder", type="primary", use_container_width=True
):
    mod_kodu = "live" if secilen_mod == "Canlı Gemini API" else "simulated"

    if mod_kodu == "live" and not api_key.strip():
        st.warning(
            "Canlı mod için lütfen sol menüden Google Gemini API anahtarınızı girin veya Simüle Modu seçin."
        )
    elif not kullanici_metni.strip():
        st.warning("Lütfen bir metin girin.")
    else:
        with st.spinner("Veriler yerel motorla maskeleniyor ve işleniyor..."):
            try:
                yanit = requests.post(
                    f"{API_URL}/proxy-chat",
                    json={
                        "text": kullanici_metni,
                        "mode": mod_kodu,
                        "api_key": api_key,
                    },
                )
                if yanit.status_code == 200:
                    st.session_state["proxy_sonuc"] = yanit.json()
                else:
                    st.error(f"Hata ({yanit.status_code}): {yanit.text}")
            except requests.exceptions.ConnectionError:
                st.error(
                    "FastAPI sunucusuna bağlanılamadı! Uvicorn terminalinin açık olduğundan emin olun."
                )

# --- SONUÇLARIN GÖRSELLEŞTİRİLMESİ ---
if "proxy_sonuc" in st.session_state:
    sonuc = st.session_state["proxy_sonuc"]
    st.divider()
    st.caption(f"⚙️ **Çalışan Katman:** `{sonuc['used_mode']}`")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("2. Dışarı Çıkan Maskeli İstem")
        st.info("LLM katmanının gördüğü tek metin budur:")
        st.code(sonuc["masked_prompt"], language="text")

        with st.expander("🔑 Yerel Vault (Dışarı Çıkmayan Veriler)", expanded=True):
            if sonuc["vault"]:
                st.json(sonuc["vault"])
            else:
                st.write("Metinde kişisel veri tespit edilmedi; Vault boş.")

    with col2:
        st.subheader("3. LLM'den Dönen Ham Yanıt")
        st.warning("Model yanıtı maskeli etiketlerle üretti:")
        st.code(sonuc["llm_raw_response"], language="text")

    st.divider()
    st.subheader("4. Son Kullanıcıya Sunulan Nihai Yanıt (De-anonymization)")
    st.success("Vault kullanılarak tüm kişisel veriler yerinde geri yüklendi:")
    st.markdown(sonuc["final_unmasked_response"])
