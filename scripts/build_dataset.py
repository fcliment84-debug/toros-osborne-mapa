#!/usr/bin/env python3
"""Construye el dataset de Toros de Osborne a partir del Anexo de Wikipedia
y geocodifica cada municipio usando los coords del artículo Wikipedia de la
propia localidad (tag {{coord}} o property en infobox).

Salida: site/data/bulls.json
"""
from __future__ import annotations
import json, re, urllib.parse, time, sys, pathlib, subprocess

UA = "OsborneBullsMap/1.0 (https://github.com/fcliment84/osborne; fcliment84@gmail.com)"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ANEXO = ROOT / "scripts" / ".cache_anexo.json"
OUT = ROOT / "site" / "data" / "bulls.json"

def http_get(url: str) -> str:
    res = subprocess.run(
        ["curl", "-sL", "--max-time", "30", "-A", UA, "-H", "Accept: application/json", url],
        capture_output=True, text=True
    )
    if res.returncode != 0:
        raise RuntimeError(f"curl failed: {res.stderr}")
    return res.stdout

def fetch_anexo_wikitext() -> str:
    if ANEXO.exists():
        return json.loads(ANEXO.read_text())["wt"]
    url = "https://es.wikipedia.org/w/api.php?action=parse&page=Anexo%3ALocalizaci%C3%B3n_de_los_Toros_de_Osborne&prop=wikitext&format=json&formatversion=2"
    data = json.loads(http_get(url))
    wt = data["parse"]["wikitext"]
    ANEXO.write_text(json.dumps({"wt": wt}))
    return wt

REGION_MAP = {
    "Andalucía": "Andalucía",
    "Castilla-La Mancha": "Castilla-La Mancha",
    "Castilla y León": "Castilla y León",
    "Comunidad de Madrid": "Comunidad de Madrid",
    "Madrid": "Comunidad de Madrid",
    "Extremadura": "Extremadura",
    "Galicia": "Galicia",
    "Asturias": "Principado de Asturias",
    "Principado de Asturias": "Principado de Asturias",
    "Navarra": "Navarra",
    "La Rioja": "La Rioja",
    "Aragón": "Aragón",
    "Islas Baleares": "Islas Baleares",
    "Melilla": "Melilla",
    "Comunidad Valenciana": "Comunidad Valenciana",
    "País Vasco": "País Vasco",
    "Cataluña": "Cataluña",
    "Canarias": "Canarias",
    "Islas Canarias": "Canarias",
}

# Mapping de municipios a la página Wikipedia correcta cuando difiere
# (algunos enlaces del anexo apuntan a páginas que no son la del municipio)
MUNICIPIO_OVERRIDES = {
    "Huevar": "Huévar del Aljarafe",
    "Tabernes de Valldigna": "Tavernes de la Valldigna",
    "Santa Pola": "Santa Pola",
    "La Cañiza": "La Cañiza",
    "Ginzo de Limia": "Ginzo de Limia",
    "Becerrea": "Becerreá",
    "Cogollos": "Cogollos (Burgos)",
    "Las Torres": "Las Torres (Salamanca)",
    "Villalobar": "Villalobar (España)",
    "Cuevas de Valderrey": "Cuevas (Valderrey)",
    "Cordovilla": "Cordovilla (Palencia)",
    "Cameno": "Cameno",
    "Santa Marina de Piedramuelle": "Piedramuelle",
    "El Berrón": "El Berrón",
    "El Rebollar": "El Rebollar (Valencia)",
    "La Junquera": "La Junquera",
    "Añézcar": "Añézcar",
    "Alsasua": "Alsasua",
    "El Bruc": "El Bruc",
    "La Aldea": "La Aldea (Tarragona)",
    "Trujillo": "Trujillo (España)",
    "Mérida": "Mérida (España)",
    "Córdoba": "Córdoba (España)",
    "Valencia": "Valencia",
    "Alcudia": "Alcudia (Mallorca)",
    "Calzadilla de los Barros": "Calzadilla de los Barros",
    "Plasencia": "Plasencia",
    "Casabermeja": "Casabermeja",
    "Vélez-Málaga": "Vélez-Málaga",
    "Guadalajara": "Guadalajara (España)",
    "Santa Elena": "Santa Elena (Jaén)",
    "Manzanares": "Manzanares (Ciudad Real)",
    "Villalobar": "Villalobar (España)",
    "Peñalba": "Peñalba (Huesca)",
    "Alcudia": "Alcúdia",
    "Ingenio": "Ingenio (Las Palmas)",
}

def parse_anexo(wt: str):
    """Devuelve (current_bulls, former_bulls) cada uno como lista de dicts."""
    # Split en secciones: "==Localización==" y "==Antiguos toros=="
    parts = re.split(r"==\s*Antiguos toros\s*==", wt)
    current_block = parts[0]
    former_block = parts[1] if len(parts) > 1 else ""

    def parse_block(block: str):
        # Las filas con bandera marcan región actual
        rows = []
        current_region = None
        # Iterate by table cells lines
        for line in block.splitlines():
            m_region = re.search(r"\{\{bandera2\|\s*([^}]+?)\s*\}\}", line)
            if m_region:
                current_region = REGION_MAP.get(m_region.group(1).strip(), m_region.group(1).strip())
                continue
            m_loc = re.match(r"\|\s*align=\"center\"\s*\|\s*\[\[([^\]\|]+)(?:\|([^\]]+))?\]\]", line)
            if m_loc and current_region:
                page = m_loc.group(1).strip()
                display = (m_loc.group(2) or page).strip()
                # Filtro: ignorar si display parece número (cantidades)
                if re.match(r"^\d+$", display):
                    continue
                rows.append({"region": current_region, "page": page, "display": display})
        return rows

    return parse_block(current_block), parse_block(former_block)

def get_page_coords(page_title: str):
    """Devuelve (lat, lon) del artículo Wikipedia ES de un municipio, o None."""
    # Resolver redirects + obtener coords vía API
    url = (
        "https://es.wikipedia.org/w/api.php?action=query&format=json&formatversion=2"
        f"&prop=coordinates&titles={urllib.parse.quote(page_title)}&redirects=1&coprop=type"
    )
    try:
        data = json.loads(http_get(url))
    except Exception as e:
        print(f"  ! HTTP error for {page_title}: {e}", file=sys.stderr)
        return None
    pages = data.get("query", {}).get("pages", [])
    if not pages:
        return None
    coords = pages[0].get("coordinates", [])
    if not coords:
        return None
    c = coords[0]
    return (c.get("lat"), c.get("lon"))

def slugify(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[áàä]", "a", s); s = re.sub(r"[éèë]", "e", s)
    s = re.sub(r"[íìï]", "i", s); s = re.sub(r"[óòö]", "o", s)
    s = re.sub(r"[úùü]", "u", s); s = re.sub(r"ñ", "n", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s

def main():
    print("· Descargando anexo Wikipedia…")
    wt = fetch_anexo_wikitext()
    current, former = parse_anexo(wt)
    print(f"  · Actuales: {len(current)} entradas (con duplicados de localidad cuando hay >1 toro)")
    print(f"  · Antiguos: {len(former)} entradas")

    # Necesitamos las cantidades por fila también: en wikitext la cantidad
    # aparece en la línea SIGUIENTE a la del municipio. Re-parseamos para
    # capturar las cantidades.
    def parse_with_quantities(block):
        rows = []
        current_region = None
        lines = block.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            m_region = re.search(r"\{\{bandera2\|\s*([^}]+?)\s*\}\}", line)
            if m_region:
                current_region = REGION_MAP.get(m_region.group(1).strip(), m_region.group(1).strip())
                i += 1
                continue
            m_loc = re.match(r"\|\s*align=\"center\"\s*\|\s*\[\[([^\]\|]+)(?:\|([^\]]+))?\]\]", line)
            if m_loc and current_region:
                page = m_loc.group(1).strip()
                display = (m_loc.group(2) or page).strip()
                # Cantidad en línea siguiente: | align="center" | N
                qty = 1
                if i + 1 < len(lines):
                    m_qty = re.match(r"\|\s*align=\"center\"\s*\|\s*(\d+)", lines[i + 1])
                    if m_qty:
                        qty = int(m_qty.group(1))
                rows.append({"region": current_region, "page": page, "display": display, "qty": qty})
                i += 2
                continue
            i += 1
        return rows

    parts = re.split(r"==\s*Antiguos toros\s*==", wt)
    current = parse_with_quantities(parts[0])
    former = parse_with_quantities(parts[1] if len(parts) > 1 else "")

    bulls = []
    cache = {}
    cache_file = ROOT / "scripts" / ".cache_coords.json"
    if cache_file.exists():
        cache = json.loads(cache_file.read_text())

    for status, rows in [("active", current), ("former", former)]:
        for r in rows:
            page_for_lookup = MUNICIPIO_OVERRIDES.get(r["display"], r["page"])
            if page_for_lookup not in cache:
                print(f"  · Geocodificando {r['display']} → '{page_for_lookup}'")
                coords = get_page_coords(page_for_lookup)
                cache[page_for_lookup] = coords
                time.sleep(0.2)
            else:
                coords = cache[page_for_lookup]

            for n in range(r["qty"]):
                suffix = f"-{n+1}" if r["qty"] > 1 else ""
                bull_id = f"{slugify(r['display'])}{suffix}"
                bulls.append({
                    "id": bull_id,
                    "municipio": r["display"],
                    "wiki_page": r["page"],
                    "region": r["region"],
                    "lat": coords[0] if coords else None,
                    "lng": coords[1] if coords else None,
                    "coords_precision": "municipio" if coords else "desconocida",
                    "status": status,  # "active" | "former"
                    "wikipedia_url": f"https://es.wikipedia.org/wiki/{urllib.parse.quote(r['page'].replace(' ', '_'))}",
                })

    cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=2))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(bulls, ensure_ascii=False, indent=2))
    print(f"\n✔ {len(bulls)} toros escritos a {OUT}")
    active = [b for b in bulls if b["status"] == "active"]
    former_b = [b for b in bulls if b["status"] == "former"]
    print(f"  · Actuales: {len(active)}  · Antiguos/destruidos: {len(former_b)}")
    no_coords = [b for b in bulls if b["lat"] is None]
    print(f"  · Sin coords: {len(no_coords)}")
    if no_coords:
        for b in no_coords:
            print(f"    - {b['municipio']} ({b['region']}) → wiki page: {b['wiki_page']}")

if __name__ == "__main__":
    main()
