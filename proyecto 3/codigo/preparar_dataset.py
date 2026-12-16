import csv
import json

from PIL import Image
from transformers import BlipForConditionalGeneration, BlipProcessor

from config import (ARCHIVO_CREDITOS, DIR_CRUDO, DIR_PREPARADO, detectar_dispositivo, caption_contenido)

RESOLUCION = 512

def recortar_centro(img: Image.Image, lado: int) -> Image.Image:
    w, h = img.size
    m = min(w, h)
    izq, arriba = (w - m) // 2, (h - m) // 2
    return img.crop((izq, arriba, izq + m, arriba + m)).resize((lado, lado), Image.LANCZOS)

def main():
    DIR_PREPARADO.mkdir(parents=True, exist_ok=True)
    dispositivo, _ = detectar_dispositivo()
    print("Cargando BLIP en", dispositivo, "...")
    procesador = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
    blip = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base").to(dispositivo)

    with open(ARCHIVO_CREDITOS, encoding="utf-8") as f:
        archivos = [fila["archivo"] for fila in csv.DictReader(f)]

    lineas = []
    for i, nombre in enumerate(archivos, 1):
        origen = DIR_CRUDO / nombre
        if not origen.exists():
            continue
        img = recortar_centro(Image.open(origen).convert("RGB"), RESOLUCION)
        destino = nombre.rsplit(".", 1)[0] + ".png"
        img.save(DIR_PREPARADO / destino)

        entradas = procesador(images=img, return_tensors="pt").to(dispositivo)
        salida = blip.generate(**entradas, max_new_tokens=30, num_beams=3, no_repeat_ngram_size=2)
        descripcion = procesador.decode(salida[0], skip_special_tokens=True).strip()
        texto = caption_contenido(descripcion)
        lineas.append({"file_name": destino, "text": texto})
        print(f"[{i}/{len(archivos)}] {texto}")

    with open(DIR_PREPARADO / "metadata.jsonl", "w", encoding="utf-8") as f:
        for l in lineas:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
    print(f"Listo: {len(lineas)} imágenes preparadas en {DIR_PREPARADO}")

if __name__ == "__main__":
    main()