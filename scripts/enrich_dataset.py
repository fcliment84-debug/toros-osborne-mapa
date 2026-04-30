#!/usr/bin/env python3
"""Enriquece el dataset bulls.json con:
- Coords manuales para municipios sin geocodificar
- Notas históricas, carretera, BIC y estado para los toros mejor documentados
- Link a Wikimedia Commons cuando hay categoría conocida

La declaración de Bien de Interés Cultural (BIC) genérica de la Junta de
Andalucía (1997) se aplica a TODOS los toros emplazados en territorio andaluz
en aquel momento. Fuera de Andalucía, hay protecciones puntuales — Castilla-La
Mancha aprobó BIC en 1997 también; otras CCAA varían.
"""
from __future__ import annotations
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BULLS = ROOT / "site" / "data" / "bulls.json"

# Municipios que el script de geocodificación no resolvió: coords aproximadas
# del centro del municipio, fuente: GeoHack/OSM.
MANUAL_COORDS = {
    "Villalobar": (42.466, -5.601),  # Villalobar de Ardón, León
}

# Carretera/autovía donde se encuentra cada toro (cuando se conoce de fuentes
# públicas: Wikipedia, prensa). Clave = id del toro.
ROAD_BY_MUNICIPIO = {
    # Andalucía
    "el-puerto-de-santa-maria": "A-4 / N-IV (Cabezo Hortales — original 1956)",
    "tarifa": "N-340",
    "los-barrios": "A-381",
    "alcala-de-los-gazules": "A-381 (entre Cádiz y Málaga)",
    "vejer-de-la-frontera": "N-340",
    "jerez-de-la-frontera": "A-4 / AP-4",
    "lora-de-estepa": "A-92",
    "la-luisiana": "A-4",
    "castilleja-del-campo": "A-49",
    "castillo-de-las-guardas": "N-433",
    "las-cabezas-de-san-juan": "A-4",
    "huevar": "A-49",
    "cordoba": "A-4 / N-IV",
    "casabermeja": "A-45",
    "fuengirola": "A-7",
    "velez-malaga": "A-7",
    "guejar-sierra": "A-395 (acceso Sierra Nevada)",
    "albolote": "A-44",
    "benahadux": "A-7",
    "santa-elena": "A-4 (Despeñaperros)",
    # Castilla-La Mancha
    "castillejo-de-iniesta": "A-3",
    "manzanares": "A-4",
    "almuradiel": "A-4 (Despeñaperros)",
    "la-gineta": "A-31",
    "honrubia": "A-3",
    "el-pedernoso": "A-43",
    "valmojado": "A-5",
    "malpica-de-tajo": "CM-4000",
    "madridejos": "A-4",
    "torremocha-del-campo": "A-2",
    "tembleque": "A-4",
    "tomelloso": "CM-42",
    "gajanejos": "A-2",
    "cabanas-de-la-sagra": "A-42",
    "guadalajara": "A-2",
    # Madrid
    "valdemoro": "A-4",
    "cabanillas-de-la-sierra": "A-1",
    "villarejo-de-salvanes": "A-3",
    # Extremadura
    "calzadilla-de-los-barros": "A-66",
    "trujillo": "A-5",
    "merida": "A-5",
    "casar-de-caceres": "A-66 (transformado en vaca por sabotaje 2005)",
    "plasencia": "A-66",
    # Castilla y León
    "medinaceli": "A-2",
    "labajos": "AP-6",
    "gumiel-de-izan": "A-1",
    "cameno": "A-1",
    "cordovilla": "A-62",
    "cuevas-de-valderrey-1": "A-6",
    "cuevas-de-valderrey-2": "A-6",
    "barcial-del-barco": "A-52",
    "astorga": "A-6",
    "villalobar": "N-630",
    "fresno-de-la-fuente": "A-1",
    "las-torres": "A-62",
    "cogollos": "A-1",
    # Galicia
    "becerrea": "A-6",
    "betanzos": "A-6 / AP-9",
    "la-caniza": "A-52",
    "ginzo-de-limia": "A-52",
    "puente-sampayo": "AP-9",
    # Asturias
    "santa-marina-de-piedramuelle": "A-63",
    "el-berron": "A-64",
    "carreno": "A-8",
    "llanes": "A-8",
    # Navarra
    "tudela": "AP-15 (derribado por viento, marzo 2024)",
    # La Rioja
    "san-asensio": "A-12",
    "navarrete": "A-12",
    # Aragón
    "calatayud": "A-2",
    "penalba": "A-2 (Monegros)",
    "monreal-de-ariza": "A-2",
    "alfajarin": "A-2",
    "la-muela": "A-2",
    "pina-de-ebro": "A-2",
    # Baleares
    "alcudia": "Carretera Ma-13 (Mallorca)",
    # Melilla
    "melilla": "Cerro de Melilla",
    # Comunidad Valenciana
    "benidorm": "AP-7 / N-332",
    "santa-pola": "N-332 (con mural Guernica desde 2017)",
    "tabernes-de-valldigna": "N-332 PK 125",
    "villargordo-del-cabriel": "A-3",
    "villajoyosa": "AP-7 / N-340 (derribado 2009 por temporal)",
    "campello": "N-332",
    "valencia": "Cerca de Valencia capital",
    "el-rebollar": "A-3",
    "monforte-del-cid": "A-31",
    # País Vasco
    "rivabellosa": "AP-1 (derribado en 2025)",
}

# Toros con declaración BIC explícita (Andalucía 1997 + casos puntuales).
# Andalucía: declaración genérica BOJA 27-mar-1997 (24 toros).
# Castilla-La Mancha: declaración BIC en 1997 también (15 toros).
# Otras CCAA: protecciones puntuales o no protegidos.
def is_bic(b):
    if b["region"] in ("Andalucía", "Castilla-La Mancha") and b["status"] == "active":
        return True
    return False

def bic_note(b):
    if b["region"] == "Andalucía" and b["status"] == "active":
        return "BIC — declaración genérica Junta de Andalucía (BOJA 27-mar-1997)"
    if b["region"] == "Castilla-La Mancha" and b["status"] == "active":
        return "BIC — Castilla-La Mancha (1997, dentro del catálogo del paisaje)"
    return None

# Notas históricas para los toros más documentados
NOTES = {
    "el-puerto-de-santa-maria-1": "Uno de los tres toros del término municipal. El primer toro de Osborne se instaló en 1956 sobre el cerro Cabezo Hortales — origen de la silueta diseñada por Manolo Prieto.",
    "el-puerto-de-santa-maria-2": "Una de las tres siluetas del Puerto de Santa María, cuna de la marca Osborne.",
    "el-puerto-de-santa-maria-3": "La tercera de las siluetas del Puerto de Santa María.",
    "santa-pola": "Decorado en 2017 con un mural inspirado en el Guernica de Picasso por la artista Lorena Vidal con motivo del 80 aniversario del bombardeo. Restaurado por la asociación amigos de Santa Pola.",
    "tabernes-de-valldigna": "Destruido por temporal en 2009; reconstruido el mismo año. Vandalizado en 2026.",
    "villajoyosa": "Derribado el 23 de enero de 2009 por vientos de más de 100 km/h.",
    "casar-de-caceres": "En 2005 fue 'transformado' en vaca pintada de blanco con manchas negras como protesta; el autor fue condenado.",
    "tudela": "Derribado por temporal en marzo de 2024. Pendiente de reposición.",
    "rivabellosa": "Derribado en 2025 por la organización juvenil abertzale Ernai. Era el único toro del País Vasco.",
    "huevar": "Reapareció en 2021 tras estar más de 10 años caído.",
    "castilleja-del-campo": "Destruido por temporal en 2023; reconstruido en 2024.",
    "melilla": "Instalado en 2011, único toro de Osborne en la Ciudad Autónoma de Melilla.",
    "el-bruc": "Antiguo: era el único toro de Cataluña. Fue derribado en 2007 y, tras restauraciones, definitivamente en 2009 por sabotajes radicales.",
    "alcudia": "Único toro de las Islas Baleares. Pintado con los colores LGTB en 2011, cuernos amputados en 2012, bandera palestina en 2025.",
    "abavides-trasmiras": "Pintado de naranja en 2008 (anécdota frecuentemente citada de Galicia).",
    "fuengirola": "Visible desde la autovía del Mediterráneo (A-7).",
    "benidorm": "Visible desde la AP-7 a la altura de Benidorm.",
    "medinaceli": "Visible desde la A-2; ubicado en uno de los cerros que dan al valle.",
    "tarifa": "Cercano al Estrecho de Gibraltar; uno de los más fotografiados del sur peninsular.",
    "santa-elena": "En el paso de Despeñaperros, frontera natural entre la Meseta y Andalucía.",
    "almuradiel": "También en el corredor de Despeñaperros, lado Castilla-La Mancha.",
    "la-muela": "Zona de los Monegros, alta visibilidad desde la A-2.",
}

# Categoría de Wikimedia Commons cuando es identificable
COMMONS = {
    "cordoba": "https://commons.wikimedia.org/wiki/Category:Toro_de_Osborne_de_C%C3%B3rdoba",
}

def main():
    bulls = json.loads(BULLS.read_text())
    for b in bulls:
        # Coords manuales si faltan
        if b["lat"] is None and b["municipio"] in MANUAL_COORDS:
            b["lat"], b["lng"] = MANUAL_COORDS[b["municipio"]]
            b["coords_precision"] = "municipio (manual)"
        # Carretera
        b["carretera"] = ROAD_BY_MUNICIPIO.get(b["id"]) or ROAD_BY_MUNICIPIO.get(b["id"].rsplit("-", 1)[0]) or None
        # BIC
        b["bic"] = is_bic(b)
        b["bic_note"] = bic_note(b)
        # Estado base
        if b["status"] == "former":
            b["estado"] = "destruido / desaparecido"
        else:
            b["estado"] = "en pie"
        # Notas
        b["notas"] = NOTES.get(b["id"]) or NOTES.get(b["id"].rsplit("-", 1)[0]) or None
        # Commons
        b["commons_url"] = COMMONS.get(b["id"]) or None

    BULLS.write_text(json.dumps(bulls, ensure_ascii=False, indent=2))
    enriched = sum(1 for b in bulls if b["notas"])
    bic_n = sum(1 for b in bulls if b["bic"])
    print(f"✔ {len(bulls)} toros enriquecidos")
    print(f"  · Con notas históricas: {enriched}")
    print(f"  · BIC: {bic_n}")
    print(f"  · Sin coords: {sum(1 for b in bulls if b['lat'] is None)}")

if __name__ == "__main__":
    main()
