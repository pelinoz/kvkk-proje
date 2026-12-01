from fastapi import FastAPI, HTTPException
from google import genai
from google.genai import types
from app.schemas import (
    MaskRequest,
    MaskResponse,
    UnmaskRequest,
    UnmaskResponse,
    ProxyChatRequest,
    ProxyChatResponse,
)
from app.masker import PIIMasker

app = FastAPI(
    title="KVKK & PII Safety Proxy API",
    description="LLM sistemleri için Türkçe Kişisel Veri Maskeleme ve Çözümleme Katmanı",
    version="1.2.0",
)

masker = PIIMasker()


def simule_llm_yaniti_uret(masked_prompt: str, vault: dict) -> str:
    """Çevrimdışı sunumlar için etiketleri koruyan gerçekçi kurumsal yanıt şablonu."""
    etiketler = ", ".join(vault.keys()) if vault else "hassas veri bulunamadı"
    return (
        f"Talebiniz güvenli proxy katmanı üzerinden alınmıştır.\n\n"
        f'**İncelenen Maskeli İstem:** "{masked_prompt}"\n\n'
        f"**Değerlendirme Özeti:** İlgili kayıtlar ({etiketler}) KVKK veri minimizasyonu "
        f"ve bilgi güvenliği politikaları çerçevesinde doğrulanmış olup talep edilen "
        f"işlem onaya sunulmuştur."
    )


@app.get("/")
def health_check():
    return {"durum": "aktif", "servis": "KVKK PII Safety Proxy"}


@app.post("/mask", response_model=MaskResponse)
def mask_endpoint(request: MaskRequest):
    try:
        masked_text, vault = masker.mask(request.text)
        return MaskResponse(masked_text=masked_text, vault=vault)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/unmask", response_model=UnmaskResponse)
def unmask_endpoint(request: UnmaskRequest):
    try:
        unmasked_text = masker.unmask(request.masked_text, request.vault)
        return UnmaskResponse(unmasked_text=unmasked_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/proxy-chat", response_model=ProxyChatResponse)
def proxy_chat_endpoint(request: ProxyChatRequest):
    try:
        # 1. Ham metni yerel olarak maskele (Her iki modda da tamamen yerel çalışır)
        masked_prompt, vault = masker.mask(request.text)

        llm_raw_response = ""
        used_mode = "Simüle Mod (Çevrimdışı)"

        # 2. Mod seçimine göre LLM yanıtını al
        if request.mode == "live" and request.api_key:
            client = genai.Client(api_key=request.api_key)
            sistem_talimati = (
                "Sen kurumsal bir asistansın. Sana gelen metindeki <KISI_1>, <TCKN_1>, "
                "<TELEFON_1>, <KURUM_1>, <LOKASYON_1> gibi köşeli parantez içindeki maskeli "
                "etiketleri kesinlikle değiştirme, silme veya tahmin etmeye çalışma. "
                "Yanıtında bu etiketleri aynen kullanarak Türkçe ve profesyonel bir cevap ver."
            )

            aday_modeller = [
                "gemini-3.8-flash",
                "gemini-3.8-flash-lite",
                "gemini-3.0-flash",
            ]
            basarili = False

            for model_adi in aday_modeller:
                try:
                    response = client.models.generate_content(
                        model=model_adi,
                        contents=masked_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=sistem_talimati, temperature=0.3
                        ),
                    )
                    llm_raw_response = response.text
                    used_mode = f"Canlı API ({model_adi})"
                    basarili = True
                    break
                except Exception:
                    continue

            # Canlı API yoğun veya internet kesikse otomatik Simüle Moda düş
            if not basarili:
                llm_raw_response = simule_llm_yaniti_uret(masked_prompt, vault)
                used_mode = "Otomatik Yedek: Simüle Mod (API Yoğun/Erişilemedi)"
        else:
            llm_raw_response = simule_llm_yaniti_uret(masked_prompt, vault)

        # 3. Yanıttaki etiketleri orijinal verilerle çöz
        final_unmasked_response = masker.unmask(llm_raw_response, vault)

        return ProxyChatResponse(
            masked_prompt=masked_prompt,
            vault=vault,
            llm_raw_response=llm_raw_response,
            final_unmasked_response=final_unmasked_response,
            used_mode=used_mode,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
