import csv
import time
from collections import Counter

import requests

from config import (ARCHIVO_CREDITOS, CONSULTA_AIC, DIR_CRUDO, MAX_POR_ARTISTA,
                    NUM_IMAGENES)

API = "https://api.artic.edu/api/v1/artworks/search"
IIIF = "https://www.artic.edu/iiif/2/{image_id}/full/843,/0/default.jpg"
CABECERAS = {"AIC-User-Agent": "proyecto-escolar-ia", "User-Agent": "proyecto-escolar-ia"}
CAMPOS = ["id", "title", "artist_title", "date_display", "image_id",
          "is_public_domain", "classification_title", "medium_display", "style_title"]


def buscar_obras():
    """Pide resultados página por página hasta juntar suficientes obras."""
    pagina = 1
    while pagina <= 10:
        cuerpo = {"query": CONSULTA_AIC, "fields": CAMPOS, "limit": 100, "page": pagina}
        r = requests.post(API, json=cuerpo, headers=CABECERAS, timeout=60)
        r.raise_for_status()
        datos = r.json().get("data", [])
        if not datos:
            break
        yield from datos
        pagina += 1


def main():
    DIR_CRUDO.mkdir(parents=True, exist_ok=True)
    por_artista = Counter()
    creditos = []

    for obra in buscar_obras():
        if len(creditos) >= NUM_IMAGENES:
            break
        if not obra.get("image_id") or not obra.get("is_public_domain"):
            continue
        artista = obra.get("artist_title") or "Desconocido"
        if por_artista[artista] >= MAX_POR_ARTISTA:
            continue

        url = IIIF.format(image_id=obra["image_id"])
        archivo = f"aic_{obra['id']}.jpg"
        destino = DIR_CRUDO / archivo
        if not destino.exists():
            try:
                r = requests.get(url, headers=CABECERAS, timeout=60)
                r.raise_for_status()
                destino.write_bytes(r.content)
                time.sleep(0.3)  # para no saturar el servidor
            except Exception as e:  # una imagen que falla no detiene todo
                print("  No se pudo bajar", url, "->", e)
                continue

        por_artista[artista] += 1
        creditos.append({
            "archivo": archivo,
            "titulo": obra.get("title", ""),
            "artista": artista,
            "fecha": obra.get("date_display", ""),
            "url": f"https://www.artic.edu/artworks/{obra['id']}",
            "licencia": "CC0 (dominio público, Art Institute of Chicago)",
        })
        print(f"[{len(creditos)}/{NUM_IMAGENES}] {obra.get('title')} — {artista}")

    with open(ARCHIVO_CREDITOS, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["archivo", "titulo", "artista", "fecha", "url", "licencia"])
        w.writeheader()
        w.writerows(creditos)
    print(f"Listo: {len(creditos)} imágenes en {DIR_CRUDO}")
    print("Créditos en", ARCHIVO_CREDITOS)


if __name__ == "__main__":
    main()