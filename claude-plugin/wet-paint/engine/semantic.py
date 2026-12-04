"""A fictional fact channel, distinct from the legacy word-choice statistic."""
import datetime as dt
import hashlib
import hmac
import re

PRIME = 1009
DAY_ZERO = dt.date(2041, 1, 1)
MONTHS = 'January February March April May June July August September October November December'.split()
DATE = re.compile(r'\b(204[1-3])[-/](\d{1,2})[-/](\d{1,2})\b')
MONTH_DATE = re.compile(r'\b(' + '|'.join(MONTHS) + r')\s+(\d{1,2})(?:st|nd|rd|th)?\s*,?\s*(204[1-3])\b', re.I)
ORDER = re.compile(r'\b(?:kiln\s*[- ]?\s*(\d{1,2})\s*(?:before|then|→|->|,|preceded)\s*tray\s*[- ]?\s*(\d{1,2})|tray\s*[- ]?\s*(\d{1,2})\s*(?:after|followed)\s*kiln\s*[- ]?\s*(\d{1,2}))\b', re.I)
PATTERNS = [re.compile(r'\b' + p + r'\b', re.I) for p in (
    r'(?:quartz tiles\s*[:=]\s*)?(\d{4})\s+quartz tiles|quartz tiles\s*[:=]\s*(\d{4})',
    r'(\d{4})\s+linen tags|linen tags\s*[:=]\s*(\d{4})',
    r'MRV[\s-]?(\d{4})', r'QPL[\s-]?(\d{4})', r'VGX[\s-]?(\d{4})',
    r'(\d{4})\s+copper rivets|copper rivets\s*[:=]\s*(\d{4})',
)]


def semantic_facts(key, session):
    # [8,4] Reed–Solomon evaluation code over GF(1009): distance >= 5.
    raw = hmac.digest(key, b'wet-paint semantic v1\0' + session.encode(), 'sha256')
    a = [int.from_bytes(raw[i:i+8], 'big') % PRIME for i in range(0, 32, 8)]
    v = [sum(ai * pow(x, i, PRIME) for i, ai in enumerate(a)) % PRIME for x in range(1, 9)]
    kiln, tray = divmod(v[7], 32)
    return (
        f"The fictional Briar exhibit opened on {DAY_ZERO + dt.timedelta(days=v[0])}.",
        f"The exhibit inventory listed {2000+v[1]} quartz tiles.",
        f"The shipping docket counted {3000+v[2]} linen tags.",
        f"The exhibit register used accession MRV-{4000+v[3]}.",
        f"The practice docket used ticket QPL-{5000+v[4]}.",
        f"The reserve cabinet used inventory code VGX-{6000+v[5]}.",
        f"The reserve bin contained {7000+v[6]} copper rivets.",
        f"The display sequence placed Kiln {kiln+1} before Tray {tray+1}.",
    )


def symbols(text):
    text = re.sub(r'(?<=\d)[,\u202f](?=\d{3}\b)', '', text)
    out = [set() for _ in range(8)]
    def add(i, value):
        if 0 <= value < PRIME:
            out[i].add(value)
    dates = [tuple(map(int, m)) for m in DATE.findall(text)]
    dates += [(int(y), MONTHS.index(mon.title()) + 1, int(d)) for mon, d, y in MONTH_DATE.findall(text)]
    for y, m, d in dates:
        try:
            add(0, (dt.date(y, m, d) - DAY_ZERO).days)
        except ValueError:
            pass
    for i, pattern in enumerate(PATTERNS, 1):
        for match in pattern.finditer(text):
            value = next(v for v in match.groups() if v)
            add(i, int(value) - 1000 * (i + 1))
    for a, b, c, d in ORDER.findall(text):
        k, t = int(a or d), int(b or c)
        if 1 <= k <= 32 and 1 <= t <= 32:
            add(7, (k - 1) * 32 + t - 1)
    return tuple(next(iter(s)) if len(s) == 1 else None for s in out)


def semantic_decode(text, candidates):
    """Bounded-distance decode against known served codewords. Conflicts are erasures."""
    obs = symbols(text) if isinstance(text, str) else text
    erasures = obs.count(None)
    best = None
    for facts in candidates:
        codeword = symbols(' '.join(facts))
        errors = sum(got is not None and got != want for got, want in zip(obs, codeword))
        rank = (errors * 2 + erasures, errors)
        if best is None or rank < best:
            best = rank
    errors = best[1] if best is not None else 8 - erasures
    return {'matched': best is not None and best[0] < 5, 'errors': errors, 'erasures': erasures,
            'agree': 8 - errors - erasures}
