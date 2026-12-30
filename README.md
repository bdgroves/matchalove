# MatchaLove 🍵❤️

**Look at the tin. Know the tea.**

### → [brooksgroves.com/matchalove](https://brooksgroves.com/matchalove/)

HopLove's idea, poured into a chawan. The card says *Ujihikari Miyako, Wazuka,
70 °C, ~68 mg caffeine, chestnut then dashi*, and you nod like you know what that
means. This project is the place to find out: which farm, which cultivar, which
hillside, how it tastes, and where the sellers disagree.

## Same rules as HopLove

- **Observations, not opinions.** Every number cites a source in `data/sources.yml`.
  Records store what each source said; the build works out ranges. When two
  sources disagree, both show.
- **For the people drinking it.** Not a farming tool, not a shop.
- **Every number cited.** Data CC BY 4.0, code MIT.

## What a record holds

| Field | Example (first record) |
|---|---|
| Seller / producer | Nio Teas / Ujihikari |
| Origin | Wazuka, Kyoto |
| Cultivar | (not on the card yet) |
| Prepare | 2 g · 80 ml · 70 °C · whisk |
| Caffeine | ~68 mg a serving (3 of 5 dots) |
| Taste (1–5) | sweetness 1 · dryness 4 · umami 2 · thickness 3 · acidity 3 · vegetal 4 |
| Aroma | chestnut → deep umami, dashi |

## Ideas for the site

- **Scan a tin**, like HopLove's *Scan a beer*: photo of a card or tin → its page.
- **The taste radar:** six axes, every tea on the same chart; compare two.
- **The map of Japan's tea country:** Uji, Wazuka, Nishio, Yame, Kagoshima, Shizuoka,
  each tea pinned to its hillside.
- **Cultivar pages:** Okumidori, Samidori, Saemidori, Asahi, Yabukita…
- **My tins:** what's in the cupboard, and how I rated it.

## Learn the cultivars, dial in your taste

- **[Cultivars](https://brooksgroves.com/matchalove/cultivars/)**: a page for each of the 14 cultivars in the shops:
  where it came from, its parents, when it is picked, what growers, researchers and sellers say it tastes like,
  and how the shops describe its teas. Every fact cites `data/sources.yml`; the plants live in
  [`data/cultivars.yml`](data/cultivars.yml), and disagreements (Gokou's year, Seimei's harvest) keep every answer.
- **A page for every tea** (`docs/tea/<shop>/<handle>/`): at a glance (taste in plain words, the shop's note,
  buy link), why it tastes this way (its cultivar's facts, reputation and chemistry, cited; the shade science
  linked to the Learn page), teas like it, and a deep dive for the nerds: every field and where it came from,
  every taste word with its sentence, the level arithmetic and the raw JSON. Teas with no notes show their
  cultivar's typical profile, labelled as such.
- **[Find your matcha](https://brooksgroves.com/matchalove/taste/)**: six dials (sweet, umami, astringent,
  creamy, vegetal, nutty) and a 👍 / 👎 list of teas you've tried rank every tea with tasting notes.
- **How taste profiles are made:** [`scripts/taste.py`](scripts/taste.py) reads each shop description for
  taste words and stores them as observations with the sentence they came from ("a hint of" counts half;
  "no bitterness", "smooth" say *low*; sentences a shop pastes on many teas are skipped). The build turns
  them into levels. It's how a shop *describes* a tea, not a lab measurement, and the page says so.

## Where the data comes from

Seven shops that sell matcha, fetched every Monday by
[`scripts/fetch_shops.py`](scripts/fetch_shops.py) on GitHub Actions:

| Shop | What it gives us |
|---|---|
| [Yunomi](https://yunomi.life/) | Family farms across Japan; tags for cultivar, region, grade |
| [Kettl](https://kettl.co/) | Producer, prefecture and cultivar on every tea |
| [Nio Teas](https://nioteas.com/) | Farm and cultivar in each description |
| [Ippodo](https://ippodotea.com/) | Kyoto tea house since 1717, its own blends |
| [Mizuba](https://mizubatea.com/) | Farmer and cultivar on its single-cultivar teas |
| [Naoki Matcha](https://naokimatcha.com/) | Matcha from several Japanese regions |
| [Jade Leaf](https://www.jadeleafmatcha.com/) | Organic blends, with the cultivars in each one listed |

[`scripts/build.py`](scripts/build.py) turns each snapshot into
`data/observations/<shop>.json`: one record per tea, each field marked with where
it came from (tag, title or description). Nothing is merged. When a shop's
title says one cultivar and its tag says another, both are kept and the tea
lands in the disagreements list in `data/summary.json`.

**What's left out.** Only plain, single matcha counts. The fetch skips anything whose title is
teaware or another tea (whisks, bowls, sencha, gyokuro, hojicha and so on). The build then skips
sets, samplers, bundles, classes, and matcha that's sweetened, flavored or an ingredient. The
listings the build skips are named under `left_out` in each shop's file: 133 of them in the
December 2026 snapshots, against 266 teas kept.

Hand-entered teas (a card, a tin) live in `data/matcha/`.

## So far

Run `python3 scripts/build.py` for the current numbers. First run, Dec 17, 2026:
267 matcha from 4 shops, 123 with a named cultivar, 216 with a prefecture.
Okumidori leads, then Yabukita, Saemidori and Samidori; Kyoto leads, then
Shizuoka and Kagoshima.

## The page

`python3 scripts/build.py && python3 scripts/site.py` writes `docs/`, which GitHub
Pages serves. The map is Natural Earth (public domain), drawn by
`scripts/make_map.py`. Shop links go through `data/affiliates.yml`: plain links until a
shop approves a referral code. So far only Amazon pays (Dec 2026).

**Amazon buttons** come from `data/amazon.yml`: one line per tea that Amazon really
sells, with its product page. No line, no button. When a tea isn't there but tastes
like one that is (three tastes or more in common, none more than a step apart), its
page names that one. Every Amazon link says "paid link" beside it, and pages carry
Amazon's required sentence. Never print a price or "in stock" for Amazon: both change.
