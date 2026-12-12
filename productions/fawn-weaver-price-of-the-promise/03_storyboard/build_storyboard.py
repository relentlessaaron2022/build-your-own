"""Builds storyboard.csv / storyboard.md from BEATS. Times come from each chapter's
narration word count at 140 wpm, split evenly across that chapter's beats.
Visual codes:
  DOC   real court-record page, quote highlighted (public record)
  GFX   chart / motion typography made in-house
  BL    Blender illustration, labeled ILLUSTRATION on screen where it could be mistaken for real
  PHOTO licensed photo (Commons / public domain); TBD until license logged
  TYPE  title / chapter / quote card
No AI-generated likeness of any real person. No mugshots unless officially released and licensed."""
import csv, re, os
H = os.path.dirname(os.path.abspath(__file__))
WPM = 146  # natural documentary read; 1,398 words ≈ 9:35 of voice
B = {}  # chapter -> list of (cue, visual, code, rights/notes)
B['COLD OPEN'] = [
 ("(music in, 2s black)", "Black. Single line of type: 'Friday. December 4, 2026.'", 'TYPE', 'in-house'),
 ("On a Friday afternoon…", "Slow push across an airport concourse at dusk, no signage readable", 'BL', 'illustration; generic terminal'),
 ("…taken into custody.", "Departure board flickers; one row goes dark", 'BL', 'illustration'),
 ("That evening, her husband…", "Map: Dallas pin, line drawn to Eatonton, GA pin", 'GFX', 'map from public-domain data'),
 ("Three days later…", "Federal courthouse, Lower Manhattan, exterior", 'PHOTO', 'Commons TBD'),
 ("Six counts each.", "Indictment caption page: 'UNITED STATES v. FAWN WEAVER and KEITH WEAVER', count list types on", 'DOC', 'IND p.1'),
 ("The government says…", "Kinetic type: THE STORY WAS REAL. / THE NUMBERS WERE NOT. (attributed: 'per the indictment')", 'TYPE', 'IND ¶1'),
 ("Her lawyer says…", "Quote card: \"We say absolutely not guilty.\" — Russell Wilson, attorney for Fawn Weaver", 'TYPE', 'FOX4'),
 ("This is Relentless Times.", "Main title: RELENTLESS TIMES presents / FAWN WEAVER / THE PRICE OF THE PROMISE", 'TYPE', 'in-house'),
]
B['CHAPTER ONE — THE PROMISE'] = [
 ("(chapter card)", "Chapter 1 — THE PROMISE", 'TYPE', 'in-house'),
 ("In June 2016…", "Newspaper-style card: date + headline text of the 2016 story, credited, no Times masthead art", 'TYPE', 'headline text only'),
 ("Nathan 'Nearest' Green…", "Moore County hills at dawn, mist over a creek", 'BL', 'illustration'),
 ("…taught a young Jack Daniel", "Lynchburg town square or Jack Daniel Distillery exterior", 'PHOTO', 'Commons TBD'),
 ("Fawn Weaver read it…", "Archive boxes, ledgers, a hand-labeled folder: 'GREEN'", 'BL', 'illustration'),
 ("…ten thousand documents", "Counter type: 10,000+ DOCUMENTS AND ARTIFACTS (her figure, labeled 'she says')", 'GFX', 'attributed'),
 ("By the end of that year…", "Org card: Fawn Weaver CEO · Keith Weaver President & COO · founded late 2016", 'GFX', 'IND ¶¶1–2'),
 ("Uncle Nearest.", "Bottle silhouette on black, rim-lit, no label art", 'BL', 'illustration; avoids trademark artwork'),
 ("For more than a century…", "Old distillery ledger page turning, name blank, then a name written in", 'BL', 'illustration'),
 ("Nothing in this case disputes…", "Type: THE HISTORY IS NOT ON TRIAL. / THE MONEY IS.", 'TYPE', 'in-house'),
]
B['CHAPTER TWO — THE RISE'] = [
 ("(chapter card)", "Chapter 2 — THE RISE", 'TYPE', 'in-house'),
 ("The company called itself…", "Quote in caps: 'FASTEST-GROWING AMERICAN WHISKEY BRAND IN U.S. HISTORY' with tag: company's own claim", 'TYPE', 'IND ¶2'),
 ("Investors believed it.", "Funding ladder graphic: Seed 2016 → 5 raises → 2024", 'GFX', 'IND ¶2'),
 ("She became one of the most visible…", "Stage lights, empty podium, crowd bokeh", 'BL', 'illustration'),
 ("For a lot of people watching…", "Rickhouse interior, barrels to the ceiling, slow dolly", 'BL', 'illustration'),
 ("And the pitch came with a number.", "Big type: 100%+ GROWTH", 'TYPE', 'in-house'),
 ("In May 2021…", "Email mockup built from indictment quote only, dated 2021-05-11, labeled RECONSTRUCTION FROM INDICTMENT", 'GFX', 'IND ¶5; labeled'),
 ("'…triple digit growth.'", "Bar chart: 10 bars rising, each tagged 'reported'", 'GFX', 'IND ¶5'),
 ("That email went to…", "Map: email line to Manhattan; SDNY label", 'GFX', 'IND ¶24(a)'),
 ("…brought in New York.", "Indictment p.12, overt act (a) highlighted", 'DOC', 'IND p.12'),
]
B['CHAPTER THREE — THE NUMBERS'] = [
 ("(chapter card)", "Chapter 3 — THE NUMBERS", 'TYPE', 'in-house'),
 ("According to the indictment…", "Indictment p.2, June 2018 quote highlighted", 'DOC', 'IND p.2'),
 ("'…explaining poor sales figures…'", "Quote card, slow push", 'TYPE', 'IND ¶3'),
 ("Prosecutors allege…", "Name card: Michael Senzaki, former CFO (no photo)", 'GFX', 'IND ¶4'),
 ("They describe three methods.", "Three-panel card: OPEN ORDERS · BARREL LOANS · SHIFTED QUARTERS", 'GFX', 'IND ¶4'),
 ("Count orders that were never firm…", "Order slips stacking, stamped OPEN; dollar figure ticks up anyway", 'GFX', 'IND ¶4(a)'),
 ("Sell barrels with a promise…", "Animated loop: barrel out → cash in → barrel back + interest; label LOAN vs SALES", 'GFX', 'IND ¶4(b)'),
 ("Move days between quarters.", "Calendar: July 1 and 2 slide back across the Q2 line", 'GFX', 'IND ¶4(c)'),
 ("'add 7/1 and 7/2 into Q2.'", "Text-message card built from quote, labeled RECONSTRUCTION FROM INDICTMENT", 'GFX', 'IND ¶4(c)'),
 ("Her 2022 year-end report…", "Type: '$100 MILLION IN REVENUE' — first five years (claim)", 'TYPE', 'IND ¶5'),
 ("The indictment calls that target…", "Indictment p.4, 'pipe dream' highlighted", 'DOC', 'IND p.4'),
 ("By 2023, the gap was wide.", "Two bars: $25M internal vs $77M reported, gap fills red", 'GFX', 'IND ¶6'),
 ("When employees asked…", "Ledger column 'receivables' fills, then fades to outline", 'GFX', 'IND ¶6'),
]
B['CHAPTER FOUR — THE LENDER'] = [
 ("(chapter card)", "Chapter 4 — THE LENDER", 'TYPE', 'in-house'),
 ("In July 2022…", "Loan meter: $55M (2022) climbs past $100M (end 2023)", 'GFX', 'IND ¶8'),
 ("Much of it backed by barrels…", "Barrels with collateral tags, slow pan", 'BL', 'illustration'),
 ("The lender required…", "Contract clause card: 'independent review of its 2022 year-end balance sheet'", 'DOC', 'IND p.5'),
 ("…at least 16 million dollars in barrels.", "Barrel grid: $16M promised; only a few fill in", 'GFX', 'IND ¶9'),
 ("In December 2023…", "Conference room at night, empty chairs", 'BL', 'illustration'),
 ("…more than 250,000 cases.", "Counter: 250,000 CASES — label: 'a goal, prosecutors say, not an order'", 'GFX', 'IND ¶10'),
 ("On New Year's Eve…", "Clock to midnight; envelope slides onto a desk", 'BL', 'illustration'),
 ("…forged by Senzaki…", "Indictment p.6, forged review passage highlighted (firm unnamed)", 'DOC', 'IND p.6'),
 ("In January 2024…", "Stamp animation: DEFAULT — January 2024", 'GFX', 'IND ¶10'),
 ("There is another side…", "Type: THE RECEIVER'S VIEW", 'TYPE', 'MCO'),
 ("twenty-eight drawdowns…", "28 tiles fill one by one; total ticks to ~$67M; each tagged 'signed: Senzaki'", 'GFX', 'MCO 2026-07-08'),
]
B['CHAPTER FIVE — THE TWENTY MILLION'] = [
 ("(chapter card)", "Chapter 5 — THE TWENTY MILLION", 'TYPE', 'in-house'),
 ("By mid-2024…", "Gap graphic: -$37M", 'GFX', 'IND ¶11'),
 ("…Quill and Cask…", "Entity diagram: Uncle Nearest ⇄ Quill and Cask (controlled by the Weavers, per IND)", 'GFX', 'IND ¶12'),
 ("About 23.4 million dollars…", "Counter: $23.4M — stamped 'NO ACTUAL REVENUE (alleged)'", 'GFX', 'IND ¶12'),
 ("Then four investors…", "Four silhouettes, sham contract pages", 'GFX', 'IND ¶13'),
 ("…did not exist.", "Indictment p.7, 'That legal entity did not exist' highlighted", 'DOC', 'IND p.7'),
 ("Early in 2025…", "Two bars: $81M told vs ~$35M actual (2024)", 'GFX', 'IND ¶14'),
 ("Then came a new investor…", "Type: INVESTOR-1 (unnamed in court papers)", 'TYPE', 'IND ¶15'),
 ("…glass from Mexico before tariffs…", "Glass bottles on a line, amber light", 'BL', 'illustration'),
 ("On January 30, 2025…", "Bank-account card: new 'Uncle Nearest, Inc.' account; Finance SVP access ✕", 'GFX', 'IND ¶17'),
 ("The twenty million landed.", "Money-flow animation: $20M → new account → Grant Sidney", 'GFX', 'IND ¶17'),
 ("Weeks later, they offered…", "Offer card: $7.5M + $10M every 60 days", 'GFX', 'IND ¶18'),
 ("…the money was their own.", "Indictment p.9 passage highlighted", 'DOC', 'IND p.9'),
]
B['CHAPTER SIX — THE COURT'] = [
 ("(chapter card)", "Chapter 6 — THE COURT", 'TYPE', 'in-house'),
 ("In July 2025, Farm Credit sued…", "Case caption card: Farm Credit Mid-America v. Uncle Nearest, No. 4:25-cv-38", 'DOC', 'ORD p.1'),
 ("In August…receivership.", "Type: RECEIVERSHIP — August 2025 · ~$128M owed", 'GFX', 'IND ¶20'),
 ("…most equity investors lost…", "Cap-table pie draining to zero", 'GFX', 'IND ¶20'),
 ("In February 2026…", "Federal courthouse exterior, Winchester, Tennessee (or generic)", 'PHOTO', 'Commons TBD / BL fallback'),
 ("…'snatched'…", "Order page with 'snatched' highlighted", 'DOC', 'ORD'),
 ("Her side calls Grant Sidney…", "Flow arrows reverse: Grant Sidney → Uncle Nearest accounts, labeled 'her account'", 'GFX', 'ORD; fawnweaver.com'),
 ("The judge was not persuaded.", "Order p.23, credibility passage highlighted", 'DOC', 'ORD p.23'),
 ("'…irrespective of its relation to the truth.'", "Quote card — Judge Charles E. Atchley Jr., May 26, 2026", 'TYPE', 'ORD p.23'),
 ("The court expanded…", "Org chart: Grant Sidney (largest shareholder) pulled inside receivership box", 'GFX', 'ORD; TheGrio'),
 ("In June 2026…removed", "Office door, nameplate removed, light off", 'BL', 'illustration'),
]
B['CHAPTER SEVEN — HER ANSWER'] = [
 ("(chapter card)", "Chapter 7 — HER ANSWER", 'TYPE', 'in-house'),
 ("In court papers, they denied…", "Type: '~$19M inventory reclassified' — the Weavers' position", 'GFX', 'MCO 2026-07-08'),
 ("'no imminent shutdown…'", "Quote card from the Weavers' answer", 'TYPE', 'MCO 2026-07-08'),
 ("They sued Michael Senzaki…", "Case card: Weavers v. Senzaki, Bedford County Chancery Court", 'GFX', 'TheGrio'),
 ("…after he left in October 2024.", "Timeline: Oct 2024 marker 'Senzaki departs'", 'GFX', 'MCO; cfo.com'),
 ("The receiver's own filing…", "Type: ALLEGATIONS IN A CIVIL CASE", 'TYPE', 'MCO'),
 ("Prosecutors answer…", "Timeline: events AFTER Oct 2024 light up: Quill & Cask stock, barrel buyer, $20M", 'GFX', 'IND ¶¶12–17; cfo.com'),
 ("Senzaki pleaded guilty…", "Type: GUILTY PLEA — Nov 30, 2026 · cooperating", 'GFX', 'CBS; MCO'),
 ("'We say absolutely not guilty.'", "Quote card, held 3s", 'TYPE', 'FOX4'),
 ("…presumed innocent.", "Type: PRESUMED INNOCENT UNTIL PROVEN GUILTY", 'TYPE', 'DOJ/MCO'),
]
B['CHAPTER EIGHT — THE PRICE'] = [
 ("(chapter card)", "Chapter 8 — THE PRICE", 'TYPE', 'in-house'),
 ("I have watched a lot of people…", "Rickhouse at golden hour, doors open", 'BL', 'illustration'),
 ("Even in the government's version…", "Type: $35 MILLION IN SALES (2024)", 'GFX', 'IND ¶14'),
 ("So the question is not…", "Split: SOLD WHISKEY ✓ / TOLD THE TRUTH ?", 'TYPE', 'in-house'),
 ("The cost is already real.", "Four type tiles: INVESTORS · A LENDER · EMPLOYEES · A NAME", 'TYPE', 'in-house'),
 ("…printed on a federal indictment.", "Indictment caption, 'Uncle Nearest' highlighted", 'DOC', 'IND p.1'),
 ("The story got her in the room…", "Empty stage, lights dimming one by one", 'BL', 'illustration'),
 ("None of this has been decided.", "Scales silhouette, still", 'BL', 'illustration'),
 ("…what is still unanswered.", "Three columns: KNOWN · ALLEGED · UNANSWERED", 'TYPE', 'in-house'),
 ("Relentless Times.", "End card: RELENTLESS TIMES · Executive Producer Relentless Aaron · Sources on screen", 'TYPE', 'in-house'),
]
txt = open(os.path.join(H, '..', '02_script', 'narration_v1_read.md')).read()
words = {}
for ch in re.split(r'\n## ', txt)[1:]:
    t = ch.split('\n', 1); words[t[0].strip()] = len(re.findall(r"[\w'’.-]+", t[1]))
rows, t0, n = [], 0.0, 0
for ch, beats in B.items():
    dur = words[ch] / WPM * 60 + (2 if ch != 'COLD OPEN' else 4)  # + card time
    d = dur / len(beats)
    for cue, vis, code, note in beats:
        n += 1
        rows.append([n, ch, f"{int(t0//60)}:{t0%60:04.1f}", round(d, 1), cue, vis, code, note]); t0 += d
hdr = ['beat', 'chapter', 'start', 'secs', 'narration cue', 'visual', 'type', 'source / rights']
with open(os.path.join(H, 'storyboard.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
from collections import Counter
c = Counter(r[6] for r in rows)
with open(os.path.join(H, 'storyboard.md'), 'w') as f:
    f.write(f"# Storyboard — The Price of the Promise\n\n{len(rows)} beats · runtime {int(t0//60)}:{t0%60:04.1f} · " + ' · '.join(f"{k} {v}" for k, v in sorted(c.items())) + "\n\n")
    f.write('| ' + ' | '.join(hdr) + ' |\n|' + '---|' * len(hdr) + '\n')
    for r in rows: f.write('| ' + ' | '.join(str(x).replace('|', '/') for x in r) + ' |\n')
print(len(rows), 'beats', f"{int(t0//60)}:{t0%60:04.1f}", dict(c))
