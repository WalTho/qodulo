"""Construction, validation et analyse des chaînes encodées dans les QR codes.

Chaque ``build_*`` renvoie :
  - ``""`` si les champs obligatoires sont vides (état « rien à encoder »),
  - la chaîne à encoder si les données sont valides,
  - lève ``QrInputError`` (message en français) si les données sont renseignées
    mais invalides.
"""
import re
from datetime import datetime
from urllib.parse import quote, unquote, parse_qs


class QrInputError(ValueError):
    """Saisie invalide : le message est destiné à l'utilisateur."""


QR_TYPES = {
    "url":   "URL / Texte",
    "tel":   "Téléphone",
    "sms":   "SMS",
    "email": "Email",
    "vcard": "vCard (Contact)",
    "wifi":  "WiFi",
    "gps":   "Coordonnées GPS",
    "event": "Événement (iCal)",
}


def detect_type(qr_string: str) -> str:
    s = (qr_string or "").lstrip()
    up = s.upper()
    if up.startswith("BEGIN:VCARD"):
        return "vcard"
    if up.startswith("WIFI:"):
        return "wifi"
    if up.startswith("GEO:"):
        return "gps"
    if up.startswith("BEGIN:VEVENT") or up.startswith("BEGIN:VCALENDAR"):
        return "event"
    if up.startswith("MAILTO:"):
        return "email"
    if up.startswith("SMS:") or up.startswith("SMSTO:"):
        return "sms"
    if up.startswith("TEL:"):
        return "tel"
    return "url"


# ── Échappements ─────────────────────────────────────────────────────────────

def _esc_text(value: str) -> str:
    """Échappement iCalendar / vCard (RFC 5545 / 6350)."""
    return (value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
                 .replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n"))


def _unesc_text(value: str) -> str:
    out, i = [], 0
    while i < len(value):
        c = value[i]
        if c == "\\" and i + 1 < len(value):
            nxt = value[i + 1]
            out.append("\n" if nxt in "nN" else nxt)
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _split_unescaped(value: str, sep: str) -> list[str]:
    """Découpe sur ``sep`` en ignorant les séparateurs précédés d'un antislash."""
    parts, cur, i = [], [], 0
    while i < len(value):
        c = value[i]
        if c == "\\" and i + 1 < len(value):
            cur.append(value[i:i + 2])
            i += 2
        elif c == sep:
            parts.append("".join(cur))
            cur = []
            i += 1
        else:
            cur.append(c)
            i += 1
    parts.append("".join(cur))
    return parts


def _esc_wifi(value: str) -> str:
    return re.sub(r'([\\;,:"])', r"\\\1", value)


def _clean_phone(raw: str) -> str:
    """Retire espaces, points, tirets, parenthèses ; refuse le reste."""
    raw = raw.strip()
    if raw.lower().startswith("tel:"):
        raw = raw[4:]
    if re.search(r"[^\d+\s().\-]", raw):
        raise QrInputError("Numéro invalide : seuls les chiffres, +, espaces, points, "
                           "tirets et parenthèses sont acceptés.")
    cleaned = re.sub(r"[\s().\-]", "", raw)
    if cleaned.count("+") > 1 or ("+" in cleaned and not cleaned.startswith("+")):
        raise QrInputError("Numéro invalide : le « + » doit être au début.")
    if len(re.sub(r"\D", "", cleaned)) < 3:
        raise QrInputError("Numéro trop court.")
    return cleaned


# ── Constructeurs ────────────────────────────────────────────────────────────

def build_url(data: dict) -> str:
    return data.get("text", "").strip()


def build_tel(data: dict) -> str:
    number = data.get("phone", "").strip()
    if not number:
        return ""
    return f"tel:{_clean_phone(number)}"


def build_sms(data: dict) -> str:
    number = data.get("number", "").strip()
    if not number:
        return ""
    number = _clean_phone(number)
    message = data.get("message", "").strip()
    if message:
        return f"sms:{number}?body={quote(message, safe='')}"
    return f"sms:{number}"


_EMAIL_RE = re.compile(r"^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]{2,}$")


def build_email(data: dict) -> str:
    addr = data.get("addr", "").strip()
    if not addr:
        return ""
    if not _EMAIL_RE.match(addr):
        raise QrInputError("Adresse email invalide (attendu : nom@domaine.fr).")
    params = []
    if data.get("subject", "").strip():
        params.append("subject=" + quote(data["subject"].strip(), safe=""))
    if data.get("body", "").strip():
        params.append("body=" + quote(data["body"].strip(), safe=""))
    return f"mailto:{addr}" + ("?" + "&".join(params) if params else "")


def build_vcard(data: dict) -> str:
    g = lambda k: data.get(k, "").strip()
    first, last = g("firstName"), g("lastName")
    if not first and not last:
        return ""
    if g("email") and not _EMAIL_RE.match(g("email")):
        raise QrInputError("Adresse email invalide dans la fiche contact.")
    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{_esc_text(last)};{_esc_text(first)};;;",
        f"FN:{_esc_text(' '.join(filter(None, [first, last])))}",
    ]
    if g("company"):
        lines.append(f"ORG:{_esc_text(g('company'))}")
    if g("title"):
        lines.append(f"TITLE:{_esc_text(g('title'))}")
    if g("phone"):
        lines.append(f"TEL;TYPE=CELL:{_esc_text(g('phone'))}")
    if g("email"):
        lines.append(f"EMAIL:{g('email')}")
    if g("website"):
        lines.append(f"URL:{g('website')}")
    adr = [g("street"), g("city"), g("state"), g("postalCode"), g("country")]
    if any(adr):
        lines.append("ADR:;;" + ";".join(_esc_text(a) for a in adr))
    lines.append("END:VCARD")
    return "\r\n".join(lines)


def build_wifi(data: dict) -> str:
    ssid = data.get("ssid", "")
    if not ssid.strip():
        return ""
    enc = data.get("encryption", "WPA")
    pwd = data.get("password", "")
    if enc == "nopass":
        return f"WIFI:T:nopass;S:{_esc_wifi(ssid)};;"
    if not pwd:
        raise QrInputError("Mot de passe requis (ou choisissez « nopass » pour un réseau ouvert).")
    if enc == "WPA" and not 8 <= len(pwd) <= 63:
        raise QrInputError("Un mot de passe WPA doit contenir entre 8 et 63 caractères.")
    return f"WIFI:T:{enc};S:{_esc_wifi(ssid)};P:{_esc_wifi(pwd)};;"


def _coord(raw: str, name: str, limit: float) -> str:
    raw = raw.strip().replace(",", ".")
    try:
        val = float(raw)
    except ValueError:
        raise QrInputError(f"{name} invalide : « {raw} » n'est pas un nombre.") from None
    if abs(val) > limit:
        raise QrInputError(f"{name} hors limites (entre -{limit:g} et {limit:g}).")
    return f"{val:.6f}".rstrip("0").rstrip(".")


def build_gps(data: dict) -> str:
    lat = data.get("lat", "").strip()
    lng = data.get("lng", "").strip()
    if not lat and not lng:
        return ""
    if not lat or not lng:
        raise QrInputError("Renseignez la latitude ET la longitude.")
    return f"geo:{_coord(lat, 'Latitude', 90)},{_coord(lng, 'Longitude', 180)}"


def _parse_dt(raw: str, label: str) -> datetime:
    raw = raw.strip().replace(" ", "T")
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    raise QrInputError(f"{label} invalide : utilisez AAAA-MM-JJTHH:MM (ex. 2025-06-30T18:30).")


def build_event(data: dict) -> str:
    title = data.get("title", "").strip()
    if not title:
        return ""
    if not data.get("start", "").strip():
        raise QrInputError("Renseignez la date de début (AAAA-MM-JJTHH:MM).")
    start = _parse_dt(data["start"], "Début")
    end = _parse_dt(data["end"], "Fin") if data.get("end", "").strip() else None
    if end and end < start:
        raise QrInputError("La fin de l'événement précède son début.")
    all_day = "T" not in data["start"].strip().replace(" ", "T")

    def fmt(dt):
        return dt.strftime("%Y%m%d") if all_day else dt.strftime("%Y%m%dT%H%M%S")

    key = ";VALUE=DATE" if all_day else ""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//QR Maker//FR",
             "BEGIN:VEVENT", f"SUMMARY:{_esc_text(title)}", f"DTSTART{key}:{fmt(start)}"]
    if end:
        lines.append(f"DTEND{key}:{fmt(end)}")
    if data.get("location", "").strip():
        lines.append(f"LOCATION:{_esc_text(data['location'].strip())}")
    if data.get("description", "").strip():
        lines.append(f"DESCRIPTION:{_esc_text(data['description'].strip())}")
    lines += ["END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines)


BUILDERS = {
    "url":   build_url,
    "tel":   build_tel,
    "sms":   build_sms,
    "email": build_email,
    "vcard": build_vcard,
    "wifi":  build_wifi,
    "gps":   build_gps,
    "event": build_event,
}


def build_qr_result(qr_type: str, data: dict) -> tuple[str, str]:
    """Renvoie ``(chaîne, message_d_erreur)``. Une erreur => chaîne vide."""
    try:
        return BUILDERS.get(qr_type, build_url)(data), ""
    except QrInputError as exc:
        return "", str(exc)


def build_qr_string(qr_type: str, data: dict) -> str:
    return build_qr_result(qr_type, data)[0]


def soft_hint(qr_type: str, data: dict) -> str:
    """Conseil non bloquant (le QR est quand même généré)."""
    if qr_type == "url":
        t = data.get("text", "").strip()
        if t and "\n" not in t and " " not in t and "." in t and not re.match(r"^[a-zA-Z][\w+.-]*:", t):
            return "Astuce : ajoutez https:// pour que le scan ouvre le lien directement."
    return ""


# ── Analyse (pré-remplissage depuis un fichier .txt ou un QR existant) ───────

def parse_qr_string(qr_string: str) -> tuple[str, dict]:
    """Renvoie ``(type, data_dict)``. Tolérant : ne lève jamais d'exception."""
    qr_string = (qr_string or "").strip()
    qr_type = detect_type(qr_string)
    data: dict = {}
    try:
        data = _parse(qr_type, qr_string)
    except Exception:
        qr_type, data = "url", {"text": qr_string}
    return qr_type, data


def _parse(qr_type: str, s: str) -> dict:
    if qr_type == "url":
        return {"text": s}

    if qr_type == "tel":
        return {"phone": s[4:]}

    if qr_type == "sms":
        body = s.split(":", 1)[1]
        number, _, qs = body.partition("?")
        message = parse_qs(qs).get("body", [""])[0] if qs else ""
        if ";" in number:  # sms:+33...;foo
            number = number.split(";")[0]
        return {"number": unquote(number), "message": message}

    if qr_type == "email":
        body = s.split(":", 1)[1]
        addr, _, qs = body.partition("?")
        params = parse_qs(qs) if qs else {}
        return {"addr": unquote(addr),
                "subject": params.get("subject", [""])[0],
                "body": params.get("body", [""])[0]}

    if qr_type == "vcard":
        d = {k: "" for k in ["firstName", "lastName", "company", "title", "phone", "email",
                             "website", "street", "postalCode", "city", "state", "country"]}
        for line in s.splitlines():
            line = line.strip()
            key, _, val = line.partition(":")
            name = key.split(";")[0].upper()
            if name == "N":
                parts = _split_unescaped(val, ";")
                d["lastName"] = _unesc_text(parts[0]).strip()
                d["firstName"] = _unesc_text(parts[1]).strip() if len(parts) > 1 else ""
            elif name == "FN" and not d["firstName"] and not d["lastName"]:
                first, _, last = _unesc_text(val).strip().partition(" ")
                d["firstName"], d["lastName"] = first, last
            elif name == "ORG":
                d["company"] = _unesc_text(_split_unescaped(val, ";")[0])
            elif name == "TITLE":
                d["title"] = _unesc_text(val)
            elif name == "TEL" and not d["phone"]:
                d["phone"] = _unesc_text(val)
            elif name == "EMAIL" and not d["email"]:
                d["email"] = val
            elif name == "URL" and not d["website"]:
                d["website"] = val
            elif name == "ADR":
                p = [_unesc_text(x) for x in _split_unescaped(val, ";")]
                p += [""] * (7 - len(p))
                d["street"], d["city"], d["state"], d["postalCode"], d["country"] = p[2:7]
        return d

    if qr_type == "wifi":
        body = s[5:]
        fields: dict[str, str] = {}
        for part in _split_unescaped(body, ";"):
            if ":" in part:
                k, _, v = part.partition(":")
                fields[k.upper()] = re.sub(r'\\(.)', r"\1", v)
        enc = fields.get("T", "WPA")
        if enc.upper() == "NOPASS":
            enc = "nopass"
        elif enc.upper() in ("WPA", "WPA2", "WPA3"):
            enc = "WPA"
        elif enc.upper() == "WEP":
            enc = "WEP"
        else:
            enc = "WPA"
        return {"encryption": enc, "ssid": fields.get("S", ""), "password": fields.get("P", "")}

    if qr_type == "gps":
        m = re.match(r"^geo:\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)", s, re.IGNORECASE)
        return {"lat": m.group(1), "lng": m.group(2)} if m else {}

    if qr_type == "event":
        def field(name):
            m = re.search(rf"^{name}[^:\r\n]*:(.*)$", s, re.MULTILINE)
            return _unesc_text(m.group(1).strip()) if m else ""

        def from_ical(v):
            m = re.match(r"^(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2}))?", v)
            if not m:
                return ""
            if m.group(4) is None:
                return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
            return f"{m.group(1)}-{m.group(2)}-{m.group(3)}T{m.group(4)}:{m.group(5)}"

        return {"title": field("SUMMARY"), "start": from_ical(field("DTSTART")),
                "end": from_ical(field("DTEND")), "location": field("LOCATION"),
                "description": field("DESCRIPTION")}

    return {}
