"""Proyecciones ortográficas obtenidas del documento FreeCAD en milímetros."""
from pathlib import Path
import re
import FreeCAD as App
import Part
import TechDraw

doc=App.openDocument(str(Path('Celula_G15.FCStd').resolve()))
shape=Part.makeCompound([obj.Shape for obj in doc.Objects])
def projection(direction,x,y):
    paths=TechDraw.projectToSVG(shape,App.Vector(*direction))
    paths=re.sub(r' id= "\d+"','',paths)
    return f'<g transform="translate({x} {y}) scale(.333333)">{paths}</g>'

drawing=f'''<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">
<style>text{{font-family:DejaVu Sans,sans-serif;fill:#203744;font-size:3.4px}}.title{{font-size:7px;font-weight:bold}}.head{{font-size:4px;font-weight:bold}}.line{{fill:none;stroke:#395a6b;stroke-width:.35}}</style>
<rect width="420" height="297" fill="white"/><rect x="7" y="7" width="406" height="283" class="line"/>
<text x="15" y="21" class="title">G15   /   Célula de teleoperación</text>
<text x="15" y="29">Plano de disposición general   ·   Unidades en mm   ·   Revisión R01</text>
<path d="M7 36h406 M202 36v222 M7 258h406" class="line"/>
<text x="15" y="47" class="head">01   Planta</text>
{projection((0,0,1),104,124)}
<path d="M24 183v12 m0 -4h160 m0 -8v12" class="line"/>
<text x="104" y="189" text-anchor="middle">480</text>
<text x="15" y="210">Retícula 11 × 7   ·   Paso 40   ·   Taladros Ø6,6</text>
<text x="15" y="218">Placa 480 × 340 × 12   ·   Origen en el centro de la cara inferior</text>
<text x="211" y="47" class="head">02   Alzado</text>
{projection((0,-1,0),306,146)}
<text x="211" y="180" class="head">Interfaz de manipulación</text>
<text x="211" y="192">Pieza de ensayo 30 × 30 × 30</text>
<text x="211" y="200">Abertura de aproximación 36   ·   Holgura lateral 3</text>
<text x="211" y="208">Centro de toma (47, 0)   ·   Centro de depósito (90, −72)</text>
<text x="211" y="216">Rebaje de estación 34 × 34   ·   Profundidad 2</text>
<text x="15" y="271" class="head">G15-GA-001   /   Disposición para simulación</text>
<text x="15" y="282">Fuente geométrica   Celula_G15.FCStd</text>
<text x="305" y="271">A3   ·   Escala 1:3 al 100 %</text><text x="305" y="282">R01   ·   Hoja 1 de 1</text></svg>'''
Path('Plano_G15.svg').write_text(drawing)
