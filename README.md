⚙️ Kurulum
Ön Gereksinimler
Python 3.10 veya üzeri

İnternet bağlantısı (yalnızca ilk kurulumda paketlerin ve Hugging Face Türkçe BERT modelinin indirilmesi için; sonrasında Simüle Mod tamamen çevrimdışı çalışır)

(İsteğe bağlı) Canlı LLM testleri için Google Gemini API Anahtarı

1. Projeyi İndirin / Klasöre Girin
Bash
git clone <repo-linkiniz>
cd kvkk-proje
2. Sanal Ortam (Virtual Environment) Oluşturun ve Paketleri Yükleyin
Windows (PowerShell / CMD):

PowerShell
python -m venv venv
.\venv\Scripts\activate
pip install --upgrade pip
pip install fastapi uvicorn streamlit requests transformers torch google-genai
macOS / Linux:

Bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn streamlit requests transformers torch google-genai
(Not: requirements.txt dosyanız mevcutsa son satır yerine pip install -r requirements.txt komutunu kullanabilirsiniz.)

🚀 Çalıştırma
Sistemi çalıştırmak için iki ayrı terminal açın ve her ikisinde de sanal ortamı (venv) aktif edin.

1. Terminal — FastAPI Backend:

Bash
uvicorn app.main:app --reload
(İlk çalıştırmada savasy/bert-base-turkish-ner-cased modeli bir kez indirilecektir. Sunucu http://127.0.0.1:8000 adresinde başlar.)

2. Terminal — Streamlit Frontend:

Bash
streamlit run frontend/streamlit_app.py
(Arayüz tarayıcıda http://localhost:8501 adresinde otomatik açılır. Sol menüden Simüle Mod ile anahtar girmeden veya Canlı Gemini API seçip API anahtarınızı girerek test edebilirsiniz.)
