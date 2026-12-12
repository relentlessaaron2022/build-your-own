"""Graphics spec for every TYPE / GFX / DOC beat. Durations come from 03_storyboard/storyboard.csv.
python3 beats.py [beat numbers...]  -> renders 05_animation/clips/bNNN.mp4 (all if none given)"""
import csv, os, sys
from concurrent.futures import ProcessPoolExecutor
import rt
from rt import W, H, Title, Chapter, Quote, Kinetic, Counter, Bars, Doc, DocIndex, Flow, Timeline, Tiles, Route, Message, Columns, Calendar, Pie, Quarters, EndCard, Still

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, '04_images', 'documents')
IND = DocIndex(os.path.join(DOCS, 'ind_bbox.html')); ORD = DocIndex(os.path.join(DOCS, 'ord_bbox.html'))
def ind(p): return os.path.join(DOCS, f'ind-{p:02d}.png')
def ordp(p): return os.path.join(DOCS, f'ord-{p:02d}.png')
CH = {'COLD OPEN': None, 'CHAPTER ONE — THE PROMISE': 'Ch. 1 · The Promise', 'CHAPTER TWO — THE RISE': 'Ch. 2 · The Rise',
      'CHAPTER THREE — THE NUMBERS': 'Ch. 3 · The Numbers', 'CHAPTER FOUR — THE LENDER': 'Ch. 4 · The Lender',
      'CHAPTER FIVE — THE TWENTY MILLION': 'Ch. 5 · The Twenty Million', 'CHAPTER SIX — THE COURT': 'Ch. 6 · The Court',
      'CHAPTER SEVEN — HER ANSWER': 'Ch. 7 · Her Answer', 'CHAPTER EIGHT — THE PRICE': 'Ch. 8 · The Price'}
AL = 'Alleged'; PI = 'Per the indictment'

S = {
 1: (Title, dict(lines=[('FRIDAY, DECEMBER 4, 2026', 'date'), ('DALLAS FORT WORTH INTERNATIONAL AIRPORT', 'tiny')])),
 4: (Route, dict(a=('Dallas–Fort Worth', 'Fawn Weaver · Friday afternoon'), b=('Eatonton, Georgia', 'Keith Weaver · Friday evening'), label='Two arrests, one day', note='Sources: CBS News Texas · Moore County Observer')),
 6: (Doc, dict(page_png=ind(1), idx=IND, page=1, phrases=['SEALED INDICTMENT'], label='U.S. v. Fawn Weaver and Keith Weaver · S.D.N.Y. · 26 Cr. 586', zoom=1.6)),
 7: (Kinetic, dict(lines=[('THE STORY WAS REAL.', 'ink'), ('THE NUMBERS WERE NOT.', 'gold')], sub='As alleged in the federal indictment', size=112)),
 8: (Quote, dict(text='We say absolutely not guilty.', attr='Russell Wilson, attorney for Fawn Weaver · via FOX 4', size=84)),
 9: (Title, dict(lines=[('RELENTLESS TIMES PRESENTS', 'kicker'), ('FAWN WEAVER', 'title'), ('THE PRICE OF THE PROMISE', 'sub')])),
 10: (Chapter, dict(n=1, name='The Promise')),
 11: (Title, dict(lines=[('JUNE 25, 2016', 'kicker'), ('“Jack Daniel’s Embraces a Hidden Ingredient:', 'sub'), ('Help From a Slave”', 'sub'), ('FRONT-PAGE HEADLINE · THE NEW YORK TIMES', 'tiny')])),
 15: (Counter, dict(value=10000, fmt='int', suffix='+', label='Documents and artifacts', note='Her figure for her research in Lynchburg', run=(.3, 2.2)), 'Her account'),
 16: (Flow, dict(nodes={'un': (W / 2, 400, 'UNCLE NEAREST, INC.', 'Founded late 2016 · Tennessee', 'gold'), 'f': (W / 2 - 340, 720, 'FAWN WEAVER', 'Chief Executive Officer', 'ink'), 'k': (W / 2 + 340, 720, 'KEITH WEAVER', 'President & COO', 'ink')},
                 edges=[('f', 'un', '', 1.0), ('k', 'un', '', 1.3)], node_times={'un': .2, 'f': .7, 'k': 1.0}, note='Source: Indictment ¶¶1–2', w=480)),
 19: (Kinetic, dict(lines=[('THE HISTORY IS NOT ON TRIAL.', 'ink'), ('THE MONEY IS.', 'gold')], size=104)),
 20: (Chapter, dict(n=2, name='The Rise')),
 21: (Kinetic, dict(lines=[('“FASTEST-GROWING', 'ink'), ('AMERICAN WHISKEY BRAND', 'ink'), ('IN U.S. HISTORY”', 'gold')], sub='The company’s own marketing · Indictment ¶2', size=100, stagger=.3)),
 22: (Columns, dict(cols=[('SEED', 'Late 2016', 'gold'), ('+5 RAISES', '2017 through 2024', 'ink'), ('$250M+', 'Investor and lender capital, as alleged', 'red')], title='The money came in', size=84)),
 25: (Kinetic, dict(lines=[('TRIPLE-DIGIT', 'ink'), ('GROWTH', 'gold')], sub='The pitch', size=150)),
 26: (Message, dict(kind='email', header='MAY 2021  ·  TO: INVESTORS', body='“For the 10th quarter in a row … the Uncle Nearest family has once again delivered triple digit growth.”')),
 27: (Quarters, dict(n=10, label='Ten quarters, as reported to investors', note='Prosecutors say the growth was manufactured · Indictment ¶5')),
 28: (Route, dict(a=('Uncle Nearest', 'Tennessee'), b=('An investor', 'Manhattan · Southern District of New York'), label='The email that set the venue', note='Indictment ¶24(a)')),
 29: (Doc, dict(page_png=ind(12), idx=IND, page=12, phrases=['ten straight quarters of "triple digit growth."'], label='Indictment, p. 12 · Overt act (a)')),
 30: (Chapter, dict(n=3, name='The Numbers')),
 31: (Doc, dict(page_png=ind(2), idx=IND, page=2, phrases=['One of my least favorite things to do is explaining poor sales figures to investors.'], label='Indictment, p. 2')),
 32: (Quote, dict(text='One of my least favorite things to do is explaining poor sales figures to investors.', attr='Fawn Weaver, email, June 2018 · as quoted in the indictment')),
 33: (Title, dict(lines=[('THE CHIEF FINANCIAL OFFICER', 'kicker'), ('MICHAEL SENZAKI', 'title2'), ('CFO of Uncle Nearest until 2024', 'sub'), ('NAMED IN THE INDICTMENT AS A CO-CONSPIRATOR', 'tiny')])),
 34: (Columns, dict(cols=[('OPEN ORDERS', 'Counted as revenue', 'gold'), ('BARREL LOANS', 'Booked as sales', 'gold'), ('SHIFTED QUARTERS', 'Days moved to hit targets', 'gold')], title='Three methods, as alleged', size=58), AL),
 35: (Kinetic, dict(lines=[('OPEN ORDERS', 'ink'), ('≠ REVENUE', 'red')], sub='Senzaki warned it was improper · Indictment ¶4(a)', size=140)),
 36: (Flow, dict(nodes={'un': (520, 500, 'UNCLE NEAREST', '', 'gold'), 'b': (1400, 500, 'BARREL BUYER', '', 'ink')},
                 edges=[('un', 'b', '1 · Barrels sold', .5), ('b', 'un', '2 · Cash in, booked as SALES', 1.6)], title='The barrel buyback',
                 note='3 · Barrels bought back later, plus interest. Prosecutors say that is a loan, not a sale. (Indictment ¶4(b))'), AL),
 37: (Calendar, dict(note='Text message, 2020 · Indictment ¶4(c)'), AL),
 38: (Message, dict(kind='text', header='TEXT MESSAGE  ·  Q2 2020', body='add[] 7/1 and 7/2 into Q2')),
 39: (Kinetic, dict(lines=[('“$100 MILLION', 'ink'), ('IN REVENUE”', 'gold')], sub='2022 year-end report: the first five years combined · Indictment ¶5', size=130)),
 40: (Doc, dict(page_png=ind(4), idx=IND, page=4, phrases=['was a pipe dream.'], label='Indictment, p. 4', zoom=2.1)),
 41: (Bars, dict(items=[('Reported to investors, 2023', 77e6, 'gold', 'As alleged'), ('Internal sales records, 2023', 25e6, 'steel', 'Approximate')], title='2023 revenue', gap='$52M\nGAP', note='Source: Indictment ¶6'), AL),
 42: (Kinetic, dict(lines=[('RECEIVABLES', 'ink'), ('THAT DID NOT EXIST', 'red')], sub='As alleged · Indictment ¶6', size=120)),
 43: (Chapter, dict(n=4, name='The Lender')),
 44: (Counter, dict(value=100e6, start=55e6, label='Farm Credit Mid-America credit line', note='Up to $55M in July 2022 · over $100M by the end of 2023', run=(.6, 3.0))),
 46: (Doc, dict(page_png=ind(5), idx=IND, page=5, phrases=['independent review of its 2022 year-end balance sheet.'], label='Indictment, p. 5 · The loan terms')),
 47: (Tiles, dict(n=16, total=16e6, mode='outline', tile_text='$1M', cols=8, label='Barrels represented as collateral', sub='Uncle Nearest bought only a fraction, prosecutors say.\nThe exact amount is not stated.'), AL),
 49: (Counter, dict(value=250000, fmt='int', label='Cases claimed as committed', note='December 2023 lender meeting\nA goal, prosecutors say, not an order', run=(.3, 2.0)), AL),
 51: (Doc, dict(page_png=ind(6), idx=IND, page=6, phrases=['Senzaki prepared a forged balance sheet'], label='Indictment, p. 6')),
 52: (Kinetic, dict(lines=[('DEFAULT', 'red')], sub='January 2024 · Indictment ¶10', size=220)),
 53: (Kinetic, dict(lines=[('THE RECEIVER’S', 'ink'), ('VIEW', 'gold')], size=140)),
 54: (Tiles, dict(n=28, total=67e6, cols=7, tile_text='SENZAKI', label='Lender drawdowns · July 2022 to August 2023', sub='28 requests. All approved. Each signed by Senzaki alone.', note='“Nearly $67 million,” per the receiver’s counterclaim · a civil allegation')),
 55: (Chapter, dict(n=5, name='The Twenty Million')),
 56: (Counter, dict(value=37e6, label='Revenue shortfall, mid-2024', note='More than $37 million · Indictment ¶11', color=rt.RED), AL),
 57: (Flow, dict(nodes={'un': (540, 520, 'UNCLE NEAREST', '', 'gold'), 'qc': (1380, 520, 'QUILL AND CASK', 'Controlled by the Weavers,\nper the indictment', 'ink')},
                 edges=[('un', 'qc', '“Barrel sales”', .8)], title='The buyer', note='Indictment ¶12'), AL),
 58: (Counter, dict(value=23.4e6, dec=1, label='Barrel sales recorded to Quill and Cask', note='April to September 2024', stamp='No actual revenue'), AL),
 59: (Tiles, dict(n=4, cols=4, tile_text='INVESTOR', label='Four investors', sub='Sold stock from “Quill and Cask, LLC.”\nThe indictment says that company did not exist.'), AL),
 60: (Doc, dict(page_png=ind(7), idx=IND, page=7, phrases=['That legal entity did not exist;'], label='Indictment, p. 7', zoom=2.1)),
 61: (Bars, dict(items=[('Reported to investors, 2024', 81e6, 'gold', 'As alleged'), ('Actual sales, 2024', 35e6, 'steel', 'Approximate · negative adjusted earnings')], title='2024 revenue', gap='$46M\nGAP', note='Source: Indictment ¶14'), AL),
 62: (Kinetic, dict(lines=[('INVESTOR-1', 'gold')], sub='Not named in the court papers', size=170)),
 64: (Title, dict(lines=[('JANUARY 30, 2025', 'kicker'), ('A NEW BANK ACCOUNT', 'title2'), ('The finance executive’s access: cut off', 'sub'), ('INDICTMENT ¶17', 'tiny')]), AL),
 65: (Flow, dict(nodes={'inv': (290, 540, 'INVESTOR-1', 'Convertible notes', 'ink'), 'acct': (W / 2, 540, 'NEW ACCOUNT', '“Uncle Nearest, Inc.”', 'gold'), 'gs': (W - 290, 540, 'GRANT SIDNEY', 'The Weavers’ holding company', 'red')},
                 edges=[('inv', 'acct', '', .6), ('acct', 'gs', 'Nearly all', 2.0)], token='$20M', w=380, note='Indictment ¶17'), AL),
 66: (Columns, dict(cols=[('$7.5M', 'On signing', 'gold'), ('+ $10M', 'Every 60 days', 'gold'), ('“OUR FUNDS”', 'What the lender was told,\nper the indictment', 'red')], title='March 2025 · the forbearance offer', size=72), AL),
 67: (Doc, dict(page_png=ind(9), idx=IND, page=9, phrases=['falsely claimed to the Lender that the funds in the Grant Sidney Account were their own funds.'], label='Indictment, p. 9')),
 68: (Chapter, dict(n=6, name='The Court')),
 69: (Doc, dict(page_png=ordp(1), idx=ORD, page=1, phrases=['FARM CREDIT MID-AMERICA, PCA,'], label='Farm Credit Mid-America v. Uncle Nearest · E.D. Tenn. · No. 4:25-cv-38', zoom=1.7)),
 70: (Title, dict(lines=[('AUGUST 2025', 'kicker'), ('RECEIVERSHIP', 'title'), ('About $128 million owed to the lender', 'sub'), ('INDICTMENT ¶20', 'tiny')])),
 71: (Pie, dict(label='Equity investors', note='Most lost the full value of their investments, prosecutors say')),
 73: (Doc, dict(page_png=ordp(28), idx=ORD, page=28, phrases=['she did not want the funds to be “snatched” by Farm Credit'], label='Court order, May 26, 2026 · citing the Feb. 9 hearing')),
 74: (Flow, dict(nodes={'gs': (560, 540, 'GRANT SIDNEY', '', 'gold'), 'un': (1360, 540, 'UNCLE NEAREST', 'Company accounts', 'ink')},
                 edges=[('gs', 'un', 'Disbursed over months', .8)], title='Her account: a temporary pass-through', note='Court records show the money later flowing to Uncle Nearest accounts'), 'Her position'),
 75: (Doc, dict(page_png=ordp(24), idx=ORD, page=24, phrases=['guided by the story she believes best serves her personal interests, irrespective of its relation to the truth.'], label='Court order, May 26, 2026 · Judge Charles E. Atchley Jr.')),
 76: (Quote, dict(text='…guided by the story she believes best serves her personal interests, irrespective of its relation to the truth.', attr='Judge Charles E. Atchley Jr., U.S. District Court, E.D. Tenn. · May 26, 2026')),
 77: (Flow, dict(nodes={'un': (690, 560, 'UNCLE NEAREST', 'In receivership since Aug. 2025', 'ink'), 'gs': (1230, 560, 'GRANT SIDNEY, INC.', 'Largest shareholder', 'gold')},
                 edges=[], container=(400, 410, 1520, 720, 'Receivership', 1.4), node_times={'un': .2, 'gs': .8}, w=460, note='Expanded by court order, May 26, 2026')),
 79: (Chapter, dict(n=7, name='Her Answer')),
 80: (Counter, dict(value=19.25e6, dec=0, label='Inventory the lender reclassified', note='About $19 million · the Weavers’ position in their court answer'), 'Their position'),
 81: (Quote, dict(text='No imminent shutdown, missed payroll, or inability to operate existed at the time of filing.', attr='The Weavers’ answer, Farm Credit v. Uncle Nearest · via Moore County Observer')),
 82: (Title, dict(lines=[('BEDFORD COUNTY CHANCERY COURT', 'kicker'), ('WEAVERS v. SENZAKI', 'title2'), ('Fraud · forgery · breach of fiduciary duty · defamation', 'sub'), ('THEIR CLAIMS ARE UNPROVEN', 'tiny')])),
 83: (Timeline, dict(events=[('2018', 'Alleged manipulation begins', 'n'), ('JUL 2022', 'Lender deal signed', 'n'), ('DEC 2023', 'Forged review sent, per indictment', 'n'), ('OCT 2024', 'Senzaki leaves', 'mark')], title='Their timeline', note='The Weavers say they found the damage after he left')),
 84: (Kinetic, dict(lines=[('ALLEGATIONS', 'ink'), ('IN A CIVIL CASE', 'gold')], size=120)),
 85: (Timeline, dict(events=[('OCT 2024', 'Senzaki leaves', 'mark'), ('DEC 2024', 'Quill & Cask bank account opened', 'hot'), ('JAN 2025', 'Sham equity sold to investors', 'hot'), ('JAN 30, 2025', 'New account; finance SVP cut off', 'hot'), ('FEB 2025', '$20M convertible notes', 'hot')],
                     title='After he left', note='Dates per the indictment'), AL),
 86: (Title, dict(lines=[('NOVEMBER 30, 2026', 'kicker'), ('GUILTY PLEA', 'title'), ('Michael Senzaki · cooperating with prosecutors', 'sub')])),
 87: (Quote, dict(text='We say absolutely not guilty.', attr='Russell Wilson, attorney for Fawn Weaver · via FOX 4', size=84)),
 88: (Kinetic, dict(lines=[('PRESUMED INNOCENT', 'ink'), ('UNTIL PROVEN GUILTY', 'gold')], size=112)),
 89: (Chapter, dict(n=8, name='The Price')),
 91: (Counter, dict(value=35e6, label='Uncle Nearest sales, 2024', note='The government’s own figure · Indictment ¶14')),
 92: (Columns, dict(cols=[('SOLD WHISKEY', 'Yes', 'gold'), ('TOLD THE TRUTH', 'The question for a jury', 'red')], size=80)),
 93: (Columns, dict(cols=[('INVESTORS', '', 'ink'), ('A LENDER', '', 'ink'), ('EMPLOYEES', '', 'ink'), ('A NAME', '', 'gold')], size=60)),
 94: (Doc, dict(page_png=ind(1), idx=IND, page=1, phrases=['the start-up whiskey company they founded'], label='Indictment, p. 1', zoom=2.0)),
 97: (Columns, dict(cols=[('KNOWN', '', 'ink'), ('ALLEGED', '', 'gold'), ('UNANSWERED', '', 'red')], size=80)),
 98: (EndCard, dict(sources=['U.S. v. Fawn Weaver and Keith Weaver, 26 Cr. 586 (S.D.N.Y.) — indictment, unsealed Dec. 7, 2026',
                          'Farm Credit Mid-America v. Uncle Nearest, No. 4:25-cv-38 (E.D. Tenn.) — order, May 26, 2026',
                          'CBS News Texas · FOX 4 · Moore County Observer · TheGrio · CFO.com',
                          'The New York Times (June 25, 2016), as reported by Imbibe'])),
}

# ---------- illustration beats (Blender stills from bl_scenes.py, each tagged ILLUSTRATION) ----------
GEN = os.path.join(ROOT, '04_images', 'generated')
def g(n): return os.path.join(GEN, n + '.png')
IL = 'Illustration'
S.update({
 2: (Still, dict(keys=[(0, g('airport'))], z=(1.0, 1.09), pan=(.02, 0)), IL),
 3: (Still, dict(keys=[(0, g('board_on')), (.3, g('board_off')), (.36, g('board_on')), (.46, g('board_off')), (.58, g('board_on')), (.64, g('board_off'))], rel=True, xf=.03, z=(1.04, 1.08)), IL),
 5: (Still, dict(keys=[(0, g('courthouse_night'))], z=(1.0, 1.06), pan=(-.02, 0)), IL),
 12: (Still, dict(keys=[(0, g('hills'))], z=(1.02, 1.08), pan=(.04, 0)), IL),
 13: (Still, dict(keys=[(0, g('town'))], z=(1.0, 1.07), pan=(.03, 0)), IL),
 14: (Still, dict(keys=[(0, g('archive'))], z=(1.0, 1.1)), IL),
 17: (Still, dict(keys=[(0, g('bottle'))], z=(1.0, 1.12)), IL),
 18: (Still, dict(keys=[(0, g('ledger_blank')), (.4, g('ledger_name'))], rel=True, xf=1.6, z=(1.0, 1.08)), IL),
 23: (Still, dict(keys=[(0, g('stage_crowd'))], z=(1.0, 1.08)), IL),
 24: (Still, dict(keys=[(0, g('rickhouse'))], z=(1.0, 1.12)), IL),
 45: (Still, dict(keys=[(0, g('tags'))], z=(1.02, 1.06), pan=(.06, 0)), IL),
 48: (Still, dict(keys=[(0, g('conference'))], z=(1.0, 1.08)), IL),
 50: (Still, dict(keys=[(0, g('clock'))], z=(1.0, 1.1), pan=(0, -.02)), IL),
 63: (Still, dict(keys=[(0, g('bottles'))], z=(1.02, 1.06), pan=(.05, 0)), IL),
 72: (Still, dict(keys=[(0, g('courthouse_day'))], z=(1.0, 1.06), pan=(.02, 0)), IL),
 78: (Still, dict(keys=[(0, g('door'))], z=(1.0, 1.07)), IL),
 90: (Still, dict(keys=[(0, g('rickhouse_gold'))], z=(1.0, 1.1)), IL),
 95: (Still, dict(keys=[(0, g('stage_4')), (.33, g('stage_2')), (.66, g('stage_0'))], rel=True, xf=.5, z=(1.0, 1.05)), IL),
 96: (Still, dict(keys=[(0, g('scales'))], z=(1.0, 1.05)), IL),
})

def rows():
    SB = 'storyboard_timed.csv' if os.path.exists(os.path.join(ROOT, '03_storyboard', 'storyboard_timed.csv')) else 'storyboard.csv'
    return {int(r['beat']): r for r in csv.DictReader(open(os.path.join(ROOT, '03_storyboard', SB)))}

def build(b):
    r = rows()[b]; spec = S[b]; cls, kw = spec[0], dict(spec[1]); tag = spec[2] if len(spec) > 2 else None
    dur = float(r['secs']) + (6.0 if b == 98 else 0)
    tpl = cls(dur, chapter=CH[r['chapter']], tag=tag, **kw)
    os.makedirs(os.path.join(HERE, 'clips'), exist_ok=True)
    return rt.render(tpl, os.path.join(HERE, 'clips', f'b{b:03d}.mp4'))

if __name__ == '__main__':
    want = [int(x) for x in sys.argv[1:]] or sorted(S)
    with ProcessPoolExecutor(3) as ex:
        for out in ex.map(build, want): print(out, flush=True)
