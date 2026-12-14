"""Rule-based transfer slots. Keep the original extractor frozen for comparison."""
import re

from baseline_entities import DIGITS, FIELDS, NUMBER, PHONE, UNITS, WORDS
from decimal import Decimal

WHEN = re.compile(
    r"\b(?:بعد بكرة|بكرة|بكره|غدا|غدًا|النهارده|اليوم|الآن|الان|دلوقتي|"
    r"bokra|tomorrow|today|now|delwa2ty)\b|\b\d{1,2}/\d{1,2}(?:/\d{4})?\b", re.I
)
# Consume longer expressions before looking for their constituent numbers.
AMOUNTS = {
    "2500": r"[أا]لفين\s+و\s*(?:نص|نصف|خمسمائة)|alfein w nos",
    "200": r"مئتي|مائتي|ميتين|meteen",
    **WORDS,
}
PAYEE = re.compile(
    r"(?:^|\s)(?:إلى\s+|الى\s+|لحساب\s+|للـ?\s*account\s+بتاع\s+|"
    r"(?:li|le|to)\s+(?:7esab\s+)?|لـ?(?!و\b|ي\b)\s*)", re.I
)
RECEIVER = re.compile(
    r"(?:^|\s)(?:عايز|عايزة|عاوز|عاوزه|3ayez|3ayza|أود أن يتلقى|أريد أن يستلم)\s+"
    r"(.+?)(?=\s+(?:يستلم|تستلم|yestelem|testelem|مبلغ|بقيمة|\d))", re.I
)
RELATION = re.compile(
    r"^(?:صاحبتي|صاحبي|صديقي|صديقتي|زميلتي|زميلي|[اأ]بويا|[أا]خويا|[أا]ختي|"
    r"[اأ]مي|[اأ]بي|[اإ]بني|بنتي|مراتي|جوزي|ماما|بابا|mama|baba|sa7by|sa7bty)\b\s*", re.I
)
STOP = re.compile(
    r"\s+(?:ب?مبلغ|بقيمة|be|please|لو سمحت|on|على|علي رقم|رقم|حوالي|"
    r"\d+[\d,.]*k?|[أا]لفين|خمسمية|alfein|5omsomeya)\b", re.I
)


def amount(text):
    """Normalize one unambiguous amount after any explicit correction."""
    text = re.split(r"\b(?:قصدي|بل|asdy|actually)\b", text, flags=re.I)[-1]
    values = []
    for value, pattern in AMOUNTS.items():
        text, count = re.subn(rf"\b(?:{pattern})\b", " ", text, flags=re.I)
        values.extend([value] * count)
    for units, fraction, suffix in NUMBER.findall(text):
        value = Decimal(units.replace(",", "") + "." + (fraction or "0"))
        if suffix:
            value *= 1000
        values.append(format(value.normalize(), "f"))
    return values[0] if len(values) == 1 else ""


def recipient(text):
    """Handle a receiving subject or a directional phrase, then trim the role."""
    if re.search(r"\b(?:أو|او|or)\b", text, re.I):
        return ""
    subject = RECEIVER.search(text)
    if subject:
        candidate = subject[1]
    else:
        marker = PAYEE.search(text)
        if not marker:
            return ""
        candidate = STOP.split(text[marker.end():], maxsplit=1)[0]
    name = RELATION.sub("", candidate.strip(" .؟?!،,"))
    if re.search(r"\b(?:صاحب الرقم|رقم|المحفظة|بقيمة|بمبلغ|مبلغ|be|sa7eb el ra2m)\b", name, re.I):
        return ""
    if not 1 <= len(name.split()) <= 3 or not all(w.isalpha() for w in name.split()):
        return ""
    return name


def extract(text, intent):
    slots = dict.fromkeys(FIELDS, "")
    if intent != "transfer":
        return slots
    clean = text.translate(DIGITS)
    # Prevent date fragments and mobile numbers from being counted as money.
    for field, pattern in (("date", WHEN), ("phone", PHONE)):
        matches = pattern.findall(clean)
        if len(matches) == 1:
            slots[field] = matches[0]
        clean = pattern.sub(" ", clean)
    units = [code for code, pattern in UNITS.items() if re.search(pattern, clean, re.I)]
    if len(units) == 1:
        slots["currency"] = units[0]
    slots["amount"] = amount(clean)
    slots["beneficiary"] = recipient(clean)
    return slots
