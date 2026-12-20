"""Build a one-page Spanish executive summary directly from audited outputs."""
import json
from pathlib import Path
import os
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
from reportlab.lib.utils import ImageReader

P = Path(__file__).resolve().parents[1]
out = P/'docs'/'Nexo_Frio_Resumen_Ejecutivo.pdf'
d = json.loads((P/'outputs'/'v2.json').read_text(encoding='utf-8'))
ref, shift = (next(s for s in d['scenarios'] if s['id']==key) for key in ('reference','shift'))
quality = d['quality']
policies = {row['id']: row for row in ref['policies']}
font_pairs = [
    (Path('/usr/share/fonts/truetype/liberation'), 'LiberationSans-Regular.ttf', 'LiberationSans-Bold.ttf'),
    (Path('/usr/share/fonts/truetype/liberation2'), 'LiberationSans-Regular.ttf', 'LiberationSans-Bold.ttf'),
    (Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts', 'arial.ttf', 'arialbd.ttf'),
]
for directory, regular, bold in font_pairs:
    if (directory / regular).is_file() and (directory / bold).is_file():
        pdfmetrics.registerFont(TTFont('Sans', str(directory / regular)))
        pdfmetrics.registerFont(TTFont('SansBold', str(directory / bold)))
        break
else:
    raise FileNotFoundError('Install Liberation Sans or Arial to build the executive summary.')
pdfmetrics.registerFontFamily('Sans',normal='Sans',bold='SansBold')

def color(x): return colors.HexColor(x)
navy=color('#0D2234'); muted=color('#435A6C'); teal=color('#0B655A')
mint=color('#C7F4E9'); paper=color('#F1F7F8'); white=colors.white
bright=color('#AEDBD4')
c=canvas.Canvas(str(out),pagesize=letter)
c.setTitle('Nexo Frío | Resumen ejecutivo')
c.setAuthor('djimenezcr07')
w,h=letter
def txt(x,y,t,size=11,kind=navy,bold=False):
    c.setFillColor(kind)
    c.setFont('SansBold' if bold else 'Sans',size)
    c.drawString(x,y,t)
def box(x,y,w,h,fill,r=12):
    c.setFillColor(fill); c.roundRect(x,y,w,h,r,fill=True,stroke=False)
def para(x,y,width,content,sz=10.2,kind=muted,leading=13.3):
    p=Paragraph(content,ParagraphStyle('brief',fontName='Sans',fontSize=sz,leading=leading,textColor=kind))
    _,ph=p.wrap(width,h)
    p.drawOn(c,x,y-ph)
    return y-ph
def num(v): return f'{v:,}'.replace(',','.')
def millions(v): return f'{v/1e6:.1f}'.replace('.',',')
def pct(q): return f'{100*q:.1f}'.replace('.',',')+' %'

c.setFillColor(navy);c.rect(0,578,612,214,fill=True,stroke=False)
photo=P/'web'/'assets'/'cold-chain.jpg'
if photo.exists():
    im=ImageReader(photo)
    iw,ih=im.getSize()
    c.saveState();clip=c.beginPath();clip.rect(269,578,343,214);c.clipPath(clip,stroke=False,fill=False)
    f=max(343/iw,214/ih)
    c.drawImage(im,269+(343-iw*f)/2,578+(214-ih*f)/2,width=iw*f,height=ih*f)
    c.restoreState()
    txt(445,589,'Imagen ilustrativa generada con IA',7.3,white)
txt(39,748,'VERDUNEXO DISTRIBUCIÓN',9,mint,True)
txt(36,696,'Nexo Frío 2.0',35,white,True)
para(39,665,221,'Cómo priorizar inspecciones cuando no alcanza el tiempo para revisar todos los lotes.',13.3,white,17)
txt(39,593,'CASO FICTICIO  /  DATOS SINTÉTICOS',8,bright,True)
def amount(difference):
    return ('-₡' if difference < 0 else '₡')+millions(abs(difference))+' M'

def comparison(scene):
    d=scene['savings_vs_challenger_crc']
    return f"{amount(abs(d))} de costo {'menor' if d >= 0 else 'mayor'} que la regla reforzada"

cards=[
    (f"{ref['days']} + {shift['days']}",'Días de prueba','Referencia y nueva simulación'),
    (f"{policies['thermal_value']['caught']} a {policies['boost']['caught']}",'Rechazos priorizados',f"Mismo cupo: {num(ref['inspections'])} inspecciones"),
    (amount(abs(ref['savings_vs_challenger_crc'])),'Menor costo modelado','Frente a la regla reforzada'),
]
for i,(value,label,small) in enumerate(cards):
    x=36+i*184
    box(x,473,172,82,paper)
    txt(x+13,524,value,22,navy,True)
    txt(x+13,503,label,10.3,teal,True)
    txt(x+13,487,small,8.4,muted)
txt(36,442,'Cuatro maneras de repartir 12 inspecciones',19,navy,True)
para(36,423,540,f"Período de referencia: {num(ref['rejections'])} lotes rechazados. La regla reforzada combina cuánto excedió la temperatura de referencia, por cuánto tiempo y el valor del lote.",10.3,muted,13)
c.setStrokeColor(color('#d4e2e6'));c.line(36,382,576,382)
txt(39,387,'POLÍTICA',8.9,muted,True);txt(438,387,'RECHAZOS',8.9,muted,True);txt(508,387,'COSTO',8.9,muted,True)
for j,(key,name,fill) in enumerate([
    ('peak','Pico de temperatura',color('#8EA8B8')),
    ('thermal_value','Exceso acumulado × valor',color('#618097')),
    ('logistic','Regresión logística',color('#379485')),
    ('boost','Modelo de árboles',teal),
]):
    y=362-j*26
    a=policies[key]
    txt(39,y+3,name,10,navy,key=='boost')
    box(203,y-1,210,10,paper,4)
    box(203,y-1,210*(a['caught']/max(v['caught'] for v in policies.values())),10,fill,4)
    txt(458,y+2,num(a['caught']),9.5,navy)
    txt(501,y+2,amount(a['cost_crc']),9.5,navy,key=='boost')
txt(36,253,'Qué pasó al cambiar el escenario',15.5,navy,True)
para(36,234,538,f"Se congeló el mismo modelo y se probó en un segundo período simulado. Resultado: <b>{comparison(shift)}</b>. Las cifras no son ahorros reales ni pruebas de rendimiento en una empresa.",10.4,muted,14)
txt(36,176,'Qué pasa cuando faltan datos',15.5,navy,True)
para(36,157,538,f"En una prueba separada de {num(quality['total_lots'])} lotes, {num(quality['eligible_lots'])} siguieron al análisis y {num(quality['manual_review_lots'])} se desviaron a revisión manual con un motivo. El tablero no reemplaza controles obligatorios ni aprueba lotes.",10.4,muted,14)
c.setStrokeColor(color('#DBE8EB'));c.line(36,79,576,79)
txt(36,61,'SIGUIENTE PASO',8.8,teal,True)
para(142,68,428,"Probar en modo sombra con datos reales y controles vigentes. No intervenir hasta contrastar resultados, carga de revisión y costos.",9.3,muted,12)
txt(36,31,'PORTAFOLIO DE ANÁLISIS DE DATOS  /  djimenezcr07',8.2,muted,True)
c.showPage();c.save()
print(out)
