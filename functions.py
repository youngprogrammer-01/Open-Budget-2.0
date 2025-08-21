from PIL import Image
import pytesseract
import re

def normalize_phone(number: str) -> str | None:
    """\
    Telefon raqamni normal ko'rinishga keltiradi.
    Qabul qiladi: 
      - "+99890 123-45-67", 
      - "+998901234567",
      - "901234567" (9 xonali lokal)

    Qaytaradi: 
      - "+998901234567" ko'rinishida agar to'g'ri bo'lsa
      - None agar noto'g'ri bo'lsa
    """
    if not number:
        return None

    raw = number.strip()
    # Faqat raqamlarni qoldiramiz (bo'sh joy, -, (, ) va boshqalar olib tashlanadi)
    digits = re.sub(r"\D", "", raw)

    # +998XXXXXXXXX yoki 9 xonali ko'rinishlarni qo'llab-quvvatlaymiz
    local = None
    if digits.startswith("998") and len(digits) == 12:
        local = digits[3:]
    elif len(digits) == 9:
        local = digits
    else:
        return None

    # Operator kodi tekshiruvi (O'zbekiston mobil operatorlari)
    # 33, 55, 77, 88, 90, 91, 93, 94, 95, 97, 98, 99
    valid_prefixes = {
        "33", "55", "77", "88",
        "90", "91", "93", "94", "95", "97", "98", "99",
    }

    if len(local) != 9 or not local.isdigit():
        return None

    if local[:2] not in valid_prefixes:
        return None

    # Bir xil raqamdan iborat ketma-ketlikni rad etamiz (masalan, 999999999)
    if all(ch == local[0] for ch in local):
        return None

    return "+998" + local


def check_phone(number: str) -> bool:
    """Telefon raqam to'g'ri yoki yo'qligini tekshiradi.

    Qoidalar:
    - +998 bilan 9 ta raqam yoki faqat 9 xonali lokal (mobil) raqam qabul qilinadi
    - Bo'sh joylar, chiziqchalar va qavslar e'tiborga olinmaydi
    - Operator kodi quyidagilardan biri bo'lishi shart: 33, 55, 77, 88, 90, 91, 93, 94, 95, 97, 98, 99
    """
    return normalize_phone(number) is not None

#########################################################################

def check_voices(image_path: str = "natija.png") -> bool:
    """
    Ekran suratidan (natija sahifasi) OCR qilib, ovoz holatini aniqlaydi.
    True -> "Ovoz муваффақиятли берилди" matni topildi (ovoz qabul qilindi)
    False -> aks holda
    """
    try:
        # Kerak bo'lsa tizimdagi tesseract yo'lini sozlang (agar mavjud bo'lmasa, tashlab yuboriladi)
        try:
            if not pytesseract.pytesseract.tesseract_cmd:
                pass
        except Exception:
            pass

        img = Image.open(image_path)
        text = pytesseract.image_to_string(img, lang="uzb+eng")
        print("[OCR]", text)
        success_phrase = "Ovoz муваффақиятли берилди"
        return success_phrase in text
    except Exception as e:
        print("[OCR error]", e)
        return False