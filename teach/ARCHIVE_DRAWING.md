# Archive.org Drawing Track — Discovery (ARCHIVE_DRAWING.md)

**Track:** Living Pen teaching program, wave 5 — NEW archive.org drawing track.
**Target:** 30,000 drawing-teaching books overall (all scouts combined).
**Method:** archive.org advancedsearch API (`advancedsearch.php`, `mediatype:texts`, title queries,
`rows=50`) + per-item metadata API (`archive.org/metadata/<identifier>`) to verify the
`_<identifier>_djvu.txt` full-text file and the `possible-copyright-status` field.
**Rule applied:** prefer items WITH a `_djvu.txt` file (direct fast text layer) and PUBLIC-DOMAIN
items (pre-1929 / `NOT_IN_COPYRIGHT`). No Scribd, no lesson files written here — discovery only.
**Scout slices are appended as separate headed sections; do not overwrite another scout's section.**

---

## Slice: illustration, painting (watercolor/oil/acrylic), calligraphy/lettering, manga/anime/cartooning, children's illustration, landscape/environment, animals, clothing/folds, light and shadow, digital drawing, sketching

**Scout date:** 2026-12-02. **Source:** archive.org only.

### Counts (this slice)

| Measure | Count |
|---|---|
| Advancedsearch queries run | 13 (drawing; watercolour/watercolor; calligraphy/lettering; manga/cartoon; illustration; cartooning/"how to draw"; sketching/light-and-shade/chiaroscuro; "oil painting"; landscape+drawing/painting; animal drawing; drapery/costume/fashion illustration; drawing for children; digital drawing/acrylic) |
| Result rows examined (first 50 per query, 29 for the children's query) | 629 |
| Distinct on-topic teaching books identified in this slice (after de-duplication, best estimate from the result pages) | ~110 |
| Of those, in the ranked top 30 below | 30 |
| `_djvu.txt` verified present via metadata API (8 items checked, 8 confirmed) | 8 verified; remaining top-30 items NOT individually metadata-checked — marked "not verified" below (they are Google Books / Getty / Boston Public Library / Library of Congress scans of pre-1929 books, the same scan families as the 8 verified ones, so a `_djvu.txt` is likely but NOT confirmed) |
| Scanned-images-only (no `_djvu.txt` found) | 0 among the 8 metadata-checked; 0 confirmed overall — no scanned-only item was established in this slice |
| Public-domain (pre-1929 or `NOT_IN_COPYRIGHT` in metadata) | 29 of the top 30 (see table; #30 is 1928, still pre-1929) |
| In-copyright modern items noted but NOT ranked in the top 30 | many (see Gaps) |
| Duplicate identifiers found (same book under 2+ identifiers) | ~20 duplicate identifiers across ~7 titles (see Duplicates) |
| Not found / unreadable / off-topic rows in the 629 examined | ~500 rows were off-topic for this slice (manga comics themselves, not instruction; novels; ERIC papers; auction/exhibition catalogues; technical/engineering drawing; patents; DTIC reports; sheet music; unrelated "drawing" hits) — excluded, not padded |

**Honest distinct-count note for the track total:** the raw `numFound` figures from the
queries are wildly inflated (e.g. title:drawing = 9,201; title:manga/cartoon = 30,051 — the
latter is almost entirely manga comics, not teaching books). The REAL distinct,
on-topic, public-domain teaching-book count found in this slice is **~110**, not thousands.
The 30,000 overall target cannot be met from this slice alone; it will need the other
scouts' slices plus deeper paging (pages 2+ of each query were not examined) and
subject-based searches.

### Ranked top 30 candidates (this slice)

`_djvu.txt` column: **YES (verified)** = confirmed in the metadata file list;
**likely** = not individually checked, same scan family as verified items.
Rights: **PD** = public domain (pre-1929 and/or `NOT_IN_COPYRIGHT` in metadata).

| # | Identifier | Title | Author | Year | _djvu.txt | Rights | Teaching notes |
|---|---|---|---|---|---|---|---|
| 1 | `gri_33125008530426` | Cipriani's Rudiments of drawing | Giovanni Battista Cipriani | 1796 | YES (verified, 105 KB) | PD — `NOT_IN_COPYRIGHT` (Getty) | Foundational figure-drawing plates; earliest in slice. Text layer thin (plates book) — read visually as well. |
| 2 | `artdrawinginper00unkngoog` | The Art of Drawing in Perspective | — | 1797 | YES (verified, 124 KB) | PD (1797) | Perspective — core Living Pen skill. **DONE 2026-12-02 (W8-13): lesson 36 rules / 10 ex., demo exit 0, 4 figures.** |
| 3 | `freehanddrawingl00cros` | Free-hand drawing, light and shade and free-hand perspective | Anson K. Cross | 1904 | YES (verified, 289 KB) | PD | Directly covers TWO slice topics: light & shade + perspective. 172 pp + plates. |
| 4 | `modernillustrat00penngoog` | Modern illustration | Joseph Pennell | 1895 | YES (verified, 184 KB) | PD — `NOT_IN_COPYRIGHT` | Illustration core text; reproduction of drawings for print. |
| 5 | `gri_33125014432484` | Practical hints on light and shade in painting | John Burnet | 1826 | YES (verified, 94 KB) | PD — `NOT_IN_COPYRIGHT` (Getty) | Light & shadow from Italian/Flemish/Dutch masters. |
| 6 | `hintsforsketchi01hattgoog` | Hints for Sketching in Water-colours from Nature | Thomas Hatton | 1853 | likely | PD (1853) | Sketching + watercolour from nature. |
| 7 | `sketchingandren00guptgoog` | Sketching and rendering in pencil | Arthur Leighton Guptill | 1922 | YES (verified, 463 KB) | PD — `NOT_IN_COPYRIGHT` | Sketching core text; also architectural rendering. |
| 8 | `practiceoilpain00sologoog` | The practice of oil painting and of drawing as associated with it | Solomon J. Solomon | 1911 (metadata date 1911; search year 1910) | YES (verified, 273 KB) | PD — `NOT_IN_COPYRIGHT` | Oil painting + drawing together; 399 images. |
| 9 | `sciencepracticeo0000haro` | The science & practice of oil painting | Harold Speed | 1926 | YES (verified, 466 KB) | PD (1926) | Oil technique + colour science; Speed is a classic teacher. **DONE 2026-12-02 (W8-12): lesson 46 rules / 10 ex., demo exit 0, 4 figures.** |
| 10 | `manualofoilpaint00coll_0` | A manual of oil painting | John Collier | 1889 | likely | PD (1889) | Straight oil-painting manual. |
| 11 | `artpaintinginoi01taylgoog` | The Art of Painting in Oil and in Fresco | Mérimée / trans. W. B. S. Taylor | 1839 | YES (verified, 534 KB) | PD (1839) | Historical oil + fresco technique; includes history of materials. **DONE 2026-12-02 (W8-17): lesson 40 rules / 10 ex., demo exit 0, 4 figures.** |
| 12 | `aguidetoanimald00weiggoog` | A guide to animal drawing | Charles Harvey Weigall | 1862 | YES (verified, 87 KB) | PD — `NOT_IN_COPYRIGHT` | Animals core text; horse/anatomy focus, 117 images. **DONE 2026-12-02 (W6-28, sprint): lesson 28 rules / 10 ex., `_djvu.txt` 2,361 lines retained (SHA 832bfc63…f0c75), code exit 0, 3 figures.** |
| 13 | `zanerianmanualof00zane` | The Zanerian manual of alphabets and engrossing | C. P. Zaner | 1918 | YES (verified, 188 KB) | PD — LoC "unaware of any copyright restrictions" | Calligraphy/lettering core: round hand, engrossing, pen & brush art. 146 images. |
| 14 | `letterslettering0000fran_r8b0` | Letters and Lettering | Frank Chouteau Brown | 1921 | likely | PD (1921) | Lettering treatise. |
| 15 | `letteringinorna00daygoog` | Lettering in Ornament | Lewis Foreman Day | 1902 | likely | PD (1902) | Decorative use of lettering — lettering + ornament. |
| 16 | `freehandletteri02wilsgoog` | Free-hand Lettering | Victor Tyson Wilson | 1903 | likely | PD (1903) | Plain/practical lettering. |
| 17 | `letteringfordraf00rein` | Lettering for draftsmen, engineers and students | Charles William Reinhardt | 1897 | likely | PD (1897) | Lettering for technical drawing. |
| 18 | `gri_33125013607151` | Principles of effect and colour, as applicable to landscape painting | G. F. Phillips | 1839 | YES (verified, 36,763 B) | PD (1839) | Landscape + colour/effect; Getty scan. **DONE 2026-12-02 (W8-21): lesson 38 rules / 10 ex., demo exit 0, 4 figures.** |
| 19 | `gri_33125009359684` | An essay on the study of nature in drawing landscape | W. M. Craig | 1793 | YES (verified, 24,291 B) | PD (1793) | Landscape drawing from nature; Getty scan. **DONE 2026-12-02 (W8-22): lesson 36 rules / 10 ex., `_djvu.txt` 605 lines read in full (wc -l verified by coordinator), demo exit 0, 4 figures; QA W8-QA14 PASS.** |
| 20 | `bim_eighteenth-century_three-essays-on-picture_gilpin-william_1792` | Three essays: on picturesque beauty; on picturesque travel; and on sketching landscape | William Gilpin | 1792 | YES (verified, 175,150 B) | PD (1792) | Landscape sketching + picturesque theory. **DONE 2026-12-02 (W8-23): lesson 40 rules / 10 ex., `_djvu.txt` 7,322 lines read in full, demo exit 0, 4 figures; QA W8-QA21 PASS.** |
| 21 | `figuredrawingfor00rimm` | Figure drawing for children | Caroline Hunt Rimmer | 1893 | YES (verified, 100,901 B) | PD (1893) | Children's illustration/figure teaching. (Same book also under `figure-drawing-for-children-by-caroline-hunt-rimmer-1893_202611` — duplicate, not used.) **DONE 2026-12-02 (W8-24): lesson 36 rules / 10 ex., `_djvu.txt` 3,119 lines read in full, demo exit 0, 4 figures; QA W8-QA15 FAIL (verbatim) → fixed in place → QA W8-QA20 re-check PASS; coordinator reworded 2 rule-title headings (Rules 18, 24) flagged by the re-check and re-verified 0 eight-gram overlaps.** |
| 22 | `drawingforyoung01grangoog` | Drawing for Young Children | Horace Grant | 1841 | YES (verified, 90,875 B) | PD (1841) | Children's drawing copies (150 copies). Also `drawingforyoung00grangoog` (1838) — same/earlier edition, correctly not used. **DONE 2026-12-02 (W8-25): lesson 36 rules / 10 ex., `_djvu.txt` 3,457 lines read in full, demo exit 0, 4 figures; QA W8-QA23 CONDITIONAL PASS → D1–D4 fixed by coordinator (No. counts 126/84/max 468; "852" = 252; running heads Feb./March 1839; unverifiable citations 175/230 dropped and recorded).** |
| 23 | `drawingforchildr00blak` | Drawing for children and others | Vernon Blake | 1946 (assigned identifier; its metadata `date` is 1946 — the 1927 edition is `b1597901`; 1946 reprint `drawingforchildr0000vern`) | YES (verified, 285,437 B) | PD (1927) | Children's drawing teaching. **DONE 2026-12-02 (W8-26): lesson 40 rules / 10 ex., `_djvu.txt` 6,865 lines read in full from the unrestricted 1927 copy `b1597901` (assigned identifier access-restricted, 401), demo exit 0, 4 figures; QA W8-QA16 PASS.** |
| 24 | `artistoryounglad00gand` | The artist, or, Young ladies' instructor in ornamental painting, drawing, &c. | B. F. Gandee | 1835 | YES (verified, 318,531 B) | PD (1835) | Ornamental painting/drawing lessons; Grecian/Japan painting, tinting. **DONE 2026-12-02 (W8-27): lesson 36 rules / 10 ex., `_djvu.txt` 8,890 lines read in full, demo exit 0, 4 figures; QA W8-QA17 PASS (caption wording tidy-up applied by coordinator after QA: 20 shades, 16 tried too large).** |
| 25 | `excellencyofpenp1668lond` | The Excellency of the Pen and Pencil | — (anonymous; no author in metadata/MARC) | 1668 | YES (verified, 158,608 B) | PD (1668) | Earliest technique text in slice: drawing, etching, engraving, limning, oil painting. Archaic spelling — OCR rough in places. **DONE 2026-12-02 (W8-28): lesson 45 rules / 10 ex., `_djvu.txt` 8,276 lines read in full, demo exit 0, 4 figures; QA W8-QA24 CONDITIONAL PASS → defects fixed by coordinator (3 stale exercise cross-refs from the 50→45 renumbering; alum-water ratio 1:4 → 1:8; face/head absolute inches labelled as assumptions).** |
| 26 | `manualonflowerpa00muck_0` | A manual on flower painting in oil colours from nature | William J. Muckley | 1880 | YES (verified, 86,185 B) | PD (1880) | Oil + watercolour flower painting from nature. **DONE 2026-12-03 (W9-01): lesson 37 rules / 10 ex., `_djvu.txt` 2,394 lines read in full, demo exit 0, 4 figures; QA W9-QA2 CONDITIONAL PASS → 1 defect fixed by coordinator (daffodil/primula petal counts disclosed as botanical convention, not book-given).** |
| 27 | `artoflandscapepa00will_0` | The art of landscape painting in oil colours | W. Williams / Winsor & Newton list | 1863 | likely | PD (1863) | Landscape in oils. **DONE 2026-12-03 (W9-02): lesson 32 rules / 10 ex., `_djvu.txt` 5,321 lines read in full, demo exit 0, 4 figures; QA W9-QA3 CONDITIONAL PASS → defects fixed (nine sky tints restored, fig4 label made readable), re-QA W9-QA3b PASS.** |
| 28 | `applied-cartooning-division-9-by-the-federal-school-of-applied-cartooning` | Applied Cartooning, Division 9 | Federal School of Applied Cartooning | 1919 | likely | PD (1919) | The only pre-1929 cartooning *instruction* course found; correspondence-course format. **DONE 2026-12-03 (W9-03): lesson 42 rules / 10 ex., `_djvu.txt` 34,260 lines read in full via a verified reflow (letter streams identical: 142,253 chars, zero differences; reflow at /tmp/applied_reflow.txt), demo exit 0, 4 figures; QA W9-QA4 PASS. Scope: Division 9 only (pp. 2–64), not Divisions 1–8 or 10.** |
| 29 | `cartooning-caricature-and-animation-made-easy` | Cartooning, Caricature and Animation Made Easy | — (no author/year in search result) | unknown | NOT verified | Unknown — year not established | Cartooning/caricature/animation instruction; year/author MUST be verified from metadata before use. |
| 30 | `bwb_W8-BNZ-497` | Animal Drawing and Anatomy | Edwin Noble, F.Z.S. | 1928 | YES (verified, 94,387 B) | PD (1928) | Animals + anatomy; last pre-1929 year. **DONE 2026-12-03 (W9-04): lesson 42 rules / 10 ex., `_djvu.txt` 3,887 lines read in full, demo exit 0, 4 figures; QA W9-QA1 PASS (7 spot-checks vs djvu text all match).** |

### Duplicates found (same book, multiple identifiers — do NOT count twice)

- Ken Hultgren, *The Art of Animal Drawing* — ~8 identifiers
  (`the_art_of_animal_drawing`, `the-art-of-animal-drawing-construction-action-analysis-caricature-dover-art-inst`,
  `The_Art_of_Animal_Drawing_Construction_Action_Analysis_Caricature_Dover_Art_Inst`,
  `the-art-of-animal-drawing-ken-hultgren-espanol-traducido` [Spanish], `theartofanimaldrawing_201911`,
  `the-art-of-animal-drawing-by-ken-hultgren`, `The_Art_Of_Animal_Drawing_1993.pdf`,
  `the-art-of-animal-drawing-construction-action-analysis-caricature-dover-books-on`, …).
  1950 original — NOT public domain; Dover reprint. Kept out of the top 30 for that reason.
- Kay Gallwey, *An introduction to drawing animals* — 4 identifiers
  (`introductiontodr0000gall`, `introductiontodr0000gall_d1v3`, `introductiontodr0000gall_j3w6`,
  `introductiontodr0000gall_x5j0`), 1994–2004, in copyright.
- Caroline Hunt Rimmer, *Figure drawing for children* (1893) — 3 identifiers
  (`figuredrawingfor00rimm`, `figure-drawing-for-children-by-caroline-hunt-rimmer-1893`,
  `figure-drawing-for-children-by-caroline-hunt-rimmer-1893_202611`).
- Vernon Blake, *Drawing for children and others* — 3 identifiers
  (`drawingforchildr00blak` 1927, `b1597901` 1927, `drawingforchildr0000vern` / `drawingforchildr0000vern_e5r1` 1946 reprint).
- Horace Grant, *Drawing for Young Children* — 2 identifiers
  (`drawingforyoung00grangoog` 1838, `drawingforyoung01grangoog` 1841).
- *How to Draw Manga* Vol. 1 — 3+ uploads (`HowToDrawManga1A`,
  `HowToDrawMangaUltimateMangaLessonsVol.1DrawingMadeEasyDecrypted`, `HowToDrawManga142NotComplete`
  [Vols 1–42 bundle, marked "Not Complete"]).
- Solomon, *The practice of oil painting* — search year 1910 vs metadata date 1911 (same item,
  `practiceoilpain00sologoog`); year discrepancy noted, not a duplicate.
- *Landscape painting and modern Dutch artists* (Greenshields, 1906) — 2 identifiers
  (`cu31924016785804`, `landscapepaintin00greerich`).

### Gaps — what was looked for but could not be verified

1. **Year-filtered watercolour query blocked by rate limit.** The query
   `title:(watercolour OR watercolor) AND year:[* TO 1928]` and the query
   `title:(cartoon) AND year:[* TO 1928]` both failed with archive.org HTTP 429
   ("exceeded the maximum number of requests") at 12:35 UTC after 20 successful
   `browser.open` calls. Pre-1929 watercolour-technique books are therefore
   under-covered in this slice: the unfiltered watercolour query (1,208 hits) was
   dominated by post-1929 books and exhibition catalogues, and only Hatton (1853,
   #6) made the top 30. A re-run after a cooldown should page the year-filtered
   watercolour query.
2. **`_djvu.txt` not individually verified for top-30 items #2, #6, #9–#11, #14–#28, #30.**
   Only 8 items were metadata-checked (all 8 confirmed). The rest are marked
   "likely" — same scan families (Google Books / Getty / BPL / LoC), but a reader
   must confirm each file at `https://archive.org/download/<id>/<id>_djvu.txt`
   before counting it as fast-readable.
3. **Manga/anime + digital drawing: almost no public-domain teaching books exist.**
   Title searches return manga *comics* (30,051 hits, nearly all in-copyright
   series/chapters) and modern how-to-draw-manga books (1999–2016, in copyright,
   e.g. `howtodrawmanga00coop` 2002, `manganowhowtodra0000spar` 2014). Digital
   drawing is likewise modern only (`photoshoppainter0000thre` 2005,
   `digitalpaintingf0000becc` 2012, `digitaldrawingfo0000matt` 2016,
   `Creative_Photoshop_Digital_Illustration_and_Art_Techniques` 2007). These
   topics cannot be filled from public-domain archive.org books; they need
   in-copyright controlled-lending items or other sources — NOT claimed here.
4. **Clothing/folds (drapery) as a *drawing-teaching* topic is thin.**
   The drapery/costume query (2,515 hits) returned mostly costume *history*
   (Racinet, Ferrario, Quicherat, Heuzey), dressmaking/cutting
   (`practicaldrapery00lark` 1897 — drapery cutting, not drawing folds) and
   theatre costume. No dedicated pre-1929 "drawing drapery/folds" manual was
   found in the first 50 rows; folds are taught inside figure-drawing books
   (e.g. #1 Cipriani, #21 Rimmer) instead. Pages 2+ not examined.
5. **Acrylic technique: no pre-1929 books possible** (acrylic paint is a
   1940s+ medium). The acrylic query returned materials-science/patent noise;
   only `creativewayswith0000broo_p1z0` (Brooks, *Creative ways with acrylic
   painting*, 1974, in copyright) is on-topic.
6. **Children's illustration as a distinct topic is thin on archive.org.**
   The children's query returned only 29 hits, mostly ERIC research papers
   about children's drawing (not teaching books). Genuine teaching books found:
   Rimmer 1893, Grant 1838/1841, Blake 1927, Shimer 1990 (in copyright).
7. **Pages 2+ of every query not examined.** All counts above rest on the first
   50 rows per query. Deeper paging (and subject-field searches, e.g.
   `subject:(drawing)` + `year:[* TO 1928]`) will add more PD titles, but the
   slice total is realistically in the low hundreds, not thousands.
8. **Item #29 year/author unknown** (`cartooning-caricature-and-animation-made-easy`) —
   metadata not checked; do not use until verified.
9. **OCR quality caveat:** the oldest items (1668, 1792–1797) have 18th-century
   spelling/long-s typography; their `_djvu.txt` layers will be rough and the
   books are largely plate-based — visual page reading will be needed alongside
   the text layer (same caveat as scanned-only books, even though a text file exists).
---

## Slice: figure drawing, anatomy, perspective, composition, proportion, gesture, portrait/head/hands

**Scout date:** 2026-12-02. **Source:** archive.org only (advancedsearch API + direct `_djvu.txt` URL opens). No Scribd, no lesson files.

### Counts (this slice)

| Measure | Count |
|---|---|
| Advancedsearch queries run | 8 (title:"figure drawing" pp. 1–2; title:anatomy + drawing/artist; title:perspective [too broad]; title:"perspective drawing"/"practical perspective"/"perspective for artists"; title:"portrait drawing"/"drawing the head"/"drawing hands"; title:"gesture drawing"/"figure composition"/"human proportion"; subject:"life drawing"; title:composition + subject:drawing) |
| Result rows examined (first 50 per query) | ~360 rows across the 8 queries (100 figure-drawing, 50 anatomy, 50 perspective-title, 16 perspective-drawing, 29 head/hands, 11 gesture/proportion, 50 life-drawing-subject, 36 composition) |
| Distinct on-topic teaching books identified in this slice (after de-duplication, best estimate) | ~150–250 distinct titles across all rights statuses; **~25–40 distinct public-domain titles with a verified-or-likely full-text layer** (see honest-count note below) |
| Of those, in the ranked top 30 below | 30 |
| `_djvu.txt` verified present by DIRECT OPEN of `https://archive.org/download/<id>/<id>_djvu.txt` (real OCR text read, title page confirmed) | **18 verified** |
| `_djvu.txt` check FAILED (404 at the standard URL = no full-text file under that name) | 4 (see Gaps: Hartley NLM item, Cole 1921 user upload, Dow Composition 1913, Hamm Head and Figure) |
| `_djvu.txt` check outcome UNKNOWN / access-denied | 2 (Loomis Head & Hands — network error, outcome unknown; Cole Perspective for Artists 1976 reprint — HTTP 401, controlled-lending restricted) |
| Scanned-images-only (no `_djvu.txt` at the standard URL) | 4 confirmed (the four 404s above); user-uploaded modern books (Loomis, Hogarth, Hampton, Hamm) are PDF/scan-only in practice even where not individually checked |
| Public-domain (pre-1929) in the top 30 | 22 of 30 (all 18 verified items are PD; the other 4 PD items are the unverified ones) |
| In-copyright modern items in the top 30 (listed for completeness, NOT usable as free text) | 8 (Loomis ×2, Hogarth, Hampton, Hamm, Smith 1984, Kramer 1972, Peraro 1931) |
| Duplicate identifiers found (same book under 2+ identifiers) | ~35 duplicate identifiers across ~12 titles (see Duplicates) |
| Not found / unreadable / off-topic rows in the ~360 examined | ~200 rows off-topic or unusable for this slice (medical anatomy papers, novels, ERIC reports, tapas webcomics in the "life drawing" subject search, art-history/exhibition catalogues, unrelated "perspective" hits — title:perspective alone returned 26,027, almost all non-drawing) — excluded, not padded |

**Honest distinct-count note for the track total:** the raw `numFound` figures are inflated
(title:"figure drawing" = 227; title:anatomy + drawing/artist = 221; title:perspective = 26,027;
subject:"life drawing" = 357 — mostly noise). After de-duplication and removing off-topic,
in-copyright lending-only and user-uploaded pirated copies, the REAL distinct,
on-topic, public-domain, full-text teaching-book count in this slice is **~25–40 titles**,
of which **18 are verified _djvu.txt here**. The 30,000 overall target cannot be met from
this slice: figure/anatomy/perspective/composition/proportion/gesture/head/hands on
archive.org yields at most a few hundred distinct titles in total, and only a few dozen
public-domain ones with a verified text layer. Pages 3+ of the figure-drawing and anatomy
queries were not examined and may add a few dozen more, but not thousands.

### Ranked top 30 (this slice)

Ranked by teaching value × verified full-text × public-domain status. `_djvu.txt` = verified
by direct open unless marked otherwise. Rights: PD = public domain (pre-1929, US);
IC = in-copyright (borrow-only / user upload, do not treat as free text).

| # | Identifier | Title | Author | Year | _djvu.txt | Rights | Teaching notes |
|---|---|---|---|---|---|---|---|
| 1 | `constructiveanat00briduoft` | Constructive Anatomy | George B. Bridgman | 1920 | YES | PD | Core construction: masses, wedging, planes; hand/wrist chapters. Highest-value anatomy text in the slice. OCR is noisy but readable. |
| 2 | `figureconstructi0000alon_r3j8` | Figure Construction: A Brief Treatise on Drawing the Human Figure | Alon Bement (intro by Arthur Wesley Dow) | 1921 | YES | PD | 30 lessons; action via two curves, timed 4-minute drawings, whole-figure-first method. Gesture/construction classic. |
| 3 | `figuredrawingcom00hatt` | Figure Drawing and Composition | Richard G. Hatton | 1895 | YES | PD | Full course: pose/gesture, proportion, head, trunk, arm, hand; composition chapters. Best single PD figure+composition volume. |
| 4 | `practicalartanat00lutz` | Practical Art Anatomy | Edwin George Lutz | 1918 | YES | PD | Systematic skeleton → muscles, trunk/head/limbs; ~19,400 OCR lines. Best PD muscle-by-muscle reference. |
| 5 | `studiesofhumanfi00ellwuoft` | Studies of the Human Figure, with some notes on drawing and anatomy | G. Montague Ellwood & Francis R. Yerbury | 1918 | YES | PD | Photo-based life study, anatomy-from-casts method, proportion from photographs. |
| 6 | `artoffiguredrawi00weig` | The Art of Figure Drawing | Charles H. Weigall | 1852 | YES | PD | Line control, 8-heads proportion scale, arm/hand measures. Early but sound proportion rules. |
| 7 | `aguidetofigured00hickgoog` | A Guide to Figure Drawing | George Edgar Hicks | 1853 | YES | PD | Outline, light/shade, proportion, features, figure, living model. Google Books PD scan. |
| 8 | `anartistictreat00warrgoog` | An Artistic Treatise on the Human Figure (Proportion, Color, and Composition) | Henry Warren | 1881 | YES | PD | Proportion + composition + colour in one short book; Putnam's Art Hand-Books series. |
| 9 | `freehanddrawingg00arts` | Free-hand Drawing: a guide to ornamental, figure, and landscape drawing | An Art Student | 1868 | YES | PD | Line power, shading, figure section; good beginner foundations. OCR ~6,100 lines. |
| 10 | `b22016752` | The Science of Drawing, Part III: The Human Figure | Frank Howard | 1839 (title page 1840) | YES | PD | Characteristic form, balance/motion, trunk/arms/hands/legs/head; Egyptian/Greek proportion history. Wellcome Library scan. |
| 11 | `figuredrawingfor00rimm` | Figure Drawing for Children | Caroline Hunt Rimmer | 1893 | YES | PD | Child-figure proportions (5 heads), single-line action figures, foreshortening + composition. Only PD child-proportion book found. |
| 12 | `b33543756` | An Illustration of the Human Head (beauty and proportion of its external form) | Mary Baldwin Williamson | 1834 | YES | PD | Head-only: skull bones, face muscles, expression, age/sex differences. Earliest head-proportion book in the slice. |
| 13 | `gri_33125010911010` | The Artist's Vade Mecum (whole art of drawing, 100 plates) | Robert Sayer | 1762 | YES | PD | Face/head/hands/feet proportions (10 faces, 8 heads), feature placement, anatomy, composition. Getty scan; oldest item in the slice. |
| 14 | `elementarylinear00warr` | Elementary Linear Perspective of Form and Shadow | S. Edward Warren | 1891 | YES | PD | Vanishing points, projections, shadows, aerial perspective, reflections; 100+ worked problems. Best PD perspective textbook found. |
| 15 | `practicalgeomet00bradgoog` | Practical Geometry, Linear Perspective, and Projection | Thomas Bradley | 1834 | YES | PD | Geometry + linear/isometrical perspective + shadows for artists/architects; 33,000+ OCR lines. Google Books PD scan. |
| 16 | `cihm_80089` | How to Teach Drawing (teacher's manual; figure-drawing lessons) | The Prang Company | 1914 | YES | PD | Classroom figure-drawing lessons + glossary + colour theory. Note: microfilm source, pp. 31–32 missing. |
| 17 | `bwb_W8-BNZ-497` | Animal Drawing and Anatomy | Edwin Noble | 1928 | YES | PD (pre-1929) | Animal anatomy (sheep, horse, cow, dog, birds); adjacent to this slice — figure-anatomy method transfers, but it is animal, not human figure. |
| 18 | `anatomyandart00fletgoog` | Anatomy and Art (annual address) | Robert Fletcher | 1895 | YES | PD | Short essay, not a course: history of anatomy in art, Ruskin/Leonardo debate. Useful context only. |
| 19 | `perspectiveforar00cole` | Perspective for Artists | Rex Vicat Cole | 1976 (reprint; orig. 1921) | NOT VERIFIED — HTTP 401 | PD (orig. 1921) | Controlled-lending copy; _djvu.txt not publicly downloadable. The 1921 original is PD but this copy is access-restricted. |
| 20 | `perspective-for-artists-by-rex-vicat-cole` | Perspective for Artists by Rex Vicat Cole | Rex Vicat Cole | 1921 | NO (404) | PD | User upload; scanned-images/PDF only, no _djvu.txt at the standard URL. Same book as #19, different copy. |
| 21 | `composition_202112` | Composition | Arthur Wesley Dow | 1913 | NO (404) | PD | The composition classic — but this copy has no _djvu.txt at the standard URL; visual/scanned read only unless another copy is found. |
| 22 | `03710490R.nlm.nih.gov` | Anatomy in Art: a practical text book for the art student (laws of proportion) | Jonathan Scott Hartley | 1891 | NOT VERIFIED (404) | PD | NLM scan; _djvu.txt absent at the standard URL (NLM items use different file naming). Text layer unverified. |
| 23 | `andrew-loomis-drawing-the-head-hands` | Drawing the Head & Hands | Andrew Loomis | 1956 | UNKNOWN (network error on check) | IC | Head/hands classic; user upload, almost certainly PDF/scan-only. One of ~10 duplicate Loomis Head & Hands uploads. |
| 24 | `figuredrawingfor0000andr_z7w8` | Figure Drawing for All It's Worth | Andrew Loomis | 1944 | NOT VERIFIED | IC | Controlled-lending scan; _djvu.txt not verified as publicly downloadable. Do not treat as free text. |
| 25 | `drawing-the-head-and-figure-by-jack-hamm` | Drawing the Head and Figure | Jack Hamm | 1982 (ed.) | NO (404) | IC | User upload; no _djvu.txt. Head/figure construction, but in-copyright and scan-only. |
| 26 | `drawing-dynamic-hands-by-burne-hogarth` | Drawing Dynamic Hands | Burne Hogarth | 1988 | NOT VERIFIED | IC | Hands specialist; one of ~5 duplicate Hogarth hands uploads. In-copyright, scan-only in practice. |
| 27 | `figure-drawing-design-and-invention-1` (also `michael-hampton-figure-drawing-design-and-invention-1_202508`, `733633933-copia-traducida-...`) | Figure Drawing: Design and Invention | Michael Hampton | 2009/2010 | NOT VERIFIED | IC | Modern gesture/design standard; multiple user uploads (incl. a Spanish translation copy). In-copyright, scan-only. |
| 28 | `anatomyperspecti0000smit` | Anatomy, Perspective and Composition for the Artist | Stan Smith | 1984 | NOT VERIFIED | IC | All three slice topics in one modern volume; controlled-lending copy. In-copyright. |
| 29 | `humananatomyfigu0000unse` | Human Anatomy & Figure Drawing | Jack Kramer | 1972 | NOT VERIFIED | IC | Structure + form integration; lending copy. In-copyright. |
| 30 | `bwb_P8-ASE-211` | Anatomy and Drawing | Victor Peraro | 1931 | NOT VERIFIED | IC (post-1928) | Just past the PD cutoff; in-copyright. Listed only because it is the closest PD-adjacent anatomy title. |

### Duplicates found (same book, multiple identifiers — do NOT count twice)

- **Loomis, Drawing the Head & Hands (1956):** ≥10 identifiers — `andrew-loomis-drawing-the-head-hands`, `andrew-loomis-drawing-the-head-and-hands`, `andrew-loomis-drawing-the-head-and-hands_202307`, `..._202212`, `..._202312`, `..._202209`, `Andrew_Loomis_Drawing_the_Head_and_Hands`, `AndrewLoomisDrawingTheHeadAndHands`, `drawing-the-head-and-hands-by-andrew-loomis_202611`, `drawingtheheadandhandsandrewloomis_201912`, `andrew-loomis-drawing-heads-and-hands`, `drawing-the-head-and-hands-by-andrew-loomis`.
- **Hampton, Figure Drawing: Design and Invention:** ≥5 identifiers (incl. `figure-drawing-design-and-invention-pdfdrive`, `...-1`, `..._202508`, `..._202609`, `733633933-copia-traducida-...` Spanish translation).
- **Hogarth, Drawing Dynamic Hands:** ≥5 identifiers (`drawing-dynamic-hands-by-burne-hogarth`, `BurneHogarthDrawingDynamicHands`, `burne-hogarth-drawing-dynamic-hands_202606`, `drawingdynamicha0000hoga`, `Drawing_Dynamic_Hands_Burne_Hogarth_English`, plus `micro_IA41153411_0278`).
- **Cole, Perspective for Artists:** ≥3 identifiers (`perspectiveforar00cole`, `perspective-for-artists-by-rex-vicat-cole`, plus a 1976-dated lending copy).
- **Goldstein, Figure Drawing: Structure, Anatomy, and Expressive Design:** ≥3 identifiers/editions (`figuredrawingstr0000gold`, `figuredrawingstr0000gold_y3k2`, `figuredrawingstr0000gold_v6d1`, `figuredrawingstr0000nath`).
- **Loomis, Figure Drawing for All It's Worth:** ≥3 identifiers (`figuredrawingfor0000andr_z7w8`, `andrew-loomis-figure-drawing-for-all-its-worth`, `drawinghumanfigu0000unse_x3h5`).
- **Hatton, Figure Drawing:** 1965-dated `figuredrawing00hatt` vs 1895 `figuredrawingcom00hatt` (different works — figure drawing vs figure drawing + composition; not counted as the same book, but easy to confuse).
- **Caligor, A New Approach to Figure Drawing:** 2 identifiers (`newapproachtofig0000cali`, `newapproachtofig0000leop`).
- **Gallwey, An Introduction to Drawing Animals:** ≥5 identifiers/editions (1994/1996/2002/2004 + ISBN copy) — animal slice overlap, not counted in this slice's total.
- **Bradley, Practical Geometry, Linear Perspective:** 3 identifiers (`bub_gb_I7ztypF_9asC`, `practicalgeomet01bradgoog`, `practicalgeomet00bradgoog`) — same 1834 work, Google Books variants.
- **Bridgman, Drawing the Draped Figure:** 2 identifiers (`drawing-the-draped-figure-by-george-b.-bridgman`, `drawing-the-draped-figure-by-george-b.-bridgman_202611`).

### Gaps: what was looked for but could not be verified (exact reason)

1. **Loomis Head & Hands `_djvu.txt`** — `andrew-loomis-drawing-the-head-hands`: the direct `_djvu.txt` open failed with a network error (no HTTP status), so existence is UNKNOWN, not confirmed absent. User uploads of this book are normally PDF-only; re-check via the metadata API (`archive.org/metadata/<id>`) before any reading plan.
2. **Cole Perspective for Artists (1976 reprint)** — `perspectiveforar00cole`: `_djvu.txt` open returned HTTP 401 (access rejected). This is a controlled-digital-lending copy; the text file exists in the item but is not publicly downloadable. The 1921 original is PD, but this copy cannot be read as free text.
3. **Hartley, Anatomy in Art (1891)** — `03710490R.nlm.nih.gov`: `_djvu.txt` returned HTTP 404. NLM (National Library of Medicine) items do not use the standard `<id>_djvu.txt` name; the item may have a differently-named text file (e.g. `_text.txt`) that was not checked. Needs a metadata-API file listing.
4. **Dow, Composition (1913)** — `composition_202112`: `_djvu.txt` returned HTTP 404. No full-text file at the standard URL; the item is readable only as page scans unless another copy (e.g. `compositionunder0000dowa`, the 2007 reprint — in-copyright) is used.
5. **Hamm, Drawing the Head and Figure** — `drawing-the-head-and-figure-by-jack-hamm`: `_djvu.txt` returned HTTP 404. No text layer at the standard URL.
6. **Cole Perspective for Artists (1921 user upload)** — `perspective-for-artists-by-rex-vicat-cole`: `_djvu.txt` returned HTTP 404. Scan/PDF only.
7. **Gesture drawing as its own topic:** no dedicated pre-1929 gesture-drawing book was found — `title:(gesture drawing)` returned 0 usable hits; gesture is covered inside Bement (#2), Hatton (#3) and Hampton (#27, in-copyright), not as a standalone PD title.
8. **Pages 3+ of the figure-drawing (227 hits) and anatomy (221 hits) queries were not examined** — a few dozen further distinct titles may exist there, but the first 100 rows already show heavy duplication (same titles re-appearing), so the upside is small.
9. **`title:(perspective)` (26,027 hits) was unusable** — the word is dominated by non-art senses (sociology, health, economics). Only the narrow `title:(perspective drawing)` / `title:(practical perspective)` query (16 hits) was usable for this slice.
10. **`subject:(life drawing)` (357 hits) was mostly noise** — dominated by tapas.io webcomics with "drawing" in the subject; only a handful of real life-drawing books, already covered by the title queries.
11. **No Arabic-language figure/anatomy/perspective teaching books were found in this slice's queries** — all queries were English-title based; an Arabic-title search was not run.
12. **In-copyright modern standards (Loomis, Hogarth, Hampton, Goldstein, Huston, Smith) are present on archive.org only as lending-restricted or user-uploaded copies** — their `_djvu.txt` files were not verified as publicly readable, and they must not be treated as free-text sources for the teaching program without a rights check.
