# Mapa de los Toros de Osborne

Sitio web estático con mapa interactivo de los Toros de Osborne en España.

- **Datos**: 104 entradas (90 toros activos + 14 antiguos/desaparecidos)
- **Fuente principal**: [Anexo Wikipedia ES — Localización de los Toros de Osborne](https://es.wikipedia.org/wiki/Anexo:Localizaci%C3%B3n_de_los_Toros_de_Osborne)
- **Coordenadas**: geocodificadas al **centro del municipio** vía la API de Wikipedia. La silueta real puede estar a varios km del centro urbano.
- **BIC**: marcados los toros amparados por la declaración genérica de Andalucía (BOJA 27-mar-1997) y la equivalente de Castilla-La Mancha.

## Estructura

```
site/             # sitio estático listo para deploy
  index.html
  style.css
  app.js
  icons/bull.svg
  data/bulls.json
scripts/
  build_dataset.py    # parsea Wikipedia + geocodifica
  enrich_dataset.py   # añade carretera/BIC/notas históricas
vercel.json       # config de despliegue
```

## Desarrollo local

```bash
cd site
python3 -m http.server 5173
# abre http://localhost:5173
```

## Reconstruir el dataset

```bash
python3 scripts/build_dataset.py
python3 scripts/enrich_dataset.py
```

## Despliegue en Vercel

Opción A — vía web (recomendada):
1. Sube este repo a GitHub.
2. En vercel.com → "Add New Project" → importa el repo.
3. Vercel detecta el `vercel.json` y publica `site/` como root estático… pero hay un detalle: `site/` es subcarpeta. Ajusta el "Root Directory" del proyecto a `site` en la configuración.

Opción B — CLI:
```bash
npm i -g vercel
vercel --prod
```
