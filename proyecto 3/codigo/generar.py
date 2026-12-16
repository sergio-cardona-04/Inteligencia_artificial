import argparse
from datetime import datetime

import torch
from diffusers import StableDiffusionPipeline
from PIL import Image, ImageDraw

from config import (DIR_LORA, DIR_SALIDAS, PROMPTS_EJEMPLO, detectar_dispositivo, fundir_lora,
                    optimizar_pipeline)
from descargar_modelo import ruta_modelo_base


def cargar_pipeline():
    dispositivo, dtype = detectar_dispositivo()
    pipe = StableDiffusionPipeline.from_pretrained(
        ruta_modelo_base(), torch_dtype=dtype,
        safety_checker=None, requires_safety_checker=False,
    ).to(dispositivo)
    optimizar_pipeline(pipe)
    pipe.set_progress_bar_config(disable=False)
    return pipe, dispositivo


def generar(pipe, dispositivo, prompt, semilla, pasos, tam):
    gen = torch.Generator("cpu").manual_seed(semilla)
    with torch.inference_mode():
        return pipe(prompt, num_inference_steps=pasos, guidance_scale=7.5,
                    height=tam, width=tam, generator=gen).images[0]


def main():
    p = argparse.ArgumentParser(description="Antes/después del LoRA de óleo impresionista")
    p.add_argument("--prompt", action="append", help="se puede repetir; por defecto usa ejemplos")
    p.add_argument("--semilla", type=int, default=42)
    p.add_argument("--pasos", type=int, default=20)
    p.add_argument("--tam", type=int, default=512)
    p.add_argument("--escala", type=float, default=1.0, help="fuerza del LoRA (0 a 1.5)")
    a = p.parse_args()

    # El mismo prompt, tal cual, en las dos filas: arriba sin LoRA, abajo con LoRA.
    prompts = a.prompt or PROMPTS_EJEMPLO
    DIR_SALIDAS.mkdir(parents=True, exist_ok=True)
    pipe, dispositivo = cargar_pipeline()
    print("Generando en", dispositivo)

    antes = [generar(pipe, dispositivo, t, a.semilla, a.pasos, a.tam) for t in prompts]

    archivo_lora = DIR_LORA / "pytorch_lora_weights.safetensors"
    if not archivo_lora.exists():
        print("Aún no hay LoRA entrenado en", DIR_LORA, "- sólo se guardan las imágenes base.")
        despues = None
    else:
        pipe.load_lora_weights(str(DIR_LORA), adapter_name="estilo")
        fundir_lora(pipe, a.escala, None)
        despues = [generar(pipe, dispositivo, t, a.semilla, a.pasos, a.tam) for t in prompts]

    # Cuadrícula: fila de arriba = base, fila de abajo = con LoRA
    filas = 2 if despues else 1
    margen = 30
    grid = Image.new("RGB", (a.tam * len(prompts), a.tam * filas + margen * filas), "white")
    d = ImageDraw.Draw(grid)
    for i, img in enumerate(antes):
        grid.paste(img, (i * a.tam, margen))
    d.text((5, 8), "ANTES (modelo base SD 1.5)", fill="black")
    if despues:
        for i, img in enumerate(despues):
            grid.paste(img, (i * a.tam, a.tam + 2 * margen))
        d.text((5, a.tam + margen + 8), f"DESPUES (con LoRA oleo, escala {a.escala})", fill="black")

    nombre = DIR_SALIDAS / f"antes_despues_{datetime.now():%Y%m%d_%H%M%S}.png"
    grid.save(nombre)
    print("Guardado:", nombre)


if __name__ == "__main__":
    main()
