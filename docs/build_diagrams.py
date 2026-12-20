"""Render two static, accessible SVG diagrams; Python standard library only."""
from pathlib import Path
from html import escape
OUT=Path(__file__).parent
BG="#0C1B29"; P="#13293C"; INK="#F3FAFE"; MUTED="#AAC1CE"
LINE="#304C61"; MINT="#7CE7CE"; LIME="#D6EE97"; ORANGE="#FFC099"
class Fig:
 def __init__(self,title,desc,h):
  self.el=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {h}" role="img" aria-labelledby="title desc"><title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc><defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="{MINT}"/></marker></defs><style>text{{font-family:Arial,sans-serif}}</style>']
  self.rect(0,0,1200,h,BG,rx=22)
 def rect(self,x,y,w,h,fill,stroke="none",rx=16):
  self.el.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.25"/>')
 def t(self,x,y,s,sz=17,c=INK,b=False):
  self.el.append(f'<text x="{x}" y="{y}" font-size="{sz}" fill="{c}" font-weight="{700 if b else 400}">{escape(s)}</text>')
 def arrow(self,x1,y1,x2,y2):
  self.el.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{MINT}" stroke-width="2" marker-end="url(#arrow)"/>')
 def seg(self,x1,y1,x2,y2,c=LINE):
  self.el.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="1"/>')
 def path(self,d):
  self.el.append(f'<path d="{d}" fill="none" stroke="{MINT}" stroke-width="2" marker-end="url(#arrow)"/>')
 def block(self,x,y,w,h,n,title,lines,acc=MINT):
  self.rect(x,y,w,h,P,LINE)
  self.t(x+18,y+30,n,13,acc,True)
  self.t(x+18,y+59,title,20,INK,True)
  for i,line in enumerate(lines): self.t(x+18,y+87+i*22,line,15,MUTED)
 def save(self,name):
  (OUT/name).write_text("".join(self.el)+"</svg>\n",encoding="utf-8")
 
f=Fig("Arquitectura de Nexo Frío","Flujo de la simulación a decisiones. El resultado posterior se usa para evaluación, no como entrada al puntaje.",590)
f.t(44,49,"NEXO FRÍO  /  SISTEMA Y LÍNEA TEMPORAL",15,MINT,True)
f.t(44,99,"Del sensor a una inspección trazable",39,INK,True)
f.t(44,135,"VerduNexo Distribución · empresa y datos ficticios",18,MUTED)
for x,n,title,lines in [
 (44,"01 · SIMULACIÓN","Lotes y sensores",["Generación con semilla fija","Valor por lote y lecturas","Registro de calidad posterior"]),
 (332,"02 · SQL","Datos listos",["Clave única por lote","Agregados de telemetría","Variables disponibles al corte"]),
 (620,"03 · PYTHON","Evaluación",["Entrena con pasado","Calibra en validación","Compara en días posteriores"]),
 (908,"04 · JAVASCRIPT","Decisión",["Riesgo y costo esperado","Cola con capacidad limitada","Tablero y resultados auditables"])]:
 f.block(x,179,248,160,n,title,lines)
for x in (294,582,870): f.arrow(x,263,x+33,263)
f.rect(44,371,1112,145,"#101F2E",LINE)
f.t(64,404,"TIEMPO DE LA DECISIÓN",13,LIME,True)
f.t(64,442,"Lecturas y contexto del lote",19,INK,True)
f.t(420,442,"Lista priorizada de inspección",19,INK,True)
f.t(829,442,"Resultado observado después",19,INK,True)
f.arrow(340,436,393,436); f.arrow(723,436,801,436)
f.t(64,479,"Antes del corte: se pueden usar",15,MUTED)
f.t(420,479,"En el corte: acción supervisada",15,MUTED)
f.t(829,479,"Después: solo etiqueta y auditoría",15,MUTED)
f.t(44,554,"Separar estas etapas evita que el modelo aprenda el resultado antes de tomar la decisión.",17,MUTED)
f.save("architecture.svg")

f=Fig("Flujo de decisión de inspección","La política prioriza inspecciones con un cupo y mantiene el criterio humano y un proceso de revisión.",710)
f.t(44,49,"NEXO FRÍO  /  FLUJO OPERATIVO",15,MINT,True)
f.t(44,100,"Una cola de inspección, no un permiso para liberar",35,INK,True)
f.t(44,135,"Cada turno prioriza casos. Los controles obligatorios no se delegan al modelo.",18,MUTED)
f.block(44,183,330,154,"ENTRADA","Lotes de hoy",["Lecturas al recibir, valor y ruta","Datos incompletos: revisar","Sin usar resultados futuros"])
f.block(435,183,330,154,"PRIORIZACIÓN","Riesgo × impacto",["Orden tentativo con cupo","Costo de inspección explícito","Regla simple como respaldo"])
f.block(826,183,330,154,"REVISIÓN","Personal de calidad",["Confirmación o ajuste humano","Se registra la acción tomada","No sustituye criterios sanitarios"])
f.arrow(378,257,428,257); f.arrow(769,257,819,257)
f.path("M991 341V380H599V410")
f.block(435,416,330,145,"RETROALIMENTACIÓN","Resultados observados",["Verificar pérdidas, demoras","y calidad de datos por sede.","Revisar con muestra de no priorizados."],LIME)
f.rect(44,601,1112,58,"#231E22","#654448")
f.t(66,637,"Si faltan datos, hay descalibración o el cupo cambia: pausar la política y volver a la regla y al proceso vigente.",17,ORANGE,True)
f.save("decision.svg")
