"""Extract five fields for a proposed transfer. No actions are executed."""
import re
from decimal import Decimal

FIELDS = ("amount", "currency", "beneficiary", "phone", "date")
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٬٫", "0123456789,.")
PHONE = re.compile(r"(?<!\d)01[0125][\dXx]{8}(?!\w)")
DATE = re.compile(r"\b(?:بعد بكرة|بكرة|بكره|غدا|غدًا|النهارده|اليوم|bokra|tomorrow|today)\b|\b\d{1,2}/\d{1,2}(?:/\d{4})?\b", re.I)
UNITS = {
    "EGP": r"\b(?:جنيه|جني|جنيهات|ج|egp|pounds?|geneh)\b",
    "USD": r"\b(?:usd|dollars?|دولار)\b",
    "EUR": r"\b(?:eur|euros?|يورو)\b",
}
WORDS = {
    "4000": r"أربعة آلاف|اربعة الاف|arba3 talaf",
    "2000": r"ألفي|ألفين|الفين|alfein",
    "1500": r"ألف ونص|الف ونص|alf w nos",
    "500": r"خمسمائة|خمسمية|نص ألف|نص الف|5omsomeya|nos alf",
    "1000": r"ألف|الف|alf",
}
NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(k)?(?!\w)", re.I)
MARKER = re.compile(r"\s(?:للحساب\s+|لحساب\s+|لـ?\s*|إلى\s+|الى\s+|to\s+|(?:li|le)\s+(?:7esab\s+)?)", re.I)
STOP = re.compile(r"\s+(?:ب?مبلغ|بقيمة|be|please|لو سمحت|دلوقتي|\d+[\d,.]*k?)\b", re.I)


def money(text):
    """Select the corrected amount if explicit. Abstain on competing values."""
    text = re.split(r"\b(?:قصدي|بل|asdy|actually)\b", text, flags=re.I)[-1]
    values = []
    for value, pattern in WORDS.items():
        text, count = re.subn(rf"\b(?:{pattern})\b", " ", text, flags=re.I)
        values.extend([value] * count)
    for integer, fraction, suffix in NUMBER.findall(text):
        number = Decimal(integer.replace(",", "") + "." + (fraction or "0"))
        if suffix:
            number *= 1000
        values.append(format(number.normalize(), "f"))
    return values[0] if len(values) == 1 else ""


def recipient(text):
    """Find the payee after a directional marker and stop before time or amount."""
    # A destination number on its own has no named payee.
    if re.search(r"\b(?:يستلم|يتلقى|yestelem)\b", text, re.I):
        return ""
    markers = list(MARKER.finditer(text))
    if not markers:
        return ""
    tail = text[markers[-1].end():]
    name = STOP.split(tail)[0].strip(" .؟?!،")
    if name in {"بقيمة", "be", "مبلغ", "بمبلغ"}:
        return ""
    if re.search(r"\b(?:أو|او|or|رقم|المحفظة|ماما|أخويا)\b", name, re.I):
        return ""
    if not 1 <= len(name.split()) <= 3 or not all(w.isalpha() for w in name.split()):
        return ""
    return name


def extract(text, intent):
    fields = dict.fromkeys(FIELDS, "")
    if intent != "transfer":
        return fields
    clean = text.translate(DIGITS)
    # Remove dates and phones first so their digits cannot become amounts.
    for key, pattern in (("date", DATE), ("phone", PHONE)):
        matches = pattern.findall(clean)
        if len(matches) == 1:
            fields[key] = matches[0]
        clean = pattern.sub(" ", clean)
    currencies = [unit for unit, pattern in UNITS.items() if re.search(pattern, clean, re.I)]
    if len(currencies) == 1:
        fields["currency"] = currencies[0]
    fields["amount"] = money(clean)
    fields["beneficiary"] = recipient(clean)
    return fields
