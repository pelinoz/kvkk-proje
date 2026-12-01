import re
from typing import Dict, Tuple
from transformers import pipeline


class PIIMasker:
    def __init__(self):
        # Türkçe BERT NER modelini uygulama başlarken bir kez yükle
        self.ner_pipeline = pipeline(
            "ner",
            model="savasy/bert-base-turkish-ner-cased",
            aggregation_strategy="simple",
        )

        # Öncelik sırasına göre Regex kuralları
        self.regex_kurallari = {
            "IBAN": r"\bTR[0-9]{2}(?:[ ]?[0-9A-Z]{4}){5}[ ]?[0-9A-Z]{2}\b",
            "TCKN": r"\b[1-9][0-9]{10}\b",
            "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
            "TELEFON": r"(?<!\d)(?:\+?90[-. ]?|0)[5][0-9]{2}[-. ]?[0-9]{3}[-. ]?[0-9]{2}[-. ]?[0-9]{2}(?!\d)",
            "DOSYA_NO": r"\b(?:19|20)\d{2}/\d{1,6}\s*(?:E\.|K\.|Esas|Karar)\b",
        }

        # Yanlış Pozitif (False Positive) önlemek için maskelenmeyecek terimler (Allowlist)
        self.istisna_kelimeler = {
            "sayılı",
            "kanunu",
            "yönetmeliği",
            "kişisel verilerin korunması",
            "kvkk",
            "gdpr",
            "iso 27001",
            "bddk",
        }

    def _istisna_mi(self, metin_parcasi: str) -> bool:
        temiz = metin_parcasi.lower().strip()
        return any(istisna in temiz for istisna in self.istisna_kelimeler)

    def _unvan_genislet(self, metin: str, baslangic: int) -> int:
        """'Sayın Prof. Dr.' gibi zincirleme unvanları ve ön adları <KISI_x> içine dahil eder."""
        onceki_metin = metin[:baslangic]
        eslesme = re.search(
            r"((?:(?:Prof\.|Doç\.|Uzm\.|Op\.|Dr\.|Av\.|Stj\.|Sayın)\s+)+(?:[A-ZÇĞİÖŞÜ][a-zçğıöşü]+\s+){0,2})$",
            onceki_metin,
        )
        if eslesme:
            return baslangic - len(eslesme.group(1))
        return baslangic

    def _kurum_sonunu_genislet(self, metin: str, bitis: int) -> int:
        """Kurum adının hemen sağında kalan 'Teknopark, Teknokent, A.Ş., Ltd. Şti.' gibi devam kelimelerini dahil eder."""
        sonraki_metin = metin[bitis:]
        eslesme = re.match(
            r"^(\s+(?:Teknopark|Teknokent|Üniversitesi|Hastanesi|Bankası|Holding|Vakfı|Enstitüsü|A\.Ş\.|Ltd\.\s*Şti\.))",
            sonraki_metin,
        )
        if eslesme:
            return bitis + len(eslesme.group(1))
        return bitis

    def mask(self, metin: str) -> Tuple[str, Dict[str, str]]:
        vault: Dict[str, str] = {}
        maskeli_metin = metin

        # 1. Regex Tabanlı Maskeleme
        for etiket_adi, kalip in self.regex_kurallari.items():
            eslesmeler = list(re.finditer(kalip, maskeli_metin))
            sayac = 1
            for eslesme in eslesmeler:
                orijinal_deger = eslesme.group()
                etiket = f"<{etiket_adi}_{sayac}>"
                vault[etiket] = orijinal_deger
                maskeli_metin = maskeli_metin.replace(orijinal_deger, etiket, 1)
                sayac += 1

        # 2. BERT NER Tabanlı Maskeleme
        sonuclar = self.ner_pipeline(maskeli_metin)
        etiket_haritasi = {"PER": "KISI", "ORG": "KURUM", "LOC": "LOKASYON"}
        sayaclar = {"KISI": 1, "KURUM": 1, "LOKASYON": 1}

        islenecek_varliklar = []
        for ent in sonuclar:
            grup = ent["entity_group"]
            kelime = ent["word"]

            # BERT WordPiece (##) kelime ortası kırılmalarını engelle
            if kelime.startswith("##") or self._istisna_mi(kelime):
                continue

            if grup in etiket_haritasi:
                tur = etiket_haritasi[grup]
                baslangic = ent["start"]
                bitis = ent["end"]

                # Kişi isimlerinde zincirleme unvan + ön ad sızıntısını önle
                if tur == "KISI":
                    yeni_baslangic = self._unvan_genislet(maskeli_metin, baslangic)
                    if yeni_baslangic != baslangic:
                        baslangic = yeni_baslangic
                        kelime = maskeli_metin[baslangic:bitis]

                # Kurum isimlerinde sağda kalan tamamlama kelimelerini (Teknopark vb.) birleştir
                if tur == "KURUM":
                    yeni_bitis = self._kurum_sonunu_genislet(maskeli_metin, bitis)
                    if yeni_bitis != bitis:
                        bitis = yeni_bitis
                        kelime = maskeli_metin[baslangic:bitis]

                etiket = f"<{tur}_{sayaclar[tur]}>"
                sayaclar[tur] += 1
                islenecek_varliklar.append((baslangic, bitis, etiket, kelime))

        for baslangic, bitis, etiket, orijinal_deger in reversed(islenecek_varliklar):
            vault[etiket] = orijinal_deger
            maskeli_metin = maskeli_metin[:baslangic] + etiket + maskeli_metin[bitis:]

        return maskeli_metin, vault

    def unmask(self, maskeli_yanit: str, vault: Dict[str, str]) -> str:
        cozulmus_metin = maskeli_yanit
        for etiket, orijinal_deger in vault.items():
            cozulmus_metin = cozulmus_metin.replace(etiket, orijinal_deger)
        return cozulmus_metin
