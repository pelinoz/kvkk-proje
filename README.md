# 🛡️ KVKK & PII Safety Proxy

Büyük Dil Modelleri (LLM) ile yapılan kurumsal ve bireysel etkileşimlerde **6698 sayılı Kişisel Verilerin Korunması Kanunu (KVKK)** kapsamında kişisel verilerin (PII) dış sunuculara sızmasını önleyen, yerel tabanlı hibrit bir güvenlik proxy katmanıdır.

Kullanıcı istemlerindeki hassas veriler dışarı çıkmadan önce yerel olarak maskelenir, gerçek değerler bellek içi kasada (**Vault**) tutulur ve LLM'den dönen maskeli yanıt tekrar çözümlenerek (**De-anonymization**) son kullanıcıya sunulur.

---

## 🏗️ Sistem Mimarisi ve Özellikler

* **Hibrit Maskeleme Motoru (`app/masker.py`):**
  * **Kural Tabanlı Katman (Regex):** Yapısal ve kesin formatlı verileri öncelik sırasına göre yakalar (`IBAN`, `TCKN`, `EMAIL`, `TELEFON`, `DOSYA_NO`).
  * **Yapay Zeka Katmanı (Türkçe BERT NER):** `savasy/bert-base-turkish-ner-cased` modeli ile bağlama dayalı varlıkları (`KISI`, `KURUM`, `LOKASYON`) tespit eder.
* **Gelişmiş Hata Önleme ve İyileştirmeler:**
  * **Kural Çakışması Yönetimi:** Uzun ve spesifik desenlerin (`IBAN`, `TCKN`) `TELEFON` kuralı tarafından parçalanmasını önleyen öncelik sıralaması.
  * **Mevzuat İstisna Listesi (Allowlist):** *"6698 sayılı"*, *"KVKK"*, *"ISO 27001"*, *"BDDK"* gibi yasal terimlerin yanlışlıkla kurum olarak maskelenmesini (False Positive) engeller.
  * **Alt-Kelime (Subword) ve Unvan Düzeltme:** BERT WordPiece (`##`) kırılmalarını filtreler; *"Sayın Prof. Dr."*, *"Av."* gibi zincirleme unvanları ve *"Teknopark"*, *"A.Ş."* gibi kurum eklerini tek etikette birleştirir.
* **Hata Toleranslı LLM Entegrasyonu (`app/main.py`):**
  * **Canlı Mod:** Google Gemini API (`gemini-3.8-flash`) kullanır; yoğunluk (`503`) durumunda otomatik olarak yedek modellere (`gemini-3.8-flash-lite`, `gemini-3.0-flash`) geçer.
  * **Simüle Mod (Çevrimdışı):** İnternet veya API erişimi olmadığında yerel şablon yanıtlarla tüm maskeleme/çözümleme akışını kesintisiz çalıştırır.
* **Etkileşimli Arayüz (`frontend/streamlit_app.py`):**
  * 12 farklı sektörel ve stres test senaryosu, canlı/simüle mod seçici ve Vault görselleştirmesi.

---

## 📂 Proje Dizin Yapısı

```text
kvkk-proje/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI sunucusu ve /mask, /unmask, /proxy-chat uç noktaları
│   ├── masker.py          # Hibrit (Regex + BERT NER) maskeleme ve çözümleme motoru
│   └── schemas.py         # Pydantic veri doğrulama şemaları
├── frontend/
│   └── streamlit_app.py   # Streamlit kullanıcı arayüzü ve 12 test senaryosu
├── benchmark.py           # Precision, Recall, F1-Score ve Latency ölçüm betiği
└── README.md
```

---

## 📥 1. Projeyi İndirme

### Seçenek A: Git ile İndirme (Önerilen)
Terminali açın ve projeyi bilgisayarınıza klonlayıp klasöre girin:
```bash
git clone <repo-linkiniz>
cd kvkk-proje
```

### Seçenek B: ZIP Olarak İndirme
1. GitHub/GitLab sayfanızdaki **Code > Download ZIP** butonuna tıklayın.
2. İnen `.zip` dosyasını bir klasöre çıkarın (`kvkk-proje`).
3. Terminali bu klasörün içinde açın (`cd kvkk-proje`).

---

## ⚙️ 2. Kurulum

### Ön Gereksinimler
* **Python 3.10** veya üzeri
* İnternet bağlantısı (yalnızca ilk kurulumda paketlerin ve Hugging Face Türkçe BERT modelinin indirilmesi için; sonrasında Simüle Mod tamamen çevrimdışı çalışır)
* *(İsteğe bağlı)* Canlı LLM testleri için **Google Gemini API Anahtarı**

### Sanal Ortam Oluşturma ve Paketleri Yükleme

**Windows (PowerShell / CMD):**
```powershell
python -m venv venv
.\venv\Scripts\activate
pip install --upgrade pip
pip install fastapi uvicorn streamlit requests transformers torch google-genai
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn streamlit requests transformers torch google-genai
```

*(Not: `requirements.txt` dosyanız mevcutsa son satır yerine `pip install -r requirements.txt` komutunu kullanabilirsiniz.)*

---

## 🚀 3. Çalıştırma

Sistemi çalıştırmak için **iki ayrı terminal** açın ve her ikisinde de sanal ortamı (`venv`) aktif edin.

**1. Terminal — FastAPI Backend:**
```bash
uvicorn app.main:app --reload
```
*(İlk çalıştırmada `savasy/bert-base-turkish-ner-cased` modeli bir kez indirilecektir. Sunucu `http://127.0.0.1:8000` adresinde başlar.)*

**2. Terminal — Streamlit Frontend:**
```bash
streamlit run frontend/streamlit_app.py
```
*(Arayüz tarayıcıda `http://localhost:8501` adresinde otomatik açılır. Sol menüden **Simüle Mod** ile anahtar girmeden veya **Canlı Gemini API** seçip API anahtarınızı girerek test edebilirsiniz.)*

---


```bash
python benchmark.py
```
