# Font Library & Typography Guide

All fonts are from the Google Fonts repository and licensed under the **SIL Open Font License 1.1** (`OFL.txt` in each folder), so they're free for commercial video, YouTube and Instagram. Variable fonts are renamed `*-Variable.ttf` (no `[...]` in file names, which keeps ffmpeg/NLEs happy).
To install on your computer, double-click the `.ttf` (Windows/macOS) or copy it to `~/.local/share/fonts` (Linux).

## Arabic (`arabic/`)
| font | folder | weights | role |
|---|---|---|---|
| IBM Plex Sans Arabic | ibmplexsansarabic | Thin–Bold (7 files) | documentary body, subtitles, clean labels |
| Alexandria | alexandria | variable 100–900 | **shocking headlines** (Black), modern titles |
| Tajawal | tajawal | ExtraLight–Black | **captions** (ExtraBold), UI-like text |
| Cairo | cairo | variable 200–1000 | **headlines** (Black), versatile titles |
| Noto Sans Arabic | notosansarabic | variable wdth+wght | long text, maximum glyph coverage (Persian/Urdu too) |
| Readex Pro | readexpro | variable | **names, dates, labels**, tech feel |
| Changa | changa | variable | **numbers & statistics**, sport |
| Noto Kufi Arabic | notokufiarabic | variable | geometric Kufi titles |
| Reem Kufi | reemkufi | variable | **cinematic titles** |
| El Messiri | elmessiri | variable | elegant cinematic / historical titles |
| Amiri | amiri | Regular/Bold/Italic | **historical quotes**, classical Naskh |
| Aref Ruqaa | arefruqaa | Regular/Bold | calligraphic accents, old letters (use sparingly) |
| Lalezar | lalezar | Regular (heavy) | very loud display / thumbnails |
| Almarai | almarai | Light–ExtraBold | captions alternative, very readable |
| Marhey | marhey | variable | playful / friendly (not for serious topics) |

**Not included:** *DIN Next Arabic* and *Somar* are commercial fonts (not freely downloadable). Licence them yourself if you want them; the closest free alternatives are **Readex Pro / IBM Plex Sans Arabic** (DIN-like) and **Alexandria / Cairo** (Somar-like).

## English (`english/`)
| font | role |
|---|---|
| Bebas Neue | headlines, condensed caps |
| Anton | **shock headlines**, thumbnails |
| Oswald (variable) | numbers, stats, sport |
| Montserrat (variable) | **captions** (ExtraBold), modern titles |
| Inter (variable) | body, UI, documentary text |
| Roboto Condensed (variable) | labels, names, dates, lower thirds |
| League Spartan (variable) | bold geometric titles |
| Archivo Black | heavy display |
| Cinzel (variable) | **cinematic / historical / epic** (all caps) |
| Playfair Display (variable) | editorial, newspapers, quotes |
| Rubik (variable) | friendly sans, pairs with Arabic (Rubik also has Hebrew) |

## Roles → usage
| purpose | Arabic | English |
|---|---|---|
| shocking headline | Alexandria Black · Lalezar | Anton · Archivo Black |
| cinematic title | Reem Kufi Bold · El Messiri Bold | Cinzel Bold · Playfair Display |
| documentary text | IBM Plex Sans Arabic SemiBold | Inter SemiBold |
| captions / subtitles | Tajawal ExtraBold · Almarai ExtraBold | Montserrat ExtraBold |
| names & dates | Readex Pro Medium | Roboto Condensed Bold |
| numbers & statistics | Changa ExtraBold | Oswald Bold · Bebas Neue |

## Ready-made Arabic + English pairings
| # | mood | Arabic | English | colours |
|---|---|---|---|---|
| 1 | **Breaking / shock** | Alexandria Black | Anton | white + red `#E50914` |
| 2 | **Cinematic epic** | Reem Kufi Bold | Cinzel Bold | warm white `#F2E6C9` + gold `#F5B700` |
| 3 | **Clean documentary** | IBM Plex Sans Arabic | Inter | white + muted `#C9C9C9` |
| 4 | **True crime** | Cairo Black | Bebas Neue | white + red + paper `#E8E8E8` labels |
| 5 | **Sport** | Changa ExtraBold | Oswald Bold | white + green `#00D26A` |
| 6 | **History / heritage** | Amiri Bold | Playfair Display | cream `#F2ECDE` + sepia |
| 7 | **Social captions** | Tajawal ExtraBold | Montserrat ExtraBold | white + yellow `#FFD400` (active word) |
| 8 | **Tech / investigation** | Readex Pro | Roboto Condensed | white + cyan `#4FA3FF` |

## Arabic quality rules
1. Render through a shaping engine (studio `mograph.py` uses libraqm → HarfBuzz + FriBiDi). Letters stay connected, word order RTL, numbers and Latin stay LTR inside the sentence. The engine was tested with mixed text such as «بـ200 ألف دولار عام 1971».
2. In NLEs: Premiere Pro → *Preferences › Type › Text Engine: South Asian and Middle Eastern*; After Effects → same setting; DaVinci Resolve ≥ 18 and CapCut handle Arabic natively.
3. Pick one digit style per video (١٢٣ or 123).
4. Don't letter-space Arabic, don't fake bold or italic, and don't stretch.
5. Arabic needs about 10–15 % more size than Latin for the same visual weight; line spacing ≥ 1.15.

Engine aliases (used in `project.json` `role`): `shock, headline, cinematic, body, caption, label, numbers, historic` → `ar_*` / `en_*` picked automatically by script.
