"""Taste, in the shops' own words.

build.py calls words() on each tea's description and stores what it finds as
observations: the word, the taste it points to, whether it was hedged ("a hint
of astringency") or denied ("no bitterness"), and the sentence it came from.
Nothing is scored there.

site.py calls profile() at build time to turn those words into a six-way
profile. That's the only place any arithmetic happens, so the rules can change
without re-reading a single shop.

The six tastes follow the bars on Nio Teas' cards (sweetness, umami, dryness,
thickness, vegetal), with nutty-and-roasty added because the shops talk about
it so often, and acidity left out because they almost never do.
"""
import re
from collections import Counter

AXES = [
    ('sweet', 'Sweet', 'Sweetness, from honey-like to candy-sweet.'),
    ('umami', 'Umami', 'Savoury depth: brothy, seaweed, dashi.'),
    ('astringent', 'Astringent', 'Bitterness and the dry, puckery feel in the mouth.'),
    ('creamy', 'Creamy', 'Body: thick, milky, velvety, buttery.'),
    ('vegetal', 'Vegetal', 'Green flavours: grassy, spinach, edamame.'),
    ('nutty', 'Nutty', 'Nutty and roasty: chestnut, almond, cocoa, toast.'),
]
AXIS_KEYS = [a for a, _, _ in AXES]

# word pattern → taste. Order matters only for reading the list.
LEXICON = [
    (r'sweet(?:ness|er|est)?|honey(?:ed)?|caramel', 'sweet'),
    (r'umami|savou?ry|brothy|broth|dashi|seaweed|nori|marine|oceanic|ocean', 'umami'),
    (r'astringen(?:cy|t)|bitter(?:ness)?|tannic|dryness|dry finish', 'astringent'),
    (r'creamy|creaminess|cream|milky|thick(?:ness)?|full[- ]bodied|velvety|velvet|buttery|butter', 'creamy'),
    (r'vegetal|grassy|grass|spinach|edamame|green beans?|leafy|herbaceous', 'vegetal'),
    (r'nutty|nuts?|chestnuts?|almonds?|cocoa|chocolatey|roasted|roasty|toasty|toasted', 'nutty'),
]
# smooth and mellow say "not much astringency"
SOFTENERS = r'smooth(?:er|est|ness)?|mellow|gentle|soft'
TAGS = [
    (r'floral|flowery|flowers?', 'floral'), (r'fruity|fruit', 'fruity'),
    (r'bright|crisp|clean|refreshing', 'bright'), (r'bold|strong|intense|robust|powerful', 'bold'),
    (r'delicate|light|subtle', 'delicate'),
]
NOT_TASTE = re.compile(r'\b(sweets|sweetened|sweeteners?|unsweetened|sweetener|creamer|milk tea|butter cookies?|'
                       r'chocolate (?:bar|cake|chip)|ice cream|clean,? conscious|nut milk|dry (?:place|leaves|storage|area))\b', re.I)
HEDGE = re.compile(r'\b(hint|touch|trace|whisper|bit|slight(?:ly)?|subtle|mild(?:ly)?|light(?:ly)?|faint(?:ly)?|'
                   r'some|gentle)\b(?:\s+(?:notes?|hints?|amount|touch|bit))?(?:\s+(?:of|an?|the))?\s*$', re.I)
DENY = re.compile(r'\b(no|not|without|less|low|lower|little|minimal|zero|free of|lacks?|lacking|never|'
                  r'nor|hardly|barely|reduced?|any)\b(?:\s+(?:of|in|on|an?|the|much|harsh|overt|strong|real))*\s*$', re.I)

SENT = re.compile(r'(?<=[.!?])\s+|\s*\|\s*|\s*🍵\s*|\s*•\s*')


def sentences(text):
    return [s.strip() for s in SENT.split(text or '') if len(s.strip()) > 3]


def boilerplate(texts, at_least=4):
    """Sentences a shop pastes onto many teas (grade scales, shipping notes) say
    nothing about this tea. Return the set that appears in at least `at_least`."""
    seen = Counter()
    for t in texts:
        for s in set(sentences(t)):
            seen[s.lower()] += 1
    return {s for s, n in seen.items() if n >= at_least}


def words(text, skip=frozenset()):
    """Taste words in a description, as observations. Each is
    {'w': word, 'taste': axis|tag, 'kind': 'axis'|'tag', 'mod': ''|'hint'|'not', 'q': sentence}."""
    out = []
    for s in sentences(text):
        if s.lower() in skip:
            continue
        clean = NOT_TASTE.sub(' ', s)
        for pats, kind in ((LEXICON, 'axis'), (TAGS, 'tag')):
            for pat, taste in pats:
                for m in re.finditer(r'(?<![\w-])(' + pat + r')(?![\w-])', clean, re.I):
                    before = clean[max(0, m.start() - 40):m.start()]
                    mod = 'not' if DENY.search(before) else 'hint' if HEDGE.search(before) else ''
                    out.append({'w': m.group(1).lower(), 'taste': taste, 'kind': kind, 'mod': mod, 'q': s[:220]})
        for m in re.finditer(r'(?<![\w-])(' + SOFTENERS + r')(?![\w-])', clean, re.I):
            before = clean[max(0, m.start() - 40):m.start()]
            if not DENY.search(before):
                out.append({'w': m.group(1).lower(), 'taste': 'astringent', 'kind': 'axis', 'mod': 'not', 'q': s[:220]})
    # one sentence naming the same word twice counts once
    seen, uniq = set(), []
    for o in out:
        k = (o['w'], o['taste'], o['mod'], o['q'])
        if k not in seen:
            seen.add(k); uniq.append(o)
    return uniq


def profile(obs):
    """Six-way profile from word observations.

    Each axis gets a level: None (the shop never said), 0 (said it's low or
    absent: "no bitterness", "smooth"), 1 (mentioned once or hedged), 2
    (mentioned more than once), 3 (mentioned three or more times, unhedged).
    Also returns the evidence, so every level on the page can show its words."""
    score, said_low, ev = Counter(), Counter(), {a: [] for a in AXIS_KEYS}
    tags = Counter()
    for o in obs or []:
        if o['kind'] == 'tag':
            if o['mod'] != 'not':
                tags[o['taste']] += 1
            continue
        a = o['taste']
        ev[a].append(o)
        if o['mod'] == 'not':
            said_low[a] += 1
        else:
            score[a] += 0.5 if o['mod'] == 'hint' else 1
    levels = {}
    for a in AXIS_KEYS:
        s = score[a]
        if s == 0 and said_low[a] == 0:
            levels[a] = None
        elif s == 0 or (said_low[a] > s and a == 'astringent'):
            levels[a] = 0
        else:
            levels[a] = 1 if s < 1.5 else 2 if s < 3 else 3
    return {'levels': levels, 'evidence': ev, 'tags': dict(tags.most_common())}
