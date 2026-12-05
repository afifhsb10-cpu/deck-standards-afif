"""Rebuild slide 5 (Audience Insight) of the Sunlight Tropical Dream deck as a single-slide pptx.
Quotes -> chat bubbles with circular photo slots; stats paired with the two payoffs in one panel."""
import os, re, shutil, subprocess, sys, zipfile
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw

SRC, OUT, WORK = sys.argv[1], sys.argv[2], sys.argv[3]
SKILL = [d for d in (os.path.join('/root/.claude/skills/synced', x, 'pptx') for x in os.listdir('/root/.claude/skills/synced')) if os.path.isdir(d)][0]
E = lambda inch: int(round(inch * 914400))
NAVY, GREEN, WHITE = '0C2667', '6AA84F', 'FFFFFF'

shutil.rmtree(WORK, ignore_errors=True); os.makedirs(WORK)
zipfile.ZipFile(SRC).extractall(WORK)

# ---- keep only slide 5 ----
pres = open(f'{WORK}/ppt/presentation.xml', encoding='utf8').read()
rels = open(f'{WORK}/ppt/_rels/presentation.xml.rels', encoding='utf8').read()
rid5 = re.search(r'Id="(rId\d+)"[^>]*Target="slides/slide5.xml"|Target="slides/slide5.xml"[^>]*Id="(rId\d+)"', rels)
rid5 = rid5.group(1) or rid5.group(2)
lst = re.search(r'<p:sldIdLst>.*?</p:sldIdLst>', pres, re.S).group(0)
keep = re.search(r'<p:sldId [^>]*r:id="%s"/>' % rid5, lst).group(0)
pres = pres.replace(lst, f'<p:sldIdLst>{keep}</p:sldIdLst>')
open(f'{WORK}/ppt/presentation.xml', 'w', encoding='utf8').write(pres)
subprocess.run(['python3', f'{SKILL}/scripts/clean.py', WORK], check=True, capture_output=True)

# ---- avatar placeholder image (replace via Change Picture; PowerPoint keeps the circle crop) ----
S = 600
av = Image.new('RGB', (S, S), (236, 240, 247)); d = ImageDraw.Draw(av)
c = (168, 181, 206)
d.ellipse([S*.34, S*.18, S*.66, S*.50], fill=c)                       # head
d.ellipse([S*.16, S*.56, S*.84, S*1.18], fill=c)                      # shoulders
av.save(f'{WORK}/ppt/media/avatar-placeholder.png')
ct = open(f'{WORK}/[Content_Types].xml', encoding='utf8').read()
if 'Extension="png"' not in ct:
    ct = ct.replace('<Types ', '<Types ', 1).replace('</Types>', '<Default Extension="png" ContentType="image/png"/></Types>')
    open(f'{WORK}/[Content_Types].xml', 'w', encoding='utf8').write(ct)
srels_p = f'{WORK}/ppt/slides/_rels/slide5.xml.rels'
srels = open(srels_p, encoding='utf8').read()
AV_RID = 'rIdAvatar1'
srels = srels.replace('</Relationships>', f'<Relationship Id="{AV_RID}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/avatar-placeholder.png"/></Relationships>')
open(srels_p, 'w', encoding='utf8').write(srels)

# ---- slide XML ----
sp = f'{WORK}/ppt/slides/slide5.xml'
x = open(sp, encoding='utf8').read()
for sid in range(118, 133):                                         # old quotes, cards, payoff box, divider
    x = re.sub(r'<p:(sp|cxnSp)>(?:(?!</p:\1>).)*?<p:cNvPr id="%d" (?:(?!</p:\1>).)*</p:\1>' % sid, '', x, flags=re.S)
x = re.sub(r'<p:timing>.*?</p:timing>', '', x, flags=re.S)
nid = [200]
def next_id():
    nid[0] += 1; return nid[0]

def rpr(sz, color=NAVY, b=False, i=False, font='Poppins', hl=None):
    return (f'<a:rPr lang="id-ID" sz="{int(sz*100)}"{" b=\"1\"" if b else ""}{" i=\"1\"" if i else ""} dirty="0">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            + (f'<a:highlight><a:srgbClr val="{hl}"/></a:highlight>' if hl else '') +
            f'<a:latin typeface="{font}"/><a:ea typeface="{font}"/><a:cs typeface="{font}"/><a:sym typeface="{font}"/></a:rPr>')

def para(runs, algn='l', spc_after=0, line=None):
    ppr = f'<a:pPr algn="{algn}" marL="0" indent="0">' + (f'<a:lnSpc><a:spcPct val="{line}"/></a:lnSpc>' if line else '') + \
          f'<a:spcBef><a:spcPts val="0"/></a:spcBef><a:spcAft><a:spcPts val="{spc_after}"/></a:spcAft><a:buNone/></a:pPr>'
    return '<a:p>' + ppr + ''.join(f'<a:r>{r}<a:t>{escape(t)}</a:t></a:r>' for r, t in runs) + '</a:p>'

def textbox(name, x0, y0, w, h, paras, anchor='t', ins=(0, 0, 0, 0)):
    i = next_id()
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{escape(name)}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{E(x0)}" y="{E(y0)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="{E(ins[0])}" tIns="{E(ins[1])}" rIns="{E(ins[2])}" bIns="{E(ins[3])}" anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
            + ''.join(paras) + '</p:txBody></p:sp>')

def shape(name, prst, x0, y0, w, h, fill, adj='', paras=None, anchor='ctr', ins=(0.11, 0.06, 0.11, 0.06), line=None):
    i = next_id()
    tx = ('<p:txBody><a:bodyPr wrap="square" lIns="%d" tIns="%d" rIns="%d" bIns="%d" anchor="%s"><a:noAutofit/></a:bodyPr><a:lstStyle/>%s</p:txBody>'
          % (E(ins[0]), E(ins[1]), E(ins[2]), E(ins[3]), anchor, ''.join(paras))) if paras else \
         '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="id-ID"/></a:p></p:txBody>'
    ln = f'<a:ln w="{int(line[1]*12700)}"><a:solidFill><a:srgbClr val="{line[0]}"/></a:solidFill></a:ln>' if line else '<a:ln><a:noFill/></a:ln>'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{escape(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{E(x0)}" y="{E(y0)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="{prst}"><a:avLst>{adj}</a:avLst></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>{ln}</p:spPr>{tx}</p:sp>')

def hline(name, x0, y0, w, color='D5DBE7'):
    i = next_id()
    return (f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{i}" name="{name}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr>'
            f'<a:xfrm><a:off x="{E(x0)}" y="{E(y0)}"/><a:ext cx="{E(w)}" cy="0"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
            f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln></p:spPr></p:cxnSp>')

def avatar(name, x0, y0, d):
    i = next_id()
    return (f'<p:pic><p:nvPicPr><p:cNvPr id="{i}" name="{escape(name)}" descr="Foto responden (klik kanan > Change Picture untuk mengganti)"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{AV_RID}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{E(x0)}" y="{E(y0)}"/><a:ext cx="{E(d)}" cy="{E(d)}"/></a:xfrm><a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>'
            f'<a:ln w="19050"><a:solidFill><a:srgbClr val="{WHITE}"/></a:solidFill></a:ln></p:spPr></p:pic>')

new = []
# ---------- left: chat thread ----------
QUOTES = [  # (sender, profile, (plain, highlighted, plain)) — quotes and profiles as supplied by the strategist
    ('Millen, 27', 'Single, tinggal dengan orang tua', ('Eh tapi jujur aku suka cuci piring, kalo di tempat kerja aku inisiatif nyuciin, ', 'berasa Healing gt', '')),
    ('Afif, 29', 'Menikah, belum punya anak · Pekerja BUMN', ('', 'relaxing', ', ngeliat alat makan yang bersih dan busa-busanya yang banyak')),
    ('Nisa, 24', 'Single, ngekos · Pekerja swasta', ('dari semua pekerjaan rumah paling enak cuci piring deh, bener ', 'rasanya lega kalo dah bersih', '')),
    ('Tanvis, 26', 'Newly weds · Business owner', ('Menurut sy rutinitas yang cukup menyenangkan. Kek kl abis nyuci sy ', 'ada small joy gt', '')),
    ('Vincent, 28', 'Single, tinggal dengan orang tua · Pekerja swasta', ('eh tapi, temen gw ngerasa nyuci piring itu ', 'therapeutic', '')),
]
MUTED = '5A6A8F'
AV_X, AV_D, B_X, B_W = 0.42, 0.40, 1.04, 3.66
SZ, LINE_H, PAD_Y, SENDER_H = 9, 0.150, 0.05, 0.125
CONTRA_GAP = 0.10                                    # extra room above the last bubble for the 'on the contrary' tag
CPL = 52                                             # chars per line at 9 pt Poppins in the bubble's text width
TOP, BOTTOM = 1.18, 1.18 + 3.17                      # align the thread with the payoff panel
HS = [round(-(-len(a + hl + b) // CPL) * LINE_H + SENDER_H + 2 * PAD_Y + 0.02, 3) for _, _, (a, hl, b) in QUOTES]
GAP = (BOTTOM - TOP - sum(HS) - CONTRA_GAP) / (len(QUOTES) - 1)
print('bubble gap', round(GAP, 3))
y = TOP
for k, (who, prof, (a, hl, b)) in enumerate(QUOTES):
    h = HS[k]
    contra = k == len(QUOTES) - 1
    if contra:
        y += CONTRA_GAP
        tag = (shape('Tag on the contrary', 'roundRect', B_X + B_W - 1.30, y - 0.16, 1.16, 0.19, NAVY, '<a:gd name="adj" fmla="val 50000"/>',
                         [para([(rpr(6.5, WHITE, font='Poppins Black'), 'ON THE CONTRARY')], algn='ctr')], ins=(0.04, 0, 0.04, 0)))  # drawn after the bubble
    tip_x, tip_y = AV_X + AV_D + 0.03, y + 0.15
    adj1 = int((tip_x - (B_X + B_W / 2)) / B_W * 100000)
    adj2 = int((tip_y - (y + h / 2)) / h * 100000)
    adj = f'<a:gd name="adj1" fmla="val {adj1}"/><a:gd name="adj2" fmla="val {adj2}"/><a:gd name="adj3" fmla="val 16667"/>'
    runs = [(rpr(SZ), a)] if a else []
    runs.append((rpr(SZ, WHITE, b=True, hl=GREEN), hl))
    if b: runs.append((rpr(SZ), b))
    sender = para([(rpr(7.5, b=True), who), (rpr(7, MUTED), '  ·  ' + prof)], spc_after=150)
    new.append(avatar(f'Foto {who.split(",")[0]}', AV_X, y - 0.02, AV_D))
    new.append(shape(f'Bubble {who.split(",")[0]}', 'wedgeRoundRectCallout', B_X, y, B_W, h, WHITE, adj, [sender, para(runs, line=112000)], anchor='ctr', ins=(0.12, PAD_Y, 0.12, PAD_Y)))
    if contra: new.append(tag)
    y += h + GAP

# ---------- right: payoff panel ----------
PX, PY, PW, PH = 5.15, 1.18, 4.45, 3.17
new.append(shape('Panel payoff', 'roundRect', PX, PY, PW, PH, WHITE, '<a:gd name="adj" fmla="val 7000"/>'))
new.append(textbox('Pengantar payoff', PX + 0.25, PY + 0.16, PW - 0.5, 0.5,
                   [para([(rpr(10.5), 'Beneath the daily hassle, dishwashing chores actually deliver a double payoff:')], line=110000)]))
ROWS = [  # (stat, base, payoff, label, feel-runs) — shares from the n=12 interview recap (5/12 enjoy the process, 7/12 satisfied after)
    ('42%', '5 of 12', 'A QUIET SENSE OF JOY IN THE PROCESS,', 'Enjoyment in Process',
     [('Feel ', False), ('“happy”', True), (' and ', False), ('“refreshed”', True), (' when washing dishes', False)]),
    ('58%', '7 of 12', 'AND A REWARDING FEELING OF ACCOMPLISHMENT ONCE FINISHED', 'Satisfaction in the Result',
     [('Feel ', False), ('“satisfied”', True), (' and ', False), ('“relieved”', True), (' after seeing a clean kitchen', False)]),
]
ry = PY + 0.76
for k, (stat, base, pay, label, feel) in enumerate(ROWS):
    new.append(hline(f'Garis baris {k + 1}', PX + 0.25, ry, PW - 0.5))
    new.append(textbox(f'Angka {stat}', PX + 0.25, ry + 0.12, 1.05, 0.95,
                       [para([(rpr(30, GREEN, b=True), stat)], line=90000),
                        para([(rpr(8.5, b=True), base)]), para([(rpr(8.5), 'respondents')], line=90000)]))
    new.append(textbox(f'Payoff {k + 1}', PX + 1.32, ry + 0.13, PW - 1.52, 1.02,
                       [para([(rpr(11, font='Poppins Black'), pay)], spc_after=300, line=100000),
                        para([(rpr(8.5, b=True), label)], spc_after=100),
                        para([(rpr(8.5, b=bold), t) for t, bold in feel])]))
    ry += 1.16

x = x.replace('</p:spTree>', ''.join(new) + '</p:spTree>')
open(sp, 'w', encoding='utf8').write(x)
if os.path.exists(OUT): os.remove(OUT)
subprocess.run(f'cd "{WORK}" && zip -qXrDy "{os.path.abspath(OUT)}" .', shell=True, check=True)
print('wrote', OUT)
