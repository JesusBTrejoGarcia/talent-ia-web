#!/usr/bin/env python3
"""Genera la web estática de Talent-ia (talent-ia.com).

Uso (desde la raíz del repo): python generador/build.py site
  --preview  genera la portada sin <html>/<head> para la vista previa como artifact.
Todas las páginas comparten cabecera, pie y estilos; el contenido vive aquí.
"""
import csv, json, math, os, re, shutil, sys, html as H
from pathlib import Path

HERE = Path(__file__).parent
OUT = Path(sys.argv[1])
PREVIEW = '--preview' in sys.argv
SITE = 'https://www.talent-ia.com'

# ---------- Datos de empresa (cambiar aquí si cambia la razón social) ----------
RAZON = 'Talent Iosense IA, S.L.'
NIF = 'B75992127'
EMAIL = 'hola@talent-ia.com'
LINKEDIN = 'https://linkedin.com/company/talentia-ia'

# ---------- Datos del territorio (INE y PVGIS, extraídos y verificados en los repos) ----------
pad = {}
names = {}
for r in csv.DictReader(open(HERE / 'data/padron_avila.csv', encoding='utf-8-sig')):
    pad.setdefault(r['codigo_ine'], {})[int(r['anio'])] = int(r['poblacion'])
    names[r['codigo_ine']] = r['municipio']
coords = json.load(open(HERE / 'data/coordenadas_avila.json', encoding='utf-8'))
pv = json.load(open(HERE / 'data/pvgis_avila.json', encoding='utf-8'))['municipios']

N_MUN = len(pad)
P10 = sum(v[2010] for v in pad.values())
P25 = sum(v[2025] for v in pad.values())
U100_10 = sum(1 for v in pad.values() if v[2010] < 100)
U100_25 = sum(1 for v in pad.values() if v[2025] < 100)
U500_25 = sum(1 for v in pad.values() if v[2025] < 500)
LOST = sum(1 for v in pad.values() if v[2025] < v[2010])
GAINED = sum(1 for v in pad.values() if v[2025] > v[2010])
CAP = '05019'
REST10 = P10 - pad[CAP][2010]
REST25 = P25 - pad[CAP][2025]
D2425 = sum(v[2025] - v[2024] for v in pad.values())
GREW2425 = sum(1 for v in pad.values() if v[2025] > v[2024])
EY = [m['E_y'] for m in pv.values()]
assert N_MUN == 248 and P25 == 159887, 'Los datos del padrón no cuadran con el total provincial'


def n(x):
    """Número con punto de miles (convención española)."""
    return f'{x:,}'.replace(',', '.')


def pct(a, b):
    return f'{abs(a - b) / b * 100:.1f}'.replace('.', ',')


# ---------- Mapas de puntos (SVG) ----------
LAT0 = math.radians(40.65)
lons = [c[1] for c in coords.values()]
lats = [c[0] for c in coords.values()]
LONMIN, LONMAX, LATMIN, LATMAX = min(lons), max(lons), min(lats), max(lats)
MW = 620
SCALE = (MW - 60) / ((LONMAX - LONMIN) * math.cos(LAT0))
MH = int((LATMAX - LATMIN) * SCALE + 60)


def xy(code):
    lat, lon = coords[code][0], coords[code][1]
    return 30 + (lon - LONMIN) * math.cos(LAT0) * SCALE, 30 + (LATMAX - lat) * SCALE


def map_population(label):
    dots = []
    order = sorted(pad, key=lambda k: -pad[k][2025])
    for k in order:
        x, y = xy(k)
        p = pad[k][2025]
        r = min(16, 1.8 + math.sqrt(p) / 7.5)
        lost = p < pad[k][2010]
        col = '#A3895A' if lost else '#1F4D3A'
        t = f'{H.escape(names[k])}: {n(pad[k][2010])} (2010) → {n(p)} (2025)'
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" fill-opacity="{0.62 if lost else 0.9}" stroke="#FFFFFF" stroke-width="0.6"><title>{t}</title></circle>')
    ax, ay = xy(CAP)
    nx, ny = xy('05163')
    labels = (f'<text x="{ax + 18:.0f}" y="{ay + 4:.0f}" font-size="13" font-family="DM Sans, sans-serif" font-weight="700" fill="#16241D">Ávila</text>'
              f'<text x="{nx + 10:.0f}" y="{ny + 16:.0f}" font-size="12" font-family="DM Sans, sans-serif" fill="#16241D">Navaluenga</text>')
    return (f'<svg viewBox="0 0 {MW} {MH}" role="img" aria-label="{H.escape(label)}">{"".join(dots)}{labels}</svg>')


def map_solar(label):
    qs = sorted(EY)
    cuts = [qs[int(len(qs) * f)] for f in (0.25, 0.5, 0.75)]
    pal = ['#C9D9C6', '#7FA687', '#3F7558', '#1F4D3A']
    dots = []
    for k in pad:
        x, y = xy(k)
        e = pv[k]['E_y']
        i = sum(1 for c in cuts if e >= c)
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.6" fill="{pal[i]}"><title>{H.escape(names[k])}: {n(round(e))} kWh por kWp al año</title></circle>')
    return f'<svg viewBox="0 0 {MW} {MH}" role="img" aria-label="{H.escape(label)}">{"".join(dots)}</svg>', cuts, pal


POPMAP = map_population(f'Mapa de los {N_MUN} municipios de Ávila según población en 2025')
SOLARMAP, SOLCUTS, SOLPAL = map_solar('Mapa del potencial solar de los municipios de Ávila')

# ---------- Plantilla ----------
NAV = [
    ('empresas.html', 'Empresas'),
    ('territorio.html', 'Territorio'),
    ('proyectos.html', 'Proyectos'),
    ('formacion.html', 'Formación'),
    ('ideas.html', 'Ideas'),
    ('quienes-somos.html', 'Quiénes somos'),
]
SECTION_OF = {
    'diagnostico-360.html': 'empresas.html',
    'observatorios.html': 'territorio.html', 'gemelos-digitales.html': 'territorio.html',
    'brujula-rural.html': 'proyectos.html', 'vista.html': 'proyectos.html', 'laboratorio.html': 'proyectos.html',
    'ideas-diagnostico-360.html': 'ideas.html', 'avila-en-datos-01.html': 'ideas.html',
}

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,wght@0,400;0,500;0,700;1,400&family=DM+Serif+Display&display=swap">'


def header(file):
    cur = SECTION_OF.get(file, file)
    links = ''.join(f'<a href="{h}"{" aria-current=\"page\"" if h == cur else ""}>{t}</a>' for h, t in NAV)
    return f'''<a class="sr-only" href="#main">Saltar al contenido</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="index.html" aria-label="Talent-ia, inicio"><img src="assets/logo.png" alt="Talent-ia" width="138" height="28"></a>
    <button class="nav-toggle" type="button" aria-label="Abrir menú" aria-expanded="false" aria-controls="nav"><span></span><span></span><span></span></button>
    <nav class="nav" id="nav" aria-label="Principal">{links}<a class="btn btn-small" href="contacto.html"{" aria-current=\"page\"" if file == "contacto.html" else ""}>Hablemos</a></nav>
  </div>
</header>'''


FOOTER = f'''<footer class="site-footer">
  <div class="wrap">
    <div class="foot-grid">
      <div>
        <div class="foot-brand">Talent-ia</div>
        <p>Datos e inteligencia artificial para decidir mejor, desde Navaluenga (Ávila) y Madrid.</p>
        <p style="margin-top:14px"><a href="mailto:{EMAIL}">{EMAIL}</a><br><a href="{LINKEDIN}" target="_blank" rel="noopener">LinkedIn</a></p>
      </div>
      <div><h4>Empresas</h4><ul><li><a href="empresas.html">Servicios</a></li><li><a href="diagnostico-360.html">Diagnóstico 360°</a></li><li><a href="formacion.html">Formación</a></li></ul></div>
      <div><h4>Territorio</h4><ul><li><a href="territorio.html">Sector público</a></li><li><a href="observatorios.html">Observatorios</a></li><li><a href="gemelos-digitales.html">Gemelos digitales</a></li></ul></div>
      <div><h4>Proyectos</h4><ul><li><a href="brujula-rural.html">Brújula Rural</a></li><li><a href="vista.html">VISTA</a></li><li><a href="laboratorio.html">Laboratorio</a></li><li><a href="ideas.html">Ideas</a></li></ul></div>
    </div>
    <div class="foot-legal">
      <span>Talent-ia · {RAZON} · NIF {NIF}</span>
      <nav aria-label="Legal"><a href="quienes-somos.html">Quiénes somos</a><a href="contacto.html">Contacto</a><a href="aviso-legal.html">Aviso legal</a><a href="privacidad.html">Privacidad</a><a href="cookies.html">Cookies</a></nav>
    </div>
  </div>
</footer>'''


def page(file, title, desc, body, schema=None):
    canonical = SITE + '/' + ('' if file == 'index.html' else file)
    full_title = title if file == 'index.html' else f'{title} | Talent-ia'
    ld = ''
    if schema:
        ld = f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'
    head_inner = f'''<title>{H.escape(full_title)}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<meta name="description" content="{H.escape(desc)}">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="assets/favicon.ico" sizes="any"><link rel="icon" href="assets/favicon.png" type="image/png"><link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<meta property="og:type" content="website"><meta property="og:site_name" content="Talent-ia"><meta property="og:locale" content="es_ES">
<meta property="og:title" content="{H.escape(full_title)}"><meta property="og:description" content="{H.escape(desc)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{SITE}/assets/og-image.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{FONTS}
<link rel="stylesheet" href="assets/site.css">{ld}'''
    content = f'''{header(file)}
<main id="main">
{body}
</main>
{FOOTER}
<script src="assets/site.js" defer></script>'''
    if PREVIEW and file == 'index.html':
        return head_inner + '\n' + content
    return f'''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<script>if(location.hostname==="talent-ia.com"){{location.replace("https://www.talent-ia.com"+location.pathname+location.search);}}</script>
{head_inner}
</head>
<body>
{content}
</body>
</html>
'''


def page_head(crumbs, eyebrow, h1, lede, extra=''):
    c = ' / '.join(f'<a href="{h}">{t}</a>' if h else t for h, t in crumbs)
    return f'''<section class="page-head"><div class="wrap">
  <div class="crumbs">{c}</div>
  <div class="eyebrow">{eyebrow}</div>
  <h1>{h1}</h1>
  <p class="lede">{lede}</p>{extra}
</div></section>'''


def closing(h2, p, btn_href='contacto.html', btn='Hablemos'):
    return f'''<section class="band band-pine"><div class="wrap closing">
  <div class="stack"><h2>{h2}</h2><p>{p}</p></div>
  <div class="stack"><a class="btn btn-light" href="{btn_href}">{btn}</a><span class="mail">o escribe a {EMAIL}</span></div>
</div></section>'''


SOURCE_INE = 'Fuente: INE, cifras oficiales del padrón a 1 de enero (tabla 2858), 248 municipios de Ávila.'
LEG_POP = f'''<div class="legend"><span><i style="background:#1F4D3A"></i>Ganó población 2010–2025 ({GAINED})</span><span><i style="background:#A3895A;opacity:.7"></i>Perdió población ({LOST})</span><span>Tamaño del punto: habitantes en 2025</span></div>'''

pages = {}

# =====================================================================
# INICIO
# =====================================================================
pages['index.html'] = page('index.html', 'Talent-ia | Datos e IA para decidir mejor, desde el territorio',
  'Ayudamos a empresas, ayuntamientos e instituciones a decidir mejor con datos e inteligencia artificial. Formación, observatorios y gemelos digitales desde Ávila y Madrid.', f'''
<section class="hero">
  <img class="bg" src="assets/hero.jpg" alt="Brote verde que sale de la tierra quemada tras el incendio de Navaluenga" width="1400" height="1980" fetchpriority="high">
  <div class="wrap">
    <div class="eyebrow">Navaluenga, Ávila · Madrid</div>
    <h1>Entender mejor. Decidir mejor.</h1>
    <p class="lede">Ayudamos a empresas, ayuntamientos e instituciones a ver su realidad con datos, detectar oportunidades y tomar decisiones más inteligentes. Con inteligencia artificial y con los pies en el territorio.</p>
    <div class="ctas"><a class="btn btn-light" href="empresas.html">Soy una empresa</a><a class="btn btn-line-light" href="territorio.html">Represento a un territorio</a></div>
  </div>
</section>

<section class="band">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Lo que hacemos</div><h2>Tres verbos, una misma tarea: que decidas con criterio</h2></div>
    <div class="verbs">
      <div class="verb"><h3>Entender</h3><p>Reunimos los datos que ya existen, públicos y propios, y los convertimos en una imagen clara de tu situación.</p></div>
      <div class="verb"><h3>Detectar</h3><p>Encontramos dónde están las oportunidades, los riesgos y el tiempo que se pierde.</p></div>
      <div class="verb"><h3>Decidir</h3><p>Te damos herramientas, formación y modelos para elegir con criterio y medir el resultado.</p></div>
    </div>
  </div>
</section>

<section class="band band-stone">
  <div class="wrap">
    <div class="paths">
      <div class="path">
        <span class="who">Para empresas</span>
        <h3>Tu equipo puede hacer más con las herramientas que ya paga</h3>
        <p>Diagnosticamos dónde aporta la IA, formamos a tus personas con tus propios casos y automatizamos las tareas que no aportan valor.</p>
        <ul><li>Diagnóstico de madurez en IA</li><li>Formación en Copilot, Claude y Power Automate</li><li>Automatización de procesos con Microsoft 365</li></ul>
        <div class="ctas"><a class="btn" href="diagnostico-360.html">Haz el Diagnóstico 360°</a><a class="more" href="empresas.html">Servicios para empresas</a></div>
      </div>
      <div class="path">
        <span class="who">Para ayuntamientos e instituciones</span>
        <h3>Un municipio pequeño merece las mismas herramientas que una capital</h3>
        <p>Construimos observatorios, cuadros de mando y gemelos digitales a la medida de tu presupuesto, con los datos públicos de tu territorio.</p>
        <ul><li>Observatorios municipales y comarcales</li><li>Gemelos digitales temáticos</li><li>Modelos de demanda para servicios públicos</li></ul>
        <div class="ctas"><a class="btn" href="territorio.html">Cómo trabajamos con el sector público</a></div>
      </div>
    </div>
  </div>
</section>

<section class="band">
  <div class="wrap split">
    <div class="stack">
      <span class="tag">Una iniciativa de Talent-ia</span>
      <h2>Cada pueblo de Ávila, en datos</h2>
      <p class="lede">Brújula Rural reúne los indicadores oficiales de cada municipio de la provincia y los conecta con las iniciativas, negocios y noticias que les afectan. Para que alcaldes, técnicos y emprendedores sepan qué está pasando y puedan compararse con municipios parecidos.</p>
      <div class="figures">
        <div class="figure"><b>{N_MUN}</b><span>municipios en la provincia</span></div>
        <div class="figure"><b>{U100_25}</b><span>tienen menos de 100 vecinos (eran {U100_10} en 2010)</span></div>
        <div class="figure"><b>{LOST}</b><span>perdieron población entre 2010 y 2025</span></div>
      </div>
      <p class="source">{SOURCE_INE}</p>
      <div class="ctas"><a class="btn" href="https://brujularural.es" target="_blank" rel="noopener">Visitar brujularural.es</a><a class="more" href="brujula-rural.html">Conocer el proyecto</a></div>
    </div>
    <figure class="map" style="margin:0">{POPMAP}{LEG_POP}</figure>
  </div>
</section>

<section class="band band-sage">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Proyectos en desarrollo</div><h2>Así aplicamos lo que proponemos</h2><p>Dos proyectos más, construidos sobre los mismos datos oficiales y la misma plataforma en Azure.</p></div>
    <div class="grid g2">
      <a class="card" href="gemelos-digitales.html">
        <span class="status">En desarrollo</span>
        <h3>Gemelo digital energético de la provincia</h3>
        <p>Los {N_MUN} municipios, su potencial solar y, por capas, la red eléctrica que los conecta. Para saber dónde cabe una nueva industria, dónde tiene sentido una comunidad energética y qué pasaría con la red antes de invertir.</p>
        <span class="more">Cómo funciona un gemelo digital</span>
      </a>
      <a class="card" href="vista.html">
        <span class="status status-earth">Definición de piloto</span>
        <h3>VISTA, transporte a demanda donde no llega el autobús</h3>
        <p>Un modelo de movilidad rural eléctrica para el Valle del Alberche y otras comarcas de Ávila, diseñado con datos oficiales de población y demanda. Talent-ia aporta la tecnología y el modelo de datos.</p>
        <span class="more">Conocer VISTA</span>
      </a>
    </div>
  </div>
</section>

<section class="band">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Cómo trabajamos</div><h2>De la conversación al resultado medido</h2></div>
    <ol class="steps">
      <li><h4>Escuchar</h4><p>Una conversación para entender tu decisión, no tu tecnología.</p></li>
      <li><h4>Diagnosticar</h4><p>Revisamos tus datos y procesos y te decimos con franqueza qué merece la pena.</p></li>
      <li><h4>Construir</h4><p>Formación, automatización u observatorio: lo mínimo que funcione, en semanas.</p></li>
      <li><h4>Medir</h4><p>Acordamos desde el inicio cómo sabremos si ha servido.</p></li>
    </ol>
  </div>
</section>

<section class="band band-stone">
  <div class="wrap split">
    <div class="stack">
      <div class="eyebrow">Formación</div>
      <h2>La IA se aprende usándola</h2>
      <p class="lede">Talleres prácticos de Copilot, Claude y Power Automate para equipos directivos, administrativos y comerciales. En tu empresa o en remoto, siempre con casos de tu sector.</p>
      <div><a class="btn" href="formacion.html">Ver el catálogo de cursos</a></div>
    </div>
    <div class="grid g2">
      <div class="card"><span class="kicker">Más solicitado</span><h3>Excel con Copilot</h3><p>De datos a decisiones en minutos, sin programar.</p></div>
      <div class="card"><span class="kicker">4 horas</span><h3>Claude para el día a día</h3><p>Documentos largos, análisis y tareas repetitivas.</p></div>
      <div class="card"><span class="kicker">Remoto</span><h3>Outlook y Teams con Copilot</h3><p>Reuniones resumidas y correo bajo control.</p></div>
      <div class="card"><span class="kicker">Sin programar</span><h3>Power Automate + IA</h3><p>Flujos entre Outlook, Excel y SharePoint.</p></div>
    </div>
  </div>
</section>

<section class="band">
  <div class="wrap split split-top">
    <div class="stack">
      <div class="eyebrow">Origen</div>
      <h2>Desde Navaluenga, a propósito</h2>
      <p class="lede">Talent-ia nació en un pueblo del Valle del Alberche. Desde aquí vemos lo que los informes describen desde lejos: servicios que se pierden, negocios sin relevo, decisiones tomadas sin datos.</p>
      <p class="lede">Este verano el fuego llegó a las puertas del pueblo. Nos recordó por qué hacemos esto: este territorio no puede permitirse decidir a ciegas.</p>
      <div><a class="more" href="quienes-somos.html">Nuestra historia</a></div>
    </div>
    <blockquote class="quote">“Un pueblo con buena tecnología no tiene que envidiar nada a una capital. Solo necesita el socio adecuado.”<cite>Jesús Trejo · Fundador de Talent-ia</cite></blockquote>
  </div>
</section>

<section class="band band-line">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Ideas</div><h2>Lo que estamos aprendiendo</h2></div>
    <div class="grid g2">
      <a class="card" href="avila-en-datos-01.html"><span class="kicker">Ávila en datos · nº 1</span><h3>{U100_25} de los {N_MUN} municipios de Ávila tienen menos de 100 vecinos</h3><p>Lo que dice el padrón de 2025 sobre el tamaño de los pueblos de la provincia.</p></a>
      <a class="card" href="ideas-diagnostico-360.html"><span class="kicker">Método</span><h3>Diagnóstico 360° de madurez en IA</h3><p>Los 10 puntos que revisamos antes de proponer ninguna solución.</p></a>
    </div>
  </div>
</section>

{closing('¿Qué decisión tienes encima de la mesa?', 'Cuéntanosla en dos líneas. Te respondemos en dos días laborables con una primera opinión honesta, aunque sea que no nos necesitas.')}
''', schema={
  '@context': 'https://schema.org', '@type': 'Organization', 'name': 'Talent-ia', 'legalName': RAZON, 'taxID': NIF,
  'url': SITE, 'logo': SITE + '/assets/logo.png', 'email': EMAIL, 'sameAs': [LINKEDIN],
  'address': {'@type': 'PostalAddress', 'addressLocality': 'Navaluenga', 'addressRegion': 'Ávila', 'addressCountry': 'ES'},
  'areaServed': ['Ávila', 'Castilla y León', 'Madrid', 'España']})

# =====================================================================
# EMPRESAS
# =====================================================================
pages['empresas.html'] = page('empresas.html', 'IA para empresas', 'Diagnóstico, formación y automatización con Microsoft 365, Copilot y Claude para pymes y equipos directivos.', page_head(
  [('index.html', 'Inicio'), (None, 'Empresas')], 'Para pymes y directivos',
  'Tu equipo puede hacer más con las herramientas que ya paga',
  'La mayoría de empresas ya paga Microsoft 365 y usa una fracción. Te ayudamos a saber dónde aporta la IA, a formar a tu gente con tus propios casos y a automatizar lo que no aporta valor.',
  '<div class="ctas" style="margin-top:8px"><a class="btn" href="diagnostico-360.html">Haz el Diagnóstico 360°</a><a class="btn btn-ghost" href="contacto.html?perfil=empresa">Hablemos</a></div>') + f'''
<section class="band">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Servicios</div><h2>Tres formas de empezar</h2><p>Puedes contratarlas por separado. Lo habitual es empezar por el diagnóstico.</p></div>
    <div class="grid g3">
      <div class="card"><span class="kicker">Antes de invertir</span><h3>Diagnóstico</h3><p>Revisamos procesos, datos, herramientas y equipo en 10 puntos. El resultado es una hoja de ruta con prioridades y mejoras rápidas, no un informe para archivar.</p><a class="more" href="ideas-diagnostico-360.html">El método</a></div>
      <div class="card"><span class="kicker">Para tu equipo</span><h3>Formación aplicada</h3><p>Talleres de Copilot, Claude y Power Automate con ejemplos de tu sector y, cuando es posible, con tus propios documentos.</p><a class="more" href="formacion.html">Ver cursos</a></div>
      <div class="card"><span class="kicker">Para tus procesos</span><h3>Automatización</h3><p>Flujos con Power Automate, SharePoint y asistentes de IA que eliminan tareas repetitivas: informes, presupuestos, clasificación de correo, atención al cliente.</p><a class="more" href="contacto.html?perfil=empresa&amp;asunto=Automatización">Proponer un proceso</a></div>
    </div>
  </div>
</section>
<section class="band band-stone">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Cómo trabajamos</div><h2>Lo mínimo que funcione, medido desde el principio</h2></div>
    <ol class="steps">
      <li><h4>Escuchar</h4><p>Hablamos con dirección y con quien hace el trabajo antes de proponer nada.</p></li>
      <li><h4>Priorizar</h4><p>Elegimos dos o tres casos de uso con impacto medible y bajo riesgo.</p></li>
      <li><h4>Construir y formar</h4><p>Implantamos y formamos a la vez, para que el equipo lo use desde el primer día.</p></li>
      <li><h4>Medir</h4><p>Revisamos con datos si ha ahorrado tiempo o mejorado resultados.</p></li>
    </ol>
  </div>
</section>
<section class="band">
  <div class="wrap split split-top">
    <div class="stack"><div class="eyebrow">Preguntas frecuentes</div><h2>Lo que nos suelen preguntar</h2></div>
    <div class="faq">
      <details><summary>¿Necesitamos comprar algo nuevo?</summary><p>Normalmente no. Empezamos por lo que ya tenéis: Microsoft 365, Excel, Outlook, Teams. Si una licencia adicional como Copilot compensa, lo decimos con números.</p></details>
      <details><summary>¿Trabajáis con empresas fuera de Madrid y Ávila?</summary><p>Sí. La formación y la consultoría pueden ser en remoto. Los talleres presenciales los hacemos en tu empresa.</p></details>
      <details><summary>¿Qué pasa con la confidencialidad de nuestros datos?</summary><p>Trabajamos con acuerdo de confidencialidad y con las herramientas y la configuración de tu organización. Si un caso no es seguro con IA, te lo decimos.</p></details>
      <details><summary>¿Cuánto se tarda en ver resultados?</summary><p>Un taller tiene efecto la misma semana. Una automatización sencilla, en pocas semanas. Acordamos plazos concretos tras el diagnóstico.</p></details>
    </div>
  </div>
</section>
{closing('Empieza por saber dónde estás', 'El Diagnóstico 360° tarda unos cinco minutos y te devuelve tus prioridades al momento.', 'diagnostico-360.html', 'Hacer el diagnóstico')}
''')

# =====================================================================
# DIAGNÓSTICO 360 (herramienta)
# =====================================================================
DIMS = [
    ('Escucha', '¿Dirección y equipos comparten qué problema queréis resolver con IA?', ['No lo hemos hablado', 'Ideas sueltas', 'Lo hemos hablado en dirección', 'Objetivo claro y compartido'], 'Reunid a dirección y a quien hace el trabajo y escribid en una página qué problema queréis resolver primero.'),
    ('Procesos', '¿Tenéis identificadas las tareas repetitivas que más tiempo consumen?', ['No', 'Las intuimos', 'Algunas, sin medir', 'Sí, y sabemos cuánto tiempo llevan'], 'Haced un inventario de las cinco tareas repetitivas que más horas consumen y estimad su tiempo semanal.'),
    ('Datos', '¿La información que usáis está ordenada y accesible?', ['Dispersa en correos y papeles', 'En Excel sueltos', 'Centralizada en parte', 'Ordenada y accesible'], 'Elegid un repositorio común (por ejemplo, SharePoint) y ordenad ahí los documentos de un proceso clave.'),
    ('Herramientas', '¿Cuánto partido sacáis a Microsoft 365 u otras herramientas que ya pagáis?', ['Correo y poco más', 'Uso básico', 'Uso habitual de varias', 'Uso avanzado'], 'Antes de comprar nada, revisad qué incluye ya vuestra suscripción y quién lo usa.'),
    ('Casos de uso', '¿Habéis probado la IA en algún caso concreto del negocio?', ['No', 'Pruebas personales', 'Algún caso en un equipo', 'Varios casos medidos'], 'Elegid un caso pequeño y medible (un informe, unas respuestas tipo) y probadlo durante dos semanas.'),
    ('Formación', '¿Vuestro equipo sabe usar asistentes de IA con criterio?', ['No', 'Unas pocas personas', 'Formación puntual', 'Formación continua'], 'Un taller práctico con vuestros propios documentos suele cambiar el uso en una semana.'),
    ('Presupuesto', '¿Hay presupuesto o tiempo reservado para mejorar con IA?', ['Ninguno', 'Por decidir', 'Algo reservado', 'Presupuesto y responsable'], 'Reservad unas horas al mes y un responsable antes de hablar de grandes inversiones.'),
    ('Contexto', '¿Vuestra conectividad y entorno permiten trabajar en la nube sin problemas?', ['Con dificultades', 'Con limitaciones', 'Bien en general', 'Sin limitaciones'], 'Si operáis en zona rural, revisad conectividad y copias de seguridad antes de llevar procesos críticos a la nube.'),
    ('Madurez digital', '¿Los procesos básicos (facturación, clientes, agenda) están digitalizados?', ['En papel', 'En parte', 'Casi todos', 'Todos e integrados'], 'Digitalizad primero lo básico: sumar IA a un proceso en papel solo añade complejidad.'),
    ('Hoja de ruta', '¿Tenéis un plan con prioridades, plazos y responsables?', ['No', 'Ideas', 'Plan sin seguimiento', 'Plan con seguimiento'], 'Convertid las tres prioridades de este diagnóstico en un plan de 90 días con un responsable para cada una.'),
]
dims_json = json.dumps([{'n': d[0], 'r': d[3]} for d in DIMS], ensure_ascii=False)
qs = []
for i, (name, q, opts, _) in enumerate(DIMS):
    o = ''.join(f'<label><input type="radio" name="d{i}" value="{v}" id="d{i}-{v}"{" required" if v == 0 else ""}><span>{t}</span></label>' for v, t in enumerate(opts))
    qs.append(f'<fieldset class="q"><legend><b>{i + 1:02d}</b>{name}. {q}</legend><div class="opts">{o}</div></fieldset>')

pages['diagnostico-360.html'] = page('diagnostico-360.html', 'Diagnóstico 360° de madurez en IA', 'Autodiagnóstico gratuito de 10 preguntas para saber dónde aporta la IA en tu empresa y por dónde empezar.', page_head(
  [('index.html', 'Inicio'), ('empresas.html', 'Empresas'), (None, 'Diagnóstico 360°')], 'Herramienta gratuita',
  'Diagnóstico 360° de madurez en IA',
  'Diez preguntas, unos cinco minutos. Al terminar verás tu nivel, cómo estás en cada dimensión y las tres prioridades por las que empezar. No pedimos datos para ver el resultado.') + f'''
<section class="band">
  <div class="wrap">
    <form id="quiz" class="quiz" novalidate>
      {''.join(qs)}
      <div><button class="btn" type="submit">Ver mi diagnóstico</button></div>
    </form>
    <script type="application/json" id="dims">{dims_json}</script>
  </div>
</section>
<section class="band band-stone" id="resultado" hidden>
  <div class="wrap split split-top">
    <div class="result">
      <div class="eyebrow">Tu resultado</div>
      <div class="score"><b data-r="score">0%</b><h2 data-r="level" style="font-size:2rem">—</h2></div>
      <p class="lede" data-r="levelText"></p>
      <div class="bars" data-r="bars"></div>
      <h3>Por dónde empezar</h3>
      <ol class="article" data-r="prios" style="padding-left:1.2em"></ol>
      <p class="source">Resultado orientativo, calculado en tu navegador a partir de tus respuestas.</p>
    </div>
    <form class="form" id="enviar-diagnostico" data-api="/api/contacto" data-ok="Recibido. Te escribimos en dos días laborables para comentar tu diagnóstico.">
      <h3>¿Lo comentamos?</h3>
      <p class="source" style="font-size:.95rem">Envíanos tu resultado y te llamamos 30 minutos para revisarlo, sin compromiso.</p>
      <div class="field"><label for="dg-nombre">Nombre</label><input id="dg-nombre" name="nombre" autocomplete="name" required></div>
      <div class="field"><label for="dg-email">Correo electrónico</label><input id="dg-email" name="email" type="email" autocomplete="email" required></div>
      <div class="field"><label for="dg-empresa">Empresa</label><input id="dg-empresa" name="organizacion" autocomplete="organization"></div>
      <input type="hidden" name="perfil" value="empresa">
      <input class="hp" type="text" name="web" tabindex="-1" autocomplete="off" aria-hidden="true">
      <label class="check"><input type="checkbox" required id="dg-priv"> <span>He leído la <a href="privacidad.html">política de privacidad</a> y acepto que Talent-ia use estos datos para responderme.</span></label>
      <button class="btn" type="submit">Enviar mi diagnóstico</button>
      <div class="form-msg" hidden role="status"></div>
    </form>
  </div>
</section>
''')

# =====================================================================
# FORMACIÓN
# =====================================================================
COURSES = [
    ('inicial', 'Más solicitado', 'Presencial o remoto', 'Excel con Copilot: de datos a decisiones en minutos', 'Fórmulas, tablas dinámicas y análisis automatizado con Copilot, sin necesidad de saber programar.', 'Equipos administrativos y financieros'),
    ('inicial', '', 'Remoto', 'Outlook y Teams con Copilot: recupera tu tiempo', 'Resúmenes de reuniones, redacción de correos y gestión de agenda asistida por IA.', 'Directivos y mandos intermedios'),
    ('inicial', '', 'Presencial o remoto', 'Word y PowerPoint con Copilot', 'De un borrador o unos datos a un documento o presentación lista para enviar, en la mitad de tiempo.', 'Equipos comerciales y de marketing'),
    ('intermedio', '', 'Remoto', 'Power Automate + IA: automatiza sin programar', 'Conecta Outlook, Excel y SharePoint para eliminar tareas repetitivas con flujos automáticos apoyados en IA.', 'Equipos operativos y administrativos'),
    ('avanzado', 'Plazas limitadas', 'Presencial o remoto · 4 h', 'Claude para el día a día de la empresa', 'Automatizar tareas, analizar documentos largos, generar contenido y apoyar decisiones con IA generativa, con casos reales del sector.', 'Directivos y equipos que quieran ir más allá de Office'),
    ('avanzado', '', 'Presencial o remoto', 'Excel con Claude: análisis y automatización a fondo', 'Limpieza de datos complejos, fórmulas avanzadas e informes completos a partir de grandes volúmenes de información, con Claude como analista de apoyo.', 'Perfiles que ya dominan Excel'),
]
LEVEL = {'inicial': 'Nivel inicial', 'intermedio': 'Nivel intermedio', 'avanzado': 'Nivel avanzado'}
cards = ''.join(f'''<article class="course" data-level="{lv}"><div class="top"><span>{LEVEL[lv]}</span><em>{badge}</em></div><div class="body"><span class="source">{fmt}</span><h3>{t}</h3><p>{d}</p><p class="for"><strong>Para:</strong> {who}</p><a class="more" href="contacto.html?perfil=empresa&amp;asunto={H.escape(t.split(':')[0])}">Pedir información</a></div></article>''' for lv, badge, fmt, t, d, who in COURSES)
pages['formacion.html'] = page('formacion.html', 'Formación en IA para empresas', 'Talleres prácticos de Copilot, Claude y Power Automate para equipos de empresa, presenciales o en remoto.', page_head(
  [('index.html', 'Inicio'), (None, 'Formación')], 'Formación',
  'La IA se aprende usándola',
  'Talleres prácticos para sacar partido a Microsoft 365 con Copilot y a Claude. En tu empresa o en remoto, con casos de tu sector y, cuando es posible, con tus propios documentos.') + f'''
<section class="band">
  <div class="wrap">
    <div class="filters" data-filters role="group" aria-label="Filtrar por nivel">
      <button type="button" data-filter="todos" aria-pressed="true">Todos</button>
      <button type="button" data-filter="inicial" aria-pressed="false">Inicial</button>
      <button type="button" data-filter="intermedio" aria-pressed="false">Intermedio</button>
      <button type="button" data-filter="avanzado" aria-pressed="false">Avanzado</button>
    </div>
    <div class="grid g3">{cards}</div>
  </div>
</section>
<section class="band band-stone">
  <div class="wrap split">
    <div class="stack"><div class="eyebrow">Formato a medida</div><h2>Un programa para todo tu equipo</h2><p class="lede">Combinamos módulos según los perfiles de tu empresa y lo impartimos en tus instalaciones o en remoto. Te enviamos una propuesta cerrada con contenidos, horas y precio.</p></div>
    <div><a class="btn" href="contacto.html?perfil=empresa&amp;asunto=Programa de formación">Pedir propuesta para mi equipo</a></div>
  </div>
</section>
''')

# =====================================================================
# TERRITORIO (hub)
# =====================================================================
pages['territorio.html'] = page('territorio.html', 'Datos para el territorio', 'Observatorios, gemelos digitales y modelos de servicio para ayuntamientos, diputaciones, grupos de acción local y asociaciones.', page_head(
  [('index.html', 'Inicio'), (None, 'Territorio')], 'Para ayuntamientos e instituciones',
  'Decidir con datos no debería depender del tamaño del municipio',
  'Ayudamos a ayuntamientos, mancomunidades, diputaciones, grupos de acción local y asociaciones a ver su territorio con claridad y a justificar sus decisiones con datos oficiales.',
  '<div class="ctas" style="margin-top:8px"><a class="btn" href="contacto.html?perfil=ayuntamiento&amp;asunto=Ficha de mi municipio">Solicitar la ficha de mi municipio</a></div>') + f'''
<section class="band band-pine">
  <div class="wrap split">
    <div class="stack">
      <div class="eyebrow">El punto de partida</div>
      <h2>Ávila, municipio a municipio</h2>
      <p>La provincia tenía {n(P10)} habitantes en 2010 y {n(P25)} en 2025. Fuera de la capital, la caída fue del {pct(REST25, REST10)} %. Pero el promedio esconde realidades muy distintas: {GAINED} municipios ganaron población en ese periodo y, entre 2024 y 2025, {GREW2425} crecieron.</p>
      <p>Para decidir bien hace falta mirar cada pueblo, no solo la media provincial.</p>
      <div class="figures">
        <div class="figure"><b>{U500_25}</b><span>de {N_MUN} municipios tienen menos de 500 habitantes</span></div>
        <div class="figure"><b>{LOST}</b><span>perdieron población entre 2010 y 2025</span></div>
        <div class="figure"><b>+{n(D2425)}</b><span>habitantes ganó la provincia entre 2024 y 2025</span></div>
      </div>
      <p class="source">{SOURCE_INE}</p>
    </div>
    <figure class="map" style="margin:0;background:#FFFFFF">{POPMAP}{LEG_POP.replace('class="legend"', 'class="legend" style="color:#4A5750"')}</figure>
  </div>
</section>
<section class="band">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Qué ofrecemos</div><h2>Tres herramientas para decidir</h2></div>
    <div class="grid g3">
      <a class="card" href="observatorios.html"><span class="kicker">Observatorios</span><h3>Ver qué está pasando</h3><p>Indicadores oficiales por municipio, comparables con pueblos parecidos y actualizados de forma automática.</p><span class="more">Observatorios</span></a>
      <a class="card" href="gemelos-digitales.html"><span class="kicker">Gemelos digitales</span><h3>Probar antes de invertir</h3><p>Réplicas digitales de un sistema (energía, movilidad, agua) para simular escenarios y comparar alternativas.</p><span class="more">Gemelos digitales</span></a>
      <a class="card" href="vista.html"><span class="kicker">Modelos de servicio</span><h3>Diseñar servicios viables</h3><p>Demanda, costes y escenarios para servicios públicos con población dispersa, como el transporte a demanda.</p><span class="more">Caso VISTA</span></a>
    </div>
  </div>
</section>
<section class="band band-stone">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Modelo de colaboración</div><h2>Nosotros construimos. La institución decide.</h2><p>Los datos del territorio son públicos y deben seguir siéndolo. Por eso trabajamos así:</p></div>
    <div class="grid g3">
      <div class="card"><h3>Gobierno público</h3><p>La entidad pública decide qué se mide, qué se publica y quién accede. Talent-ia desarrolla y opera la plataforma.</p></div>
      <div class="card"><h3>Sin datos personales</h3><p>Trabajamos con datos agregados y fuentes oficiales (INE, SEPE y otras), con secreto estadístico respetado.</p></div>
      <div class="card"><h3>Coste de municipio pequeño</h3><p>Arquitectura en Microsoft Azure dimensionada para presupuestos locales. Los datos y el código quedan a disposición de la institución.</p></div>
    </div>
  </div>
</section>
<section class="band">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Cómo empezar</div><h2>De una ficha a un servicio provincial</h2></div>
    <ol class="steps">
      <li><h4>Ficha municipal</h4><p>Te enviamos la situación de tu municipio en datos y la comparamos con los de tu comarca.</p></li>
      <li><h4>Conversación</h4><p>Presentación en el ayuntamiento o la mancomunidad para entender qué decisiones tenéis delante.</p></li>
      <li><h4>Piloto acotado</h4><p>Un cuadro de mando o un informe para una comarca, de alcance y coste pequeños.</p></li>
      <li><h4>Servicio estable</h4><p>Observatorio anual o servicio provincial compartido entre municipios.</p></li>
    </ol>
  </div>
</section>
{closing('Pide la ficha de tu municipio', 'Indícanos qué municipio o comarca representas y te enviamos su situación en datos.', 'contacto.html?perfil=ayuntamiento&amp;asunto=Ficha de mi municipio', 'Solicitar ficha')}
''')

# =====================================================================
# OBSERVATORIOS
# =====================================================================
pages['observatorios.html'] = page('observatorios.html', 'Observatorios territoriales', 'Observatorios con indicadores oficiales por municipio para ayuntamientos, diputaciones y grupos de acción local.', page_head(
  [('index.html', 'Inicio'), ('territorio.html', 'Territorio'), (None, 'Observatorios')], 'Observatorios',
  'Un observatorio vivo, no un informe que caduca',
  'Un observatorio reúne los indicadores oficiales de cada municipio, los actualiza solo y permite comparar pueblos parecidos. Sirve para priorizar inversiones, preparar convocatorias y medir el efecto de los planes.') + f'''
<section class="band">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Qué incluye</div><h2>De la fuente oficial a la decisión</h2></div>
    <div class="table-wrap"><table>
      <thead><tr><th>Pieza</th><th>Qué hace</th><th>Para quién</th></tr></thead>
      <tbody>
        <tr><td><strong>Ingesta automática</strong></td><td>Descarga y verifica los datos de las fuentes oficiales (INE, SEPE y otras) y avisa si una fuente cambia de formato.</td><td>Equipo técnico</td></tr>
        <tr><td><strong>Ficha de municipio</strong></td><td>Población, empleo y servicios de cada municipio, con su evolución y comparativa con municipios de tamaño parecido.</td><td>Alcaldes, vecinos, emprendedores</td></tr>
        <tr><td><strong>Mapa provincial</strong></td><td>Todos los municipios a la vez, agrupados por comarca, mancomunidad y tamaño.</td><td>Diputación, grupos de acción local</td></tr>
        <tr><td><strong>Servicios básicos</strong></td><td>Formulario para que cada secretaría municipal declare los servicios disponibles.</td><td>Ayuntamientos</td></tr>
        <tr><td><strong>Iniciativas vinculadas</strong></td><td>Proyectos, negocios y noticias relacionados con cada indicador, sin atribuir causas que los datos no demuestran.</td><td>Financiadores, entidades</td></tr>
        <tr><td><strong>Dashboard de evolución</strong></td><td>Seguimiento de uno o varios municipios para el grupo de usuarios autorizado.</td><td>Técnicos, financiadores</td></tr>
      </tbody>
    </table></div>
    <p class="source" style="margin-top:12px">Los valores con secreto estadístico se muestran como no publicados, nunca como cero.</p>
  </div>
</section>
<section class="band band-sage">
  <div class="wrap feature">
    <div class="media" style="background:#FFFFFF;padding:16px;display:flex;align-items:center">{POPMAP}</div>
    <div class="body">
      <span class="tag">Ejemplo en marcha</span>
      <h2>Brújula Rural, primera edición: Ávila</h2>
      <p>Nuestro observatorio propio de la provincia de Ávila. Ya integra el padrón del INE de 2010 a 2025 y el paro registrado del SEPE de los {N_MUN} municipios, verificados contra los totales provinciales.</p>
      <div class="ctas"><a class="btn" href="brujula-rural.html">Ver el proyecto</a><a class="more" href="https://brujularural.es" target="_blank" rel="noopener">brujularural.es</a></div>
    </div>
  </div>
</section>
{closing('¿Quieres un observatorio para tu comarca?', 'Empezamos con una ficha y un piloto acotado. Si funciona, crece.', 'contacto.html?perfil=institucion&amp;asunto=Observatorio', 'Hablemos')}
''')

# =====================================================================
# GEMELOS DIGITALES
# =====================================================================
leg_solar = '<div class="legend">' + ''.join(
    f'<span><i style="background:{c}"></i>{lab}</span>' for c, lab in zip(SOLPAL, [
        f'menos de {n(round(SOLCUTS[0]))}', f'{n(round(SOLCUTS[0]))}–{n(round(SOLCUTS[1]))}',
        f'{n(round(SOLCUTS[1]))}–{n(round(SOLCUTS[2]))}', f'más de {n(round(SOLCUTS[2]))}'])) + '<span>kWh al año por kWp instalado</span></div>'
pages['gemelos-digitales.html'] = page('gemelos-digitales.html', 'Gemelos digitales', 'Gemelos digitales territoriales para probar decisiones de energía, movilidad o servicios antes de invertir.', page_head(
  [('index.html', 'Inicio'), ('territorio.html', 'Territorio'), (None, 'Gemelos digitales')], 'Gemelos digitales',
  'Probar una decisión antes de tomarla',
  'Un gemelo digital es una réplica de un sistema real (una red eléctrica, un servicio de transporte, un territorio) alimentada con datos. No es una maqueta en 3D: es una herramienta para preguntar «¿qué pasaría si…?» y comparar respuestas.') + f'''
<section class="band">
  <div class="wrap split">
    <div class="stack">
      <span class="status">En desarrollo</span>
      <h2>Gemelo digital energético de la provincia de Ávila</h2>
      <p class="lede">Lo estamos construyendo con una entidad pública provincial. La primera capa ya reúne los {N_MUN} municipios con su población y su potencial solar. Las siguientes añaden la red eléctrica, el catastro y la generación existente.</p>
      <p class="source">Potencial solar estimado por PVGIS (Comisión Europea, JRC) para 1 kWp con inclinación óptima, radiación 2005–2023. Producción anual de {n(round(min(EY)))} a {n(round(max(EY)))} kWh por kWp según el municipio.</p>
    </div>
    <figure class="map" style="margin:0">{SOLARMAP}{leg_solar}</figure>
  </div>
</section>
<section class="band band-stone">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Para qué sirve</div><h2>Decisiones que apoya</h2></div>
    <div class="grid g2">
      <div class="card"><h3>¿Dónde cabe una nueva industria?</h3><p>Capacidad de acceso a la red y candidatos de conexión, con informes de emplazamiento para inversores.</p></div>
      <div class="card"><h3>¿Dónde tiene sentido una comunidad energética?</h3><p>Cruce de potencial solar, consumo y población para priorizar municipios y edificios.</p></div>
      <div class="card"><h3>¿Qué pasa con la red en cada escenario?</h3><p>Simulación eléctrica y planificación para comparar alternativas antes de comprometer inversión.</p></div>
      <div class="card"><h3>¿Qué dice la documentación?</h3><p>Un asistente de IA que busca en la documentación técnica y explica el porqué de cada recomendación.</p></div>
    </div>
  </div>
</section>
<section class="band">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Cómo se construye</div><h2>Capa a capa, con datos verificables</h2><p>Cada capa se entrega y se valida antes de pasar a la siguiente.</p></div>
    <ol class="steps">
      <li><h4>Datos</h4><p>Lago de datos con fuentes oficiales de red, territorio y generación, verificadas en cada carga.</p></li>
      <li><h4>Mapa</h4><p>Visor geográfico multicapa sobre una base de datos espacial.</p></li>
      <li><h4>Modelo</h4><p>Modelo de la red y motor de simulación de escenarios.</p></li>
      <li><h4>Inteligencia</h4><p>Asistente de IA, recomendaciones y predicción sobre lo anterior.</p></li>
    </ol>
  </div>
</section>
{closing('¿Una decisión que convendría simular primero?', 'Energía, movilidad, agua o servicios: proponnos un piloto en tu comarca.', 'contacto.html?perfil=institucion&amp;asunto=Piloto de gemelo digital', 'Proponer un piloto')}
''')

# =====================================================================
# PROYECTOS
# =====================================================================
pages['proyectos.html'] = page('proyectos.html', 'Proyectos', 'Brújula Rural, el gemelo digital energético, VISTA y nuestro laboratorio de ingeniería.', page_head(
  [('index.html', 'Inicio'), (None, 'Proyectos')], 'Proyectos',
  'Lo que estamos construyendo',
  'Proyectos propios y en colaboración en los que aplicamos lo que proponemos. Contamos su estado real: ninguno se llama caso de éxito hasta que tiene resultados que su entidad acepte publicar.') + f'''
<section class="band">
  <div class="wrap" style="display:grid;gap:72px">
    <div class="feature">
      <div class="media" style="background:#FFFFFF;border:1px solid var(--line);padding:16px;display:flex;align-items:center">{POPMAP}</div>
      <div class="body"><div class="tags"><span class="tag">Territorio</span><span class="status">MVP en desarrollo</span></div><h2>Brújula Rural</h2><p>Observatorio territorial de la provincia de Ávila: indicadores oficiales por municipio, iniciativas vinculadas y un dashboard de evolución para técnicos, ayuntamientos y financiadores.</p><a class="more" href="brujula-rural.html">Ver el proyecto</a></div>
    </div>
    <div class="feature flip">
      <div class="media" style="background:#FFFFFF;border:1px solid var(--line);padding:16px;display:flex;align-items:center">{SOLARMAP}</div>
      <div class="body"><div class="tags"><span class="tag">Territorio · Energía</span><span class="status">En desarrollo</span></div><h2>Gemelo digital energético</h2><p>Plataforma de decisión energética para la provincia de Ávila: potencial solar, red eléctrica, emplazamientos industriales y simulación de escenarios.</p><a class="more" href="gemelos-digitales.html">Ver el proyecto</a></div>
    </div>
    <div class="feature">
      <div class="media"><img src="assets/vista.jpg" alt="Ilustración de una furgoneta eléctrica por una carretera de la provincia de Ávila" width="960" height="720" loading="lazy"></div>
      <div class="body"><div class="tags"><span class="tag">Movilidad</span><span class="status status-earth">Definición de piloto</span></div><h2>VISTA</h2><p>Transporte a demanda, eléctrico y disponible todos los días, para municipios rurales sin transporte regular suficiente.</p><a class="more" href="vista.html">Ver el proyecto</a></div>
    </div>
  </div>
</section>
<section class="band band-stone">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Laboratorio</div><h2>Ingeniería de sensores y dispositivos</h2><p>Proyectos de IoT con los que exploramos cómo medir el territorio y sus infraestructuras.</p></div>
    <div class="grid g3">
      <a class="card" href="laboratorio.html#remora"><span class="kicker">IoT · Infraestructuras</span><h3>Rémora</h3><p>Dispositivo que se acopla a infraestructuras públicas existentes para anticipar su mantenimiento.</p></a>
      <a class="card" href="laboratorio.html#tornillo"><span class="kicker">IoT · Edge</span><h3>Tornillo Inteligente</h3><p>Sensor embebido en una fijación estándar para vigilar la integridad estructural.</p></a>
      <a class="card" href="laboratorio.html#manadas"><span class="kicker">Territorio · Fauna</span><h3>Control de Manadas</h3><p>Seguimiento de manadas de lobos para conciliar conservación y ganadería.</p></a>
    </div>
  </div>
</section>
''')

# =====================================================================
# BRÚJULA RURAL
# =====================================================================
pages['brujula-rural.html'] = page('brujula-rural.html', 'Brújula Rural', 'Brújula Rural, observatorio territorial de los municipios de Ávila con datos oficiales del INE y del SEPE. Una iniciativa de Talent-ia.', page_head(
  [('index.html', 'Inicio'), ('proyectos.html', 'Proyectos'), (None, 'Brújula Rural')], 'Una iniciativa de Talent-ia',
  'Brújula Rural: cada pueblo de Ávila, en datos',
  'Observatorio territorial de la provincia de Ávila. Reúne indicadores oficiales por municipio, los vincula con iniciativas, negocios y noticias, y ofrece un dashboard de evolución para técnicos, ayuntamientos y financiadores.',
  '<div class="tags" style="margin-top:6px"><span class="status">MVP en desarrollo · primera edición: Ávila</span></div>') + f'''
<section class="band">
  <div class="wrap split">
    <div class="stack">
      <div class="eyebrow">Datos ya integrados</div>
      <h2>{N_MUN} municipios, quince años de padrón</h2>
      <p class="lede">El observatorio parte de datos oficiales verificados, no de estimaciones.</p>
      <div class="table-wrap"><table>
        <thead><tr><th>Fuente</th><th>Contenido</th><th>Periodo</th></tr></thead>
        <tbody>
          <tr><td>INE, padrón municipal</td><td>Población a 1 de enero de los {N_MUN} municipios</td><td>2010–2025</td></tr>
          <tr><td>SEPE, paro registrado</td><td>Media anual por municipio</td><td>2010–2025</td></tr>
          <tr><td>SEPE, paro registrado</td><td>Dato mensual por municipio</td><td>enero 2025 – agosto 2026</td></tr>
        </tbody>
      </table></div>
      <p class="source">Cada carga se comprueba contra el total provincial. Los valores protegidos por secreto estadístico se guardan como no publicados, nunca como cero.</p>
    </div>
    <figure class="map" style="margin:0">{POPMAP}{LEG_POP}</figure>
  </div>
</section>
<section class="band band-stone">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Qué tendrá</div><h2>Para quién y para qué</h2></div>
    <div class="grid g3">
      <div class="card"><h3>Vecinos y emprendedores</h3><p>Ficha pública de cada municipio y mapa provincial para conocer la situación real de cada pueblo antes de instalarse o emprender.</p></div>
      <div class="card"><h3>Ayuntamientos</h3><p>Acceso para declarar los servicios básicos del municipio y dar de alta iniciativas vinculadas a sus indicadores.</p></div>
      <div class="card"><h3>Técnicos y financiadores</h3><p>Dashboard de evolución de uno o varios municipios, informes municipales y estimación orientativa del impacto de una iniciativa, con supuestos visibles.</p></div>
    </div>
  </div>
</section>
<section class="band">
  <div class="wrap split split-top">
    <div class="stack"><div class="eyebrow">Modelo</div><h2>Talent-ia lo desarrolla. Una entidad del territorio lo gobierna.</h2></div>
    <div class="prose">
      <p>Brújula Rural está pensada para que la gestione una entidad pública o una asociación del territorio, que decide qué se publica y quién accede. Talent-ia desarrolla la plataforma y la mantiene sobre Microsoft Azure.</p>
      <p>La movilidad laboral que calcula el observatorio alimentará el diseño de rutas de <a href="vista.html">VISTA</a>, y el modelo está preparado para ampliarse a otras provincias de Castilla y León.</p>
      <div class="ctas"><a class="btn" href="https://brujularural.es" target="_blank" rel="noopener">Visitar brujularural.es</a><a class="btn btn-ghost" href="contacto.html?perfil=institucion&amp;asunto=Brújula Rural">Colaborar con Brújula Rural</a></div>
    </div>
  </div>
</section>
''')

# =====================================================================
# VISTA
# =====================================================================
pages['vista.html'] = page('vista.html', 'VISTA, movilidad rural a demanda', 'VISTA, transporte a demanda eléctrico para municipios rurales de Ávila sin transporte regular suficiente. Proyecto en definición de piloto.', page_head(
  [('index.html', 'Inicio'), ('proyectos.html', 'Proyectos'), (None, 'VISTA')], 'Movilidad rural',
  'VISTA: transporte a demanda donde no llega el autobús',
  'Un servicio de transporte a demanda con vehículos eléctricos, disponible todos los días, para conectar los pueblos de Ávila que hoy no tienen transporte regular suficiente.',
  '<div class="tags" style="margin-top:6px"><span class="status status-earth">Definición de piloto</span></div>') + f'''
<section class="band">
  <div class="wrap feature">
    <div class="media"><img src="assets/vista.jpg" alt="Ilustración de una furgoneta eléctrica por una carretera de la provincia de Ávila" width="960" height="720" loading="lazy"></div>
    <div class="body">
      <h2>El reto</h2>
      <p>En muchos municipios pequeños no hay autobús, o pasa en horarios que no sirven para ir al médico, al trabajo o a hacer un trámite. Buena parte de sus vecinos son mayores y no conducen.</p>
      <h2 style="margin-top:12px">La propuesta</h2>
      <p>El vecino reserva por app o por teléfono. Un vehículo eléctrico lo recoge en su pueblo y lo lleva al centro comarcal más cercano, donde enlaza con la red de autobuses de la Junta. Sin rutas fijas: los viajes se combinan según la demanda.</p>
    </div>
  </div>
</section>
<section class="band band-stone">
  <div class="wrap">
    <div class="head"><div class="eyebrow">Qué aporta Talent-ia</div><h2>Datos y tecnología para un servicio viable</h2></div>
    <div class="grid g3">
      <div class="card"><h3>Análisis de zonas</h3><p>Áreas de influencia de cada centro comarcal con población del INE y los datos del plan de transporte a la demanda de la Diputación de Ávila.</p></div>
      <div class="card"><h3>Modelo de viabilidad</h3><p>Escenarios de demanda, costes e ingresos para dimensionar la flota y el contrato de servicio.</p></div>
      <div class="card"><h3>Aplicación</h3><p>App de pasajero y plataforma de gestión en desarrollo, con reserva, combinación de viajes y validación del empadronamiento.</p></div>
    </div>
  </div>
</section>
<section class="band">
  <div class="wrap split split-top">
    <div class="stack"><div class="eyebrow">Estado</div><h2>Dónde estamos</h2></div>
    <div class="prose">
      <p>VISTA está en fase de definición del piloto, con Navaluenga propuesto como primer centro comarcal en el Valle del Alberche. Las cifras de demanda y financiación se publicarán cuando estén validadas.</p>
      <p>VISTA se desarrolla como proyecto propio, separado de los servicios de consultoría de Talent-ia. Talent-ia aporta la tecnología y el modelo de datos.</p>
      <div><a class="btn" href="contacto.html?perfil=institucion&amp;asunto=VISTA">Hablar de un servicio en mi comarca</a></div>
    </div>
  </div>
</section>
''')

# =====================================================================
# LABORATORIO
# =====================================================================
LAB = [
    ('remora', 'remora.jpg', 'Ilustración de un sensor IoT en una infraestructura pública', 'IoT · Infraestructuras', 'Rémora', 'Dispositivo IoT que se acopla a infraestructuras públicas ya existentes para monitorizarlas y anticipar su mantenimiento. Combina sensores, aprendizaje automático y un gemelo digital de la infraestructura para detectar fallos antes de que ocurran, sin obra nueva y pensado para presupuestos municipales.'),
    ('tornillo', 'tornillo.jpg', 'Ilustración de un tornillo industrial con sensor embebido', 'IoT · Edge computing', 'Tornillo Inteligente', 'Sensor embebido en un elemento de fijación estándar que vigila en tiempo real la integridad estructural de la instalación donde se coloca, con aplicación civil e industrial.'),
    ('manadas', 'manadas.jpg', 'Ilustración de un lobo ibérico con collar de seguimiento', 'Territorio · Fauna', 'Control de Manadas', 'Dispositivo IoT para el seguimiento de manadas de lobos, pensado para conciliar la conservación de la fauna con la seguridad de la ganadería en el medio rural.'),
]
labhtml = ''.join(f'''<div class="feature{' flip' if i % 2 else ''}" id="{a}"><div class="media"><img src="assets/{img}" alt="{alt}" width="960" height="720" loading="lazy"></div><div class="body"><span class="tag">{tag}</span><h2>{t}</h2><p>{d}</p></div></div>''' for i, (a, img, alt, tag, t, d) in enumerate(LAB))
pages['laboratorio.html'] = page('laboratorio.html', 'Laboratorio', 'Proyectos de ingeniería IoT de Talent-ia: Rémora, Tornillo Inteligente y Control de Manadas.', page_head(
  [('index.html', 'Inicio'), ('proyectos.html', 'Proyectos'), (None, 'Laboratorio')], 'Laboratorio',
  'Medir el territorio y sus infraestructuras',
  'En el laboratorio desarrollamos dispositivos y sensores que generan los datos que luego alimentan observatorios y gemelos digitales.') + f'''
<section class="band"><div class="wrap" style="display:grid;gap:72px">{labhtml}</div></section>
{closing('¿Te interesa alguno de estos desarrollos?', 'Buscamos entidades con las que probarlos en condiciones reales.', 'contacto.html?perfil=otro&amp;asunto=Laboratorio', 'Contactar')}
''')

# =====================================================================
# IDEAS + ARTÍCULOS
# =====================================================================
pages['ideas.html'] = page('ideas.html', 'Ideas', 'Análisis, datos del territorio y métodos de Talent-ia sobre IA aplicada a empresa y territorio.', page_head(
  [('index.html', 'Inicio'), (None, 'Ideas')], 'Ideas',
  'Lo que estamos aprendiendo',
  'Datos del territorio, métodos de trabajo y análisis sobre IA aplicada. Lo que compartimos en LinkedIn, ampliado aquí.') + f'''
<section class="band"><div class="wrap">
  <a class="post" href="avila-en-datos-01.html"><span class="meta">Ávila en datos · nº 1 · octubre de 2026</span><h3>{U100_25} de los {N_MUN} municipios de Ávila tienen menos de 100 vecinos</h3><p>En 2010 eran {U100_10}. Lo que dice el padrón de 2025 sobre el tamaño de los pueblos de la provincia, y lo que no dice.</p></a>
  <a class="post" href="ideas-diagnostico-360.html"><span class="meta">Método · 6 de agosto de 2026</span><h3>Diagnóstico 360° de madurez en IA</h3><p>La metodología que usamos antes de proponer ninguna solución: 10 puntos para entender dónde está realmente tu negocio.</p></a>
  <div class="note" style="margin-top:36px">¿Quieres recibir «Ávila en datos» cada mes? <a href="contacto.html?perfil=otro&amp;asunto=Suscripción a Ávila en datos">Pídelo aquí</a> y te avisamos de cada número.</div>
</div></section>
''')

pages['avila-en-datos-01.html'] = page('avila-en-datos-01.html', f'{U100_25} de los {N_MUN} municipios de Ávila tienen menos de 100 vecinos', f'Ávila en datos nº 1: en 2025, {U100_25} municipios de la provincia tienen menos de 100 habitantes, frente a {U100_10} en 2010, según el padrón del INE.', page_head(
  [('index.html', 'Inicio'), ('ideas.html', 'Ideas'), (None, 'Ávila en datos · nº 1')], 'Ávila en datos · nº 1 · octubre de 2026',
  f'{U100_25} de los {N_MUN} municipios de Ávila tienen menos de 100 vecinos',
  f'En 2010 eran {U100_10}. El padrón de 2025 confirma que la provincia es, sobre todo, una provincia de pueblos muy pequeños.') + f'''
<section class="band"><div class="wrap split split-top">
  <article class="article">
    <p>Según las cifras oficiales del padrón del INE a 1 de enero de 2025, {U100_25} de los {N_MUN} municipios de la provincia de Ávila tienen menos de 100 habitantes. En 2010 eran {U100_10}. Si se amplía el umbral a 500 habitantes, son {U500_25} municipios, más de ocho de cada diez.</p>
    <p>La provincia tenía {n(P10)} habitantes en 2010 y {n(P25)} en 2025, {n(P10 - P25)} menos ({pct(P25, P10)} %). La capital pasó de {n(pad[CAP][2010])} a {n(pad[CAP][2025])} habitantes; el resto de la provincia, de {n(REST10)} a {n(REST25)} ({pct(REST25, REST10)} % menos).</p>
    <p>La tendencia no es uniforme. Entre 2010 y 2025, {LOST} municipios perdieron población y {GAINED} la ganaron. En el último año la provincia sumó {n(D2425)} habitantes y {GREW2425} municipios crecieron. En pueblos tan pequeños, una o dos familias cambian mucho los porcentajes, por eso conviene mirar siempre la cifra absoluta.</p>
    <h2>Por qué importa</h2>
    <p>Un servicio, una inversión o una ayuda no tienen el mismo sentido en un municipio de 60 habitantes que en uno de 600. Con la mitad de los municipios por debajo de 115 habitantes, las decisiones provinciales necesitan datos municipio a municipio.</p>
    <p>Puedes consultar la evolución de cada municipio en <a href="brujula-rural.html">Brújula Rural</a>.</p>
    <p class="source">Fuente: INE, cifras oficiales de población de los municipios españoles (padrón a 1 de enero, tabla 2858), años 2010 a 2025. Elaboración de Talent-ia. La suma de los municipios coincide con el total provincial publicado por el INE.</p>
  </article>
  <figure class="map" style="margin:0">{POPMAP}{LEG_POP}</figure>
</div></section>
''')

pages['ideas-diagnostico-360.html'] = page('ideas-diagnostico-360.html', 'Diagnóstico 360° de madurez en IA: el método', 'Los 10 puntos que revisa Talent-ia antes de proponer un proyecto de IA en una empresa.', page_head(
  [('index.html', 'Inicio'), ('ideas.html', 'Ideas'), (None, 'Diagnóstico 360°')], 'Método · 6 de agosto de 2026',
  'Diagnóstico 360° de madurez en IA',
  'Antes de proponer un proyecto de IA, escuchamos. Este es el marco de 10 puntos que usamos para saber dónde está tu negocio hoy y dónde tiene sentido que la IA entre primero, sea una empresa en Madrid o un negocio en el Valle del Alberche.') + '''
<section class="band"><div class="wrap split split-top">
  <article class="article">
    <p>El resultado no es un informe genérico, sino una hoja de ruta con prioridades claras y mejoras rápidas identificadas desde el primer día. El método tiene cuatro fases: conocer, evaluar, priorizar y transformar.</p>
    <h2>Los 10 puntos</h2>
    <ol>
      <li><strong>Escuchar.</strong> Reunión con dirección, equipos y usuarios clave antes de proponer nada.</li>
      <li><strong>Procesos.</strong> Mapear tareas repetitivas y cuellos de botella donde la IA aporta valor real y medible.</li>
      <li><strong>Datos.</strong> Qué información existe hoy, en qué estado y qué haría falta para usarla con IA.</li>
      <li><strong>Herramientas actuales.</strong> Uso real de Copilot, Claude, Excel y Power Automate: no lo que se compró, sino lo que se usa.</li>
      <li><strong>Casos de uso de IA.</strong> Dónde el impacto es medible y realista, no dónde suena mejor en una presentación.</li>
      <li><strong>Formación y adopción.</strong> Nivel de manejo del equipo, resistencias al cambio y brechas de competencias.</li>
      <li><strong>Presupuesto.</strong> Inversión actual, su distribución y el margen real para un proyecto de IA.</li>
      <li><strong>Territorio y contexto.</strong> Infraestructura, conectividad y la realidad de operar en entorno rural o urbano.</li>
      <li><strong>Madurez digital.</strong> Nivel de digitalización de base: sin esto claro, sumar IA solo añade complejidad.</li>
      <li><strong>Hoja de ruta priorizada.</strong> Plan concreto con mejoras rápidas primero, indicadores y responsables.</li>
    </ol>
    <h2>Qué obtienes</h2>
    <p>Visión clara, decisiones informadas, riesgos reducidos, inversión optimizada, un equipo más capaz y un negocio preparado para crecer.</p>
    <p>«No se trata de tener más tecnología. Se trata de tomar mejores decisiones, con visión completa y aplicada a tu territorio.»</p>
  </article>
  <div class="card" style="position:sticky;top:96px"><span class="kicker">Pruébalo</span><h3>Hazte el autodiagnóstico</h3><p>Una versión breve de este método, en diez preguntas. Ves tu resultado al momento.</p><a class="btn" href="diagnostico-360.html">Empezar</a></div>
</div></section>
''')

# =====================================================================
# QUIÉNES SOMOS
# =====================================================================
MANIF = [
    'Un pueblo no es un problema que resolver. Es un lugar donde vivir, trabajar y emprender.',
    'Decidir sin datos no es prudencia. Es suerte.',
    'La mejor tecnología no debe depender del tamaño del municipio ni de la empresa.',
    'La inteligencia artificial es una herramienta. Lo que importa es la decisión que ayuda a tomar.',
    'Los datos públicos son de todos. Los devolvemos al territorio de forma clara y útil.',
    'No vendemos lo que no hemos construido. Enseñamos lo que funciona y decimos lo que no.',
    'El talento no tiene código postal. Se puede hacer trabajo de primer nivel desde un pueblo de Ávila.',
    'Medimos el éxito en decisiones mejores, no en horas facturadas ni en pantallas entregadas.',
]
pages['quienes-somos.html'] = page('quienes-somos.html', 'Quiénes somos', 'Talent-ia nació en Navaluenga (Ávila). Ayudamos a empresas, instituciones y territorios a decidir mejor con datos e inteligencia artificial.', page_head(
  [('index.html', 'Inicio'), (None, 'Quiénes somos')], 'Quiénes somos',
  'Desde Navaluenga, a propósito',
  'Talent-ia ayuda a empresas, instituciones y territorios a entender mejor su realidad y tomar decisiones más inteligentes, combinando datos, inteligencia artificial y conocimiento del terreno.') + f'''
<section class="band"><div class="wrap split split-top">
  <div class="stack"><div class="eyebrow">Nuestra historia</div><h2>Lo que vemos cada día</h2></div>
  <div class="prose">
    <p>Talent-ia nació en Navaluenga, un pueblo del Valle del Alberche, en la provincia de Ávila. Desde aquí vemos cada día lo que los informes describen desde lejos: servicios que se pierden, negocios que cierran por falta de relevo, decisiones públicas tomadas sin datos porque nadie tiene tiempo ni herramientas para reunirlos.</p>
    <p>Nos dedicamos a cambiar eso. Formamos a empresas para que la inteligencia artificial trabaje para ellas. Y construimos herramientas para que ayuntamientos e instituciones vean su territorio con claridad: quién vive en él, cómo se mueve, qué le falta y qué podría funcionar.</p>
    <p>Así nacieron Brújula Rural, el observatorio de los municipios de Ávila, y VISTA, un modelo de transporte a demanda para pueblos donde no llega el autobús.</p>
    <p>Este verano el fuego llegó a las puertas de Navaluenga. Nos recordó por qué hacemos esto: este territorio no puede permitirse decidir a ciegas.</p>
  </div>
</div></section>
<section class="band band-pine"><div class="wrap">
  <div class="head"><div class="eyebrow">Manifiesto</div><h2>En qué creemos</h2></div>
  <ol class="steps" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr))">{''.join(f'<li><p style="color:#FFFFFF;font-size:1.05rem">{m}</p></li>' for m in MANIF)}</ol>
</div></section>
<section class="band"><div class="wrap">
  <div class="head"><div class="eyebrow">Equipo</div><h2>Quiénes lo hacen</h2></div>
  <div class="grid g2">
    <div class="card"><span class="kicker">Fundador y director general</span><h3>Jesús Trejo García</h3><p>Analista de proyectos de desarrollo. Trabaja con Microsoft 365, SharePoint y Azure, y combina metodologías de desarrollo con DevOps para llevar los proyectos de la idea a producción.</p></div>
    <div class="card"><span class="kicker">Director de Desarrollo de Negocio</span><h3>Jesús Martínez</h3><p>Socio de Talent-ia y responsable del desarrollo de negocio.</p></div>
  </div>
</div></section>
<section class="band band-stone"><div class="wrap split">
  <div class="stack"><div class="eyebrow">Dónde estamos</div><h2>Navaluenga y Madrid</h2><p class="lede">Atención presencial en Ávila y Madrid, y en remoto en cualquier lugar.</p></div>
  <div class="figures" style="grid-template-columns:repeat(2,minmax(0,1fr))">
    <div class="figure"><b style="font-size:1.8rem">Navaluenga</b><span>Valle del Alberche, Ávila</span></div>
    <div class="figure"><b style="font-size:1.8rem">Madrid</b><span>Atención a empresas</span></div>
  </div>
</div></section>
{closing('Hablemos', 'Si compartes cómo vemos el territorio o tienes una decisión entre manos, escríbenos.')}
''')

# =====================================================================
# CONTACTO
# =====================================================================
pages['contacto.html'] = page('contacto.html', 'Contacto', 'Cuéntanos qué decisión tienes entre manos. Respondemos en dos días laborables.', page_head(
  [('index.html', 'Inicio'), (None, 'Contacto')], 'Contacto',
  '¿Qué decisión tienes encima de la mesa?',
  'Cuéntanosla en dos líneas. Te respondemos en dos días laborables con una primera opinión honesta, aunque sea que no nos necesitas.') + f'''
<section class="band"><div class="wrap split split-top">
  <form class="form" id="contacto-form" data-api="/api/contacto">
    <fieldset class="field" style="border:0;padding:0;margin:0">
      <legend>Escribo como</legend>
      <div class="choice">
        <label><input type="radio" name="perfil" value="empresa" id="p-empresa" required checked><span>Empresa</span></label>
        <label><input type="radio" name="perfil" value="ayuntamiento" id="p-ayto"><span>Ayuntamiento</span></label>
        <label><input type="radio" name="perfil" value="institucion" id="p-inst"><span>Institución o asociación</span></label>
        <label><input type="radio" name="perfil" value="otro" id="p-otro"><span>Otro</span></label>
      </div>
    </fieldset>
    <div class="grid g2" style="gap:16px">
      <div class="field"><label for="c-nombre">Nombre</label><input id="c-nombre" name="nombre" autocomplete="name" required></div>
      <div class="field"><label for="c-email">Correo electrónico</label><input id="c-email" name="email" type="email" autocomplete="email" required></div>
    </div>
    <div class="field"><label for="c-org">Empresa, municipio o entidad</label><input id="c-org" name="organizacion" autocomplete="organization"></div>
    <div class="field"><label for="c-mensaje">Mensaje</label><textarea id="c-mensaje" name="mensaje" required maxlength="3000"></textarea><small>Qué necesitas decidir, para cuándo y cualquier dato que nos ayude.</small></div>
    <input class="hp" type="text" name="web" tabindex="-1" autocomplete="off" aria-hidden="true">
    <label class="check"><input type="checkbox" required id="c-priv"> <span>He leído la <a href="privacidad.html">política de privacidad</a> y acepto que Talent-ia use estos datos para responderme.</span></label>
    <div><button class="btn" type="submit">Enviar mensaje</button></div>
    <div class="form-msg" hidden role="status"></div>
  </form>
  <div class="stack">
    <div class="eyebrow">También puedes</div>
    <h3>Escribirnos</h3><p class="lede" style="user-select:all">{EMAIL}</p>
    <h3 style="margin-top:12px">Seguirnos</h3><p class="lede"><a href="{LINKEDIN}" target="_blank" rel="noopener">Talent-ia en LinkedIn</a></p>
    <h3 style="margin-top:12px">Visitarnos</h3><p class="lede">Navaluenga (Ávila) y Madrid. Atención presencial o remota.</p>
  </div>
</div></section>
''')

# =====================================================================
# LEGALES (contenido existente, con cabecera y pie nuevos)
# =====================================================================
def legal(file, title, desc):
    src = (HERE / 'legal' / file).read_text(encoding='utf-8')
    body = src.split('</header>', 1)[1].split('<footer', 1)[0]
    body = re.sub(r'<div class="legal-nav">[\s\S]*?</div>', '', body, count=1)
    body = body.replace('<div class="legal-wrap">', '', 1)
    body = body.rsplit('</div>', 1)[0]
    body = body.replace('class="updated"', 'class="meta"')
    if file == 'privacidad.html':
        body = body.replace('agosto de 2026', 'octubre de 2026')
        body = body.replace('a través de los enlaces de contacto del sitio web', 'a través de los formularios de contacto y del Diagnóstico 360° del sitio web')
        body = body.replace('incluida cualquier información sobre el curso o proyecto por el que preguntes).',
                            'incluida cualquier información sobre el curso o proyecto por el que preguntes, el tipo de entidad que representas y, si decides enviarlo, el resultado de tu Diagnóstico 360°). El Diagnóstico 360° se calcula en tu navegador: tus respuestas no se envían a menos que pulses «Enviar mi diagnóstico».')
        body = body.replace('Microsoft Azure / GitHub para el alojamiento del sitio web)', 'Microsoft Azure / GitHub para el alojamiento del sitio web y el almacenamiento de los mensajes enviados por formulario)')
    return page(file, title, desc, f'<section class="band"><div class="wrap"><div class="crumbs" style="margin-bottom:18px"><a href="index.html">Inicio</a> / {title}</div><div class="legal">{body}</div></div></section>')


pages['aviso-legal.html'] = legal('aviso-legal.html', 'Aviso legal', 'Aviso legal de talent-ia.com.')
pages['privacidad.html'] = legal('privacidad.html', 'Política de privacidad', 'Política de privacidad de talent-ia.com.')
pages['cookies.html'] = legal('cookies.html', 'Política de cookies', 'Política de cookies de talent-ia.com.')

pages['404.html'] = page('404.html', 'Página no encontrada', 'La página que buscas no existe.', page_head(
  [('index.html', 'Inicio'), (None, 'No encontrada')], 'Error 404', 'Esta página no existe o ha cambiado de sitio',
  'Hemos reorganizado la web. Prueba desde el inicio o escríbenos si buscabas algo concreto.',
  '<div class="ctas" style="margin-top:8px"><a class="btn" href="index.html">Ir al inicio</a><a class="btn btn-ghost" href="contacto.html">Contacto</a></div>'))

# ---------- Escritura ----------
# Las imágenes, site.css y site.js viven en site/assets y se editan ahí; el generador solo reescribe las páginas.
OUT.mkdir(parents=True, exist_ok=True)
for f, htmltext in pages.items():
    (OUT / f).write_text(htmltext, encoding='utf-8')

if not PREVIEW:
    routes = [{'route': '/noticias.html', 'redirect': '/ideas.html', 'statusCode': 301},
              {'route': '/noticias', 'redirect': '/ideas.html', 'statusCode': 301},
              {'route': '/articulos.html', 'redirect': '/ideas.html', 'statusCode': 301}]
    for f in pages:
        if f not in ('index.html', '404.html'):
            routes.append({'route': '/' + f[:-5], 'rewrite': '/' + f})
    cfg = {
        'routes': routes,
        'navigationFallback': {'rewrite': '/404.html', 'exclude': ['/assets/*', '/api/*', '*.{css,js,png,jpg,ico,xml,txt,json}']},
        'responseOverrides': {'404': {'rewrite': '/404.html', 'statusCode': 404}},
        'globalHeaders': {
            'X-Content-Type-Options': 'nosniff',
            'Referrer-Policy': 'strict-origin-when-cross-origin',
            'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
        },
        'mimeTypes': {'.json': 'application/json'},
        'platform': {'apiRuntime': 'node:20'},
    }
    (OUT / 'staticwebapp.config.json').write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding='utf-8')
    urls = ''.join(f'  <url><loc>{SITE}/{"" if f == "index.html" else f}</loc><changefreq>monthly</changefreq><priority>{"1.0" if f == "index.html" else "0.7"}</priority></url>\n'
                   for f in pages if f not in ('404.html',))
    (OUT / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n', encoding='utf-8')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n', encoding='utf-8')

print(f'{len(pages)} páginas en {OUT}')
