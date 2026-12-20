#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera la seccion /publicaciones del sitio de AXIA.

Que hace
--------
Lee estudios.txt (el mismo archivo que alimenta la seccion Estudios de la
portada) y escribe:

    publicaciones/index.html          indice con todos los estudios
    publicaciones/<slug>.html         una pagina por estudio

Cada pagina usa el encabezado, el pie y los estilos de index.html, asi que
si cambia el diseno de la portada, basta con volver a correr este script
para que las paginas queden iguales.

Como se corre
-------------
    python3 generar.py            (desde esta carpeta)

Ademas actualiza sitemap.xml: deja las direcciones fijas del sitio y vuelve a
escribir las de /publicaciones.

No toca index.html ni estudios.txt.
"""

import datetime
import html
import os
import re
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
SALIDA = os.path.join(RAIZ, "publicaciones")
SITIO = "https://axiaeconomia.ar"


# ---------------------------------------------------------------- utilidades

def slug(texto):
    """Convierte un titulo en un nombre de archivo: sin tildes, con guiones."""
    t = unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:60] or "estudio"


def esc(t):
    return html.escape(t or "", quote=True)


def dos_idiomas(es, en, etiqueta="span"):
    """Devuelve el par de <span> que el sitio usa para alternar idioma."""
    en = en or es
    return ('<{t} data-es>{a}</{t}><{t} data-en>{b}</{t}>'
            .format(t=etiqueta, a=esc(es), b=esc(en)))


MES_L = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
         "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MES_L_EN = ["January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"]


def fecha_larga(v):
    """2026-10-23 -> (23 de octubre de 2026, 23 October 2026). Si no es fecha, va tal cual."""
    partes = (v or "").split("-")
    if len(partes) != 3 or len(partes[0]) != 4 or len(partes[1]) != 2 or len(partes[2]) != 2:
        return (v or "", v or "")
    try:
        i, d = int(partes[1]) - 1, int(partes[2])
    except ValueError:
        return (v or "", v or "")
    if not (0 <= i < 12 and 1 <= d <= 31):
        return (v or "", v or "")
    return ("%d de %s de %s" % (d, MES_L[i], partes[0]),
            "%d %s %s" % (d, MES_L_EN[i], partes[0]))


def relevamiento(e):
    """La linea del ultimo relevamiento, para los estudios que se actualizan seguido."""
    if not e.get("relevamiento"):
        return ""
    es, en = fecha_larga(e["relevamiento"])
    if es == e["relevamiento"]:   # no es una fecha (por ejemplo, un trimestre: 2T-2026)
        return dos_idiomas("Últimos datos: " + es, "Latest data: " + en)
    return dos_idiomas("Último relevamiento: " + es, "Latest survey: " + en)


# ------------------------------------------------------------ leer estudios

def leer_estudios(ruta):
    with open(ruta, encoding="utf-8") as f:
        crudo = f.read()
    estudios = []
    for bloque in re.split(r"^\s*---\s*$", crudo, flags=re.M):
        datos = {}
        for linea in bloque.splitlines():
            if linea.strip().startswith("#"):
                continue
            if ":" not in linea:
                continue
            clave, valor = linea.split(":", 1)
            clave = unicodedata.normalize("NFD", clave.strip().lower())
            clave = clave.encode("ascii", "ignore").decode()
            datos[clave] = valor.strip()
        if datos.get("titulo"):
            datos["slug"] = datos.get("visor") or slug(datos["titulo"])
            estudios.append(datos)
    return estudios


# ------------------------------------------ piezas tomadas de la portada

def piezas_de_la_portada():
    """Saca el <head>, el <header> y el <footer> de index.html."""
    with open(os.path.join(RAIZ, "index.html"), encoding="utf-8") as f:
        s = f.read()
    cabeza = s[s.index("<head>") + len("<head>"):s.index("</head>")]
    encabezado = s[s.index("<header"):s.index("</header>") + len("</header>")]
    pie = s[s.index("<footer"):s.index("</footer>") + len("</footer>")]

    # en una subcarpeta, los enlaces de la portada necesitan subir un nivel
    def subir(t):
        t = t.replace('href="#', 'href="../#')
        t = t.replace('href="tablero/', 'href="../tablero/')
        t = t.replace('href="boletin/', 'href="../boletin/')
        t = t.replace('href="publicaciones/', 'href="../publicaciones/')
        t = t.replace('src="marca/', 'src="../marca/')        # el logo oficial
        t = t.replace('href="../#inicio"', 'href="../"')
        return t

    # el <head> de la portada trae etiquetas propias de la home
    cabeza = re.sub(r'\s*<meta property="og:(title|description|url)"[^>]*>', "", cabeza)
    cabeza = re.sub(r"\s*<title>.*?</title>", "", cabeza, flags=re.S)
    return cabeza, subir(encabezado), subir(pie)


GUION_IDIOMA = """
  <script>
  /* Alterna espanol / ingles, igual que la portada, y recuerda la eleccion. */
  (function(){
    function poner(l){
      document.documentElement.setAttribute('data-lang', l);
      document.documentElement.lang = l;
      try { localStorage.setItem('axia-lang', l); } catch(e){}
    }
    var guardado = null;
    try { guardado = localStorage.getItem('axia-lang'); } catch(e){}
    poner(guardado === 'en' ? 'en' : 'es');
    var b = document.getElementById('lang');
    if (b) b.addEventListener('click', function(){
      poner(document.documentElement.getAttribute('data-lang') === 'en' ? 'es' : 'en');
    });
  })();
  </script>
"""

ESTILO_PAGINA = """
  <style>
    .pub-envoltorio{max-width:860px;margin:0 auto;padding:clamp(48px,7vw,96px) clamp(20px,5vw,56px)}
    .pub-volver{display:inline-flex;align-items:center;gap:8px;font-family:Archivo, Arial, sans-serif;font-size:15px;font-weight:500;color:#2E5E8C;text-decoration:none}
    .pub-sector{display:block;margin-top:clamp(28px,4vw,44px);font-family:Archivo Narrow,Arial Narrow,sans-serif;font-size:15.5px;font-weight:500;color:#2E5E8C}
    .pub-titulo{margin-top:14px;font-family:Archivo, Arial, sans-serif;font-weight:600;color:#17191E;font-size:clamp(23px,3.43vw,39px);line-height:1.08;letter-spacing:-.01em;text-wrap:balance}
    .pub-fecha{display:block;margin-top:14px;font-family:Archivo Narrow,Arial Narrow,sans-serif;font-size:15px;color:#6B6B67}
    .pub-resumen{margin-top:clamp(24px,3vw,34px);font-size:clamp(17px,1.4vw,19px);color:#6B6B67;line-height:1.75;text-wrap:pretty}
    .pub-cuerpo{display:grid;grid-template-columns:minmax(0,1fr);gap:clamp(22px,3vw,40px);align-items:start;margin-top:clamp(24px,3vw,34px)}
    .pub-cuerpo.con-portada{grid-template-columns:minmax(0,1fr) minmax(0,.62fr)}
    .pub-cuerpo .pub-resumen{margin-top:0}
    .pub-portada{display:block;width:100%;height:auto;border:1px solid #DCDCD8;border-radius:2px}
    @media (max-width:760px){
      .pub-cuerpo.con-portada{grid-template-columns:minmax(0,1fr)}
      .pub-portada{max-width:420px;order:-1}
    }
    .pub-acciones{margin-top:clamp(28px,3.4vw,40px);display:flex;flex-wrap:wrap;gap:14px;align-items:center}
    .pub-boton{font-family:Archivo, Arial, sans-serif;display:inline-flex;align-items:center;gap:9px;border:1px solid #17191E;border-radius:999px;color:#17191E;font-size:14px;font-weight:600;padding:11px 20px;text-decoration:none;background:none}
    .pub-boton:hover{background:#17191E;border-color:#17191E;color:#fff}
    .pub-nota{margin-top:clamp(36px,4vw,52px);padding-top:22px;border-top:1px solid #DCDCD8;font-size:14px;color:#6B6B67;text-wrap:pretty}
    .pub-lista{max-width:1160px;margin:0 auto;padding:clamp(48px,7vw,96px) clamp(20px,5vw,56px)}
    .pub-fila{display:grid;grid-template-columns:clamp(64px,11vw,140px) minmax(0,1fr) minmax(0,1.35fr);gap:clamp(16px,3vw,44px);padding:clamp(26px,3vw,38px) 0;border-top:1px solid #DCDCD8;align-items:start}
    .pub-fila:last-child{border-bottom:1px solid #DCDCD8}
    .pub-anio{display:block;font-family:Archivo, Arial, sans-serif;font-size:17px;color:#2E5E8C;line-height:1.3;font-weight:600}
    .pub-mini{display:block;width:100%;height:auto;margin-top:12px;border:1px solid #DCDCD8;border-radius:2px}
    .pub-fila h3{font-family:Archivo, Arial, sans-serif;font-weight:600;color:#17191E;font-size:clamp(17px,1.56vw,21px);line-height:1.18}
    .pub-fila h3 a{color:inherit;text-decoration:none;border-bottom:1px solid #DCDCD8}
    .pub-fila h3 a:hover{border-bottom-color:#2E5E8C}
    .pub-rel{display:block;margin-top:9px;font-family:Archivo Narrow,Arial Narrow,sans-serif;font-size:14.5px;color:#6B6B67}
    .pub-fila .sec{display:block;margin-top:10px;font-family:Archivo Narrow,Arial Narrow,sans-serif;font-size:15px;font-weight:400;color:#6B6B67}
    .pub-grupo{margin-top:clamp(44px,5vw,68px);font-family:Archivo, Arial, sans-serif;font-weight:600;color:#17191E;font-size:clamp(21px,2.2vw,28px);line-height:1.15}
    .pub-grupo + p{margin-top:8px;font-size:16px;color:#6B6B67;max-width:62ch}
    .pub-fila p{font-size:16px;color:#6B6B67;text-wrap:pretty}
    @media (max-width:760px){
      .pub-fila{grid-template-columns:76px minmax(0,1fr);row-gap:10px}
      .pub-fila > :last-child{grid-column:2}
    }
  </style>
"""


MEDICION = """<!-- Medicion de visitas: Cloudflare Web Analytics (sin cookies) --><script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token": "c58d5d2b14c147cebd409da8f1533168"}'></script>"""


def pagina(titulo_pestana, descripcion, url, cuerpo, cabeza, encabezado, pie, imagen=None):
    # Con portada propia, la del estudio reemplaza a la del sitio en los enlaces
    # compartidos: la del encabezado de la portada se saca, o quedan las dos.
    if imagen:
        cabeza = chr(10).join(l for l in cabeza.splitlines() if "og:image" not in l)
        cabeza += (chr(10) + '<meta property="og:image" content="{}/portadas/{}">'
                   .format(SITIO, esc(imagen))
                   + chr(10) + '<meta property="og:image:width" content="900">'
                   + chr(10) + '<meta property="og:image:height" content="900">')
    return """<!DOCTYPE html>
<html lang="es" data-lang="es">
<head>
<title>{titulo}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{titulo}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
{cabeza}
{estilo}
</head>
<body>
<div style="background:#FFFFFF;color:#17191E;font-family:'Source Serif 4',Georgia,serif;line-height:1.6">
{encabezado}
<main>
{cuerpo}
</main>
{pie}
</div>
{idioma}
{medicion}
</body>
</html>
""".format(titulo=esc(titulo_pestana), desc=esc(descripcion), url=esc(url),
           cabeza=cabeza.strip(), estilo=ESTILO_PAGINA, encabezado=encabezado,
           cuerpo=cuerpo, pie=pie, idioma=GUION_IDIOMA, medicion=MEDICION)


# ------------------------------------------------------------ armar paginas

def portada(e):
    """La imagen del estudio, al lado del resumen. Es opcional: sin ella no hay hueco."""
    if not e.get("imagen"):
        return ""
    return ('\n      <img class="pub-portada" src="../portadas/{a}" width="900" height="900"'
            ' decoding="async" alt="{t}">').format(a=esc(e["imagen"]), t=esc(e.get("titulo", "")))


def cuerpo_estudio(e):
    acciones = []
    if e.get("visor"):
        acciones.append(
            '<a class="pub-boton" href="../#estudio={slug}">'
            '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">'
            '<rect x="2.5" y="4" width="19" height="13.5" rx="1"></rect><path d="M9 21h6"></path><path d="M12 17.5V21"></path></svg>'
            '{texto}</a>'.format(
                slug=esc(e["visor"]),
                texto=dos_idiomas("Ver el estudio online", "View the study online")))
    for archivo in [a.strip() for a in (e.get("archivo") or "").split(";") if a.strip()]:
        acciones.append(
            '<a class="pub-boton" href="../estudios/{a}" target="_blank" rel="noopener">↓ {n}</a>'
            .format(a=esc(archivo), n=esc(archivo)))
    acciones.append('<a class="pub-boton" href="../#contacto">{}<svg width="14" height="11" viewBox="0 0 18 14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="square" aria-hidden="true"><path d="M1 7h15M10 1.5 16 7l-6 5.5"/></svg></a>'.format(
        dos_idiomas("Consultar por este estudio", "Ask about this study")))

    return """  <article class="pub-envoltorio">
    <a class="pub-volver" href="./">← {volver}</a>
    <span class="pub-sector">{sector}</span>
    <h1 class="pub-titulo">{titulo}</h1>
    <span class="pub-fecha">{fecha}</span>
    <div class="pub-cuerpo{clase}">
      <div>
        <p class="pub-resumen">{resumen}</p>
        <div class="pub-acciones">{acciones}</div>
      </div>{portada}
    </div>
    <p class="pub-nota">{nota}</p>
  </article>
""".format(
        volver=dos_idiomas("Todas las publicaciones", "All publications"),
        sector=dos_idiomas(e.get("sector", ""), e.get("sector en", "")),
        titulo=dos_idiomas(e.get("titulo", ""), e.get("title", ""), "span"),
        fecha=relevamiento(e) or esc(e.get("ano") or e.get("anio") or ""),
        resumen=dos_idiomas(e.get("resumen", ""), e.get("summary", "")),
        acciones="\n      ".join(acciones),
        clase=" con-portada" if e.get("imagen") else "",
        portada=portada(e),
        nota=dos_idiomas(
            "AXIA publica el resumen de cada estudio. El informe completo se entrega a los clientes del trabajo.",
            "AXIA publishes a summary of each study. The full report is delivered to the client of the engagement."))


def miniatura(e):
    """La imagen chica del listado, enlazada a la pagina del estudio. Va fuera del
    orden de tabulacion y sin alt: el titulo, al lado, ya es el enlace."""
    if not e.get("imagen"):
        return ""
    chica = os.path.splitext(e["imagen"])[0] + ".webp"
    if os.path.exists(os.path.join(RAIZ, "portadas", "mini", chica)):
        src, lado = "../portadas/mini/" + chica, 240
    else:
        src, lado = "../portadas/" + e["imagen"], 900
    return ('<a href="{s}.html" tabindex="-1" aria-hidden="true"><img class="pub-mini" '
            'src="{src}" width="{l}" height="{l}" loading="lazy" decoding="async" alt=""></a>'
            ).format(s=esc(e["slug"]), src=esc(src), l=lado)


def frecuencia(e):
    """Semanal / Mensual para los informes periodicos (campo Frecuencia, o se deduce del texto)."""
    f = (e.get("frecuencia") or "").lower()
    if not f:
        if "semanal" in e.get("titulo", "").lower():
            f = "semanal"
        elif "todos los meses" in e.get("resumen", "").lower() or "mensual" in e.get("resumen", "").lower():
            f = "mensual"
    return {"semanal": ("Semanal", "Weekly"), "mensual": ("Mensual", "Monthly"), "trimestral": ("Trimestral", "Quarterly"), "diario": ("Diario", "Daily")}.get(f)


def filas_de(estudios):
    filas = []
    for e in estudios:
        f = frecuencia(e) if e.get("relevamiento") else None
        filas.append("""      <article class="pub-fila">
        <div><span class="pub-anio">{anio}</span>{mini}</div>
        <div>
          <h3><a href="{slug}.html">{titulo}</a></h3>
          <span class="sec">{sector}</span>{rel}
        </div>
        <p>{resumen}</p>
      </article>""".format(
            anio=dos_idiomas(*f) if f else esc(e.get("ano") or e.get("anio") or "—"),
            slug=esc(e["slug"]),
            mini=miniatura(e),
            titulo=dos_idiomas(e.get("titulo", ""), e.get("title", "")),
            sector=dos_idiomas(e.get("sector", ""), e.get("sector en", "")),
            rel=('\n          <span class="pub-rel">%s</span>' % relevamiento(e)) if e.get("relevamiento") else "",
            resumen=dos_idiomas(e.get("resumen", ""), e.get("summary", ""))))
    return "\n".join(filas)


def cuerpo_indice(estudios):
    periodicos = [e for e in estudios if e.get("relevamiento")]
    otros = [e for e in estudios if not e.get("relevamiento")]
    grupos = []
    if periodicos:
        grupos.append("""    <h2 class="pub-grupo">{t}</h2>
    <p>{b}</p>
    <div style="margin-top:clamp(20px,2.4vw,30px)">
{f}
    </div>""".format(t=dos_idiomas("Informes periódicos", "Periodic reports"),
                     b=dos_idiomas("Relevamientos propios que se actualizan con cada medición.",
                                   "Our own surveys, updated with every new round."),
                     f=filas_de(periodicos)))
    if otros:
        grupos.append("""    <h2 class="pub-grupo">{t}</h2>
    <p>{b}</p>
    <div style="margin-top:clamp(20px,2.4vw,30px)">
{f}
    </div>""".format(t=dos_idiomas("Estudios", "Studies"),
                     b=dos_idiomas("Estudios de mercado, sectoriales y de coyuntura.",
                                   "Market, sector and economic studies."),
                     f=filas_de(otros)))

    return """  <div class="pub-lista">
    <a class="pub-volver" href="../">← {volver}</a>
    <span class="pub-sector">{kicker}</span>
    <h1 class="pub-titulo">{titulo}</h1>
    <p class="pub-resumen" style="max-width:62ch">{bajada}</p>
{grupos}
  </div>
""".format(
        volver=dos_idiomas("Inicio", "Home"),
        kicker=dos_idiomas("Publicaciones", "Publications"),
        titulo=dos_idiomas("Publicaciones de AXIA", "AXIA publications"),
        bajada=dos_idiomas(
            "Resúmenes de los estudios realizados por AXIA. Cada ficha enlaza al resumen completo; el informe original se entrega al cliente del trabajo.",
            "Summaries of the studies carried out by AXIA. Each entry links to the full summary; the original report is delivered to the client of the engagement."),
        grupos="\n".join(grupos))


def actualizar_sitemap(estudios):
    """Reescribe en sitemap.xml las direcciones de /publicaciones."""
    ruta = os.path.join(RAIZ, "sitemap.xml")
    if not os.path.exists(ruta):
        return None
    with open(ruta, encoding="utf-8") as f:
        xml = f.read()
    hoy = datetime.date.today().isoformat()
    # se borran las lineas de publicaciones que haya y se vuelven a escribir
    xml = re.sub(r"\s*<url><loc>[^<]*?/publicaciones/[^<]*</loc>.*?</url>", "", xml)
    filas = ['  <url><loc>{}/publicaciones/</loc><lastmod>{}</lastmod><priority>0.8</priority></url>'
             .format(SITIO, hoy)]
    for e in estudios:
        filas.append('  <url><loc>{}/publicaciones/{}.html</loc><lastmod>{}</lastmod><priority>0.7</priority></url>'
                     .format(SITIO, e["slug"], hoy))
    xml = xml.replace("</urlset>", "\n".join(filas) + "\n</urlset>")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(xml)
    return len(filas)


def hacer_miniaturas(estudios):
    """portadas/mini/<nombre>.webp de 240 px: la portada y el listado muestran la imagen
    a menos de 120 px y no hace falta bajar la de 900. Se rehace si la portada cambio."""
    try:
        from PIL import Image
    except ImportError:
        print("AVISO: sin Pillow no se hacen las miniaturas; se usa la imagen grande")
        return
    carpeta = os.path.join(RAIZ, "portadas", "mini")
    os.makedirs(carpeta, exist_ok=True)
    for e in estudios:
        if not e.get("imagen"):
            continue
        origen = os.path.join(RAIZ, "portadas", e["imagen"])
        destino = os.path.join(carpeta, os.path.splitext(e["imagen"])[0] + ".webp")
        if not os.path.exists(origen):
            continue
        if os.path.exists(destino) and os.path.getmtime(destino) >= os.path.getmtime(origen):
            continue
        Image.open(origen).convert("RGB").resize((240, 240), Image.LANCZOS).save(destino, "WEBP", quality=82, method=6)
        print("miniatura:", os.path.relpath(destino, RAIZ))


def main():
    estudios = leer_estudios(os.path.join(RAIZ, "estudios.txt"))
    if not estudios:
        print("estudios.txt no tiene ningun estudio cargado. No se genero nada.")
        return
    hacer_miniaturas(estudios)
    cabeza, encabezado, pie = piezas_de_la_portada()
    os.makedirs(SALIDA, exist_ok=True)

    escritos = []
    for e in estudios:
        destino = os.path.join(SALIDA, e["slug"] + ".html")
        with open(destino, "w", encoding="utf-8") as f:
            f.write(pagina(
                "{} | AXIA".format(e["titulo"]),
                (e.get("resumen", "")[:180]).strip(),
                "{}/publicaciones/{}.html".format(SITIO, e["slug"]),
                cuerpo_estudio(e), cabeza, encabezado, pie, e.get("imagen")))
        escritos.append(os.path.basename(destino))

    with open(os.path.join(SALIDA, "index.html"), "w", encoding="utf-8") as f:
        f.write(pagina(
            "Publicaciones | AXIA Consultora Económica",
            "Resúmenes de los estudios de mercado, sectoriales y de coyuntura realizados por AXIA.",
            "{}/publicaciones/".format(SITIO),
            cuerpo_indice(estudios), cabeza, encabezado, pie))
    escritos.append("index.html")

    cuantas = actualizar_sitemap(estudios)

    print("Generado en publicaciones/:")
    for n in escritos:
        print("  -", n)
    if cuantas:
        print("sitemap.xml actualizado:", cuantas, "direcciones de /publicaciones")


if __name__ == "__main__":
    main()
