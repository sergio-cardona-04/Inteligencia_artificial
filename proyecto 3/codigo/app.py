# -*- coding: utf-8 -*-
"""
Interfaz web local (Gradio) del generador de óleo impresionista.
Al ejecutarlo se abre en el navegador: http://127.0.0.1:7860
Los parámetros de generación se editan en config.py (variables APP_*).
"""
import gradio as gr
import torch
from diffusers import StableDiffusionPipeline

from config import (APP_FUERZA_LORA, APP_GUIA_PROMPT, APP_PASOS, APP_SEMILLA,
                    DIR_LORA, detectar_dispositivo, fundir_lora, optimizar_pipeline)
from descargar_modelo import ruta_modelo_base

DISPOSITIVO, DTYPE = detectar_dispositivo()
pipe = StableDiffusionPipeline.from_pretrained(
    ruta_modelo_base(), torch_dtype=DTYPE, safety_checker=None, requires_safety_checker=False,
).to(DISPOSITIVO)
optimizar_pipeline(pipe)
pipe.set_progress_bar_config(disable=True)

HAY_LORA = (DIR_LORA / "pytorch_lora_weights.safetensors").exists()
if HAY_LORA:
    pipe.load_lora_weights(str(DIR_LORA), adapter_name="estilo")
    fundir_lora(pipe, APP_FUERZA_LORA, None)


def crear(prompt):
    # El prompt se usa tal cual: el estilo lo pone el LoRA, no palabras agregadas.
    # Sólo se recibe el texto; los parámetros se toman de config.py.
    gen = torch.Generator("cpu").manual_seed(APP_SEMILLA)
    with torch.inference_mode():
        return pipe(prompt, num_inference_steps=APP_PASOS,
                    guidance_scale=APP_GUIA_PROMPT, generator=gen).images[0]


with gr.Blocks(title="Generador óleo impresionista") as demo:
    gr.HTML("Generador de imágenes estilo óleo impresionista", apply_default_css=False)
    if not HAY_LORA:
        gr.HTML("Todavía no hay LoRA entrenado; se usa sólo el modelo base.",
                apply_default_css=False)
    with gr.Column():
        salida = gr.Image(label="Imagen generada", height=512, interactive=False,
                          buttons=["download"])
        prompt = gr.Textbox(label="Prompt (en inglés)", lines=3,
                            value="a garden with a pond and water lilies")
        boton = gr.Button("Generar")
    boton.click(crear, inputs=[prompt], outputs=[salida], show_progress="hidden")

if __name__ == "__main__":
    demo.launch(inbrowser=True)
