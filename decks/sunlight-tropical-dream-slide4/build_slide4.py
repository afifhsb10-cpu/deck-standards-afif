"""Rebuild slide 4 (Culture Insight) of the Sunlight Tropical Dream deck as a single-slide pptx.
Five respondents, one column each: segment pill, photo slot + name tag, chat bubble with the verbatim quote."""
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
rid5 = re.search(r'Id="(rId\d+)"[^>]*Target="slides/slide4.xml"|Target="slides/slide4.xml"[^>]*Id="(rId\d+)"', rels)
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
srels_p = f'{WORK}/ppt/slides/_rels/slide4.xml.rels'
srels = open(srels_p, encoding='utf8').read()
AV_RID = 'rIdAvatar1'
srels = srels.replace('</Relationships>', f'<Relationship Id="{AV_RID}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/avatar-placeholder.png"/></Relationships>')
open(srels_p, 'w', encoding='utf8').write(srels)

# ---- slide XML ----
sp = f'{WORK}/ppt/slides/slide4.xml'
x = open(sp, encoding='utf8').read()
for sid in [*range(89, 93), *range(96, 109)]:                       # old quote boxes, pills, avatars, headline, closing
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


RED = 'CC0000'
new = []
# ---------- headline (same type and highlights as the original, rebuilt so it no longer collides with the sub-line) ----------
new.append(textbox('Judul', 0.55, 0.47, 8.9, 0.62, [para([
    (rpr(15, font='Poppins Black', hl=WHITE), 'Even though dishwashing is already an ingrained daily habit for Gen Z, emotionally it still feels like a '),
    (rpr(15, WHITE, font='Poppins Black', hl=RED), '"necessary evil"')], algn='ctr', line=100000)]))
new.append(textbox('Subjudul', 1.5, 1.14, 7.0, 0.26, [para([
    (rpr(10, font='Poppins Light', hl=WHITE), 'an unavoidable chore they tolerate simply because it has to get done')], algn='ctr')]))

# ---------- five respondents ----------
PEOPLE = [  # segment, name, age, role, (before, highlight, after) verbatim
    ('GenZ Still Living with Parents', 'Vincent', 28, 'Pekerja swasta', ('cuci piring ', 'bikin pegel', '')),
    ('GenZ Single Ngekost/Apart', 'Natya', 28, 'Pekerja swasta', ('sebetulnya ', 'malesin', ' kalo cenderung agak banyak dan ada stain/bau makanan')),
    ('GenZ Newly Weds', 'Tanvis', 26, 'Business owner', ('nyuci piring itu ', 'kewajiban', ', siapa yang pake piring, dia yang cuci')),
    ('GenZ Married, No Kids', 'Syifa', 29, 'Ibu rumah tangga', ('nyuci piring tuh jadi satu kegiatan yang ', 'lumayan melelahkan, ga ada habisnya', ', kalo ada cucian kotor bawaannya mau nyuci mulu biar bersih washtafelnya')),
    ('GenZ Family', 'Rikha', 29, 'Ibu rumah tangga', ('', 'melelahkan karena repetitif', ' bisa dilakuin sehari berkali kali sebagai orang yang setiap hari masak')),
]
L, R, GAPC = 0.4, 9.6, 0.13
CW = (R - L - GAPC * (len(PEOPLE) - 1)) / len(PEOPLE)
PILL_Y, PILL_H = 1.56, 0.42
AV_Y, AV_D = 2.10, 0.44
B_Y = 2.70
SZ, PAD = 8.5, 0.09
# measure the wrapped lines with the real Poppins metrics so every quote fits one shared bubble height
from PIL import ImageFont
FR = ImageFont.truetype(os.path.expanduser('~/.fonts/Poppins-Regular.ttf'), 1000)
FB = ImageFont.truetype(os.path.expanduser('~/.fonts/Poppins-Bold.ttf'), 1000)
TEXT_W = CW - 0.22 - 0.06                              # inner width minus a little safety
def n_lines(parts):
    words = [(w, f) for txt, f in parts for w in txt.replace('/', '/ ').split(' ') if w]
    lines, cur = 1, 0.0
    for w, f in words:
        ww = f.getlength(w + ' ') / 1000 * SZ / 72
        if cur and cur + ww > TEXT_W: lines, cur = lines + 1, ww
        else: cur += ww
    return lines
LINE_H = SZ * 1.12 * 1.2 / 72                          # 112 % line spacing on Poppins' tall line box
B_H = max(n_lines([(q[0], FR), (q[1], FB), (q[2], FR)]) for *_, q in PEOPLE) * LINE_H + 2 * PAD + 0.04
for k, (seg, name, age, role, (a, hl, b)) in enumerate(PEOPLE):
    cx = L + k * (CW + GAPC)
    new.append(shape(f'Segmen {k + 1}', 'roundRect', cx, PILL_Y, CW, PILL_H, WHITE, '<a:gd name="adj" fmla="val 22000"/>',
                     [para([(rpr(8.5, b=True), seg)], algn='ctr', line=95000)], anchor='ctr', ins=(0.06, 0.03, 0.06, 0.03)))
    new.append(avatar(f'Foto {name}', cx, AV_Y, AV_D))
    new.append(textbox(f'Nama {name}', cx + AV_D + 0.08, AV_Y + 0.02, CW - AV_D - 0.08, AV_D,
                       [para([(rpr(9, b=True), f'{name}, {age}')]), para([(rpr(7.5), role)], line=95000)], anchor='ctr'))
    tip_x, tip_y = cx + AV_D / 2, AV_Y + AV_D + 0.02
    adj1 = int((tip_x - (cx + CW / 2)) / CW * 100000)
    adj2 = int((tip_y - (B_Y + B_H / 2)) / B_H * 100000)
    adj = f'<a:gd name="adj1" fmla="val {adj1}"/><a:gd name="adj2" fmla="val {adj2}"/><a:gd name="adj3" fmla="val 16667"/>'
    runs = ([(rpr(SZ), a)] if a else []) + [(rpr(SZ, WHITE, b=True, hl=RED), hl)] + ([(rpr(SZ), b)] if b else [])
    new.append(shape(f'Bubble {name}', 'wedgeRoundRectCallout', cx, B_Y, CW, B_H, WHITE, adj,
                     [para(runs, line=112000)], anchor='ctr', ins=(0.11, PAD, 0.11, PAD)))

# ---------- closing question (original copy and emphasis) ----------
Q_Y = B_Y + B_H + 0.16
new.append(textbox('Pertanyaan penutup', 0.4, Q_Y, 9.2, 0.5, [
    para([(rpr(22, b=True), 'What if there’s '), (rpr(22, b=True).replace(' dirty="0"', ' u="sng" dirty="0"'), 'more'),
          (rpr(22, b=True), ' to it than just a chore?')], algn='ctr', line=100000)], anchor='ctr'))
print(f'question y {Q_Y:.2f}-{Q_Y+0.5:.2f}')

x = x.replace('</p:spTree>', ''.join(new) + '</p:spTree>')
NOTES = ("Lima responden Gen Z (26–29 tahun) dari lima tahap hidup: Vincent (28, tinggal dengan orang tua, pekerja swasta), "
         "Natya (28, belum menikah, tinggal sendiri), Tanvis (26, newlyweds, business owner), Syifa (29, menikah belum punya anak, "
         "ibu rumah tangga), Rikha (29, menikah punya anak, ibu rumah tangga; masak setiap hari untuk suami dan anak). "
         "Benang merahnya: cuci piring sudah jadi kebiasaan dan kewajiban, tapi terasa melelahkan, repetitif, dan bikin malas. "
         "Lalu tanyakan: bagaimana kalau ada yang lebih dari sekadar tugas?")
open(sp, 'w', encoding='utf8').write(x)
# speaker notes: reuse the slide's notes part if any, else leave notes to the user
nrels = open(srels_p, encoding='utf8').read()
m = re.search(r'Target="../notesSlides/(notesSlide\d+\.xml)"', nrels)
if m:
    npth = f'{WORK}/ppt/notesSlides/{m.group(1)}'
    nx = open(npth, encoding='utf8').read()
    body_m = re.search(r'(<p:sp>(?:(?!</p:sp>).)*?<p:ph type="body"[^>]*/>(?:(?!</p:sp>).)*?<p:txBody>)(.*?)(</p:txBody></p:sp>)', nx, re.S)
    if body_m:
        txb = '<a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="id-ID" dirty="0"/><a:t>' + escape(NOTES) + '</a:t></a:r></a:p>'
        nx = nx[:body_m.start(2)] + txb + nx[body_m.end(2):]
        open(npth, 'w', encoding='utf8').write(nx)
        print('notes written')
if os.path.exists(OUT): os.remove(OUT)
subprocess.run(f'cd "{WORK}" && zip -qXrDy "{os.path.abspath(OUT)}" .', shell=True, check=True)
print('wrote', OUT, f'(bubble height {B_H:.2f} in)')
