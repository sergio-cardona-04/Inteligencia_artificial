import argparse
import subprocess
import sys
from pathlib import Path

from config import DIR_LORA, DIR_PREPARADO, detectar_dispositivo
from descargar_modelo import ruta_modelo_base

SCRIPT_OFICIAL = Path(__file__).resolve().parent / "train_text_to_image_lora.py"


def main():
    p = argparse.ArgumentParser(description="Entrenamiento LoRA (estilo óleo impresionista)")
    p.add_argument("--pasos", type=int, default=600, help="pasos de entrenamiento")
    p.add_argument("--resolucion", type=int, default=512, help="tamaño de las imágenes")
    p.add_argument("--rank", type=int, default=4, help="rango del LoRA")
    p.add_argument("--lr", type=float, default=1e-4, help="tasa de aprendizaje")
    p.add_argument("--acumulacion", type=int, default=4,
                   help="imágenes que se juntan por paso")
    p.add_argument("--checkpoints_cada", type=int, default=100)
    p.add_argument("--reanudar", action="store_true", help="continúa desde el último checkpoint")
    a = p.parse_args()

    dispositivo, _ = detectar_dispositivo()
    # fp16 sólo en GPU NVIDIA; en CPU y Mac se entrena en fp32
    precision = "fp16" if dispositivo == "cuda" else "no"
    print(f"Dispositivo: {dispositivo} | precisión mixta: {precision}")

    modelo = ruta_modelo_base()
    DIR_LORA.mkdir(parents=True, exist_ok=True)

    comando = [
        sys.executable, str(SCRIPT_OFICIAL),
        "--pretrained_model_name_or_path", modelo,
        "--train_data_dir", str(DIR_PREPARADO),
        "--caption_column", "text",
        "--resolution", str(a.resolucion),
        "--center_crop", "--random_flip",
        "--train_batch_size", "1",
        "--gradient_accumulation_steps", str(a.acumulacion),
        "--gradient_checkpointing",          
        "--max_train_steps", str(a.pasos),
        "--learning_rate", str(a.lr),
        "--lr_scheduler", "constant", "--lr_warmup_steps", "0",
        "--rank", str(a.rank),
        "--mixed_precision", precision,
        "--checkpointing_steps", str(a.checkpoints_cada),
        "--checkpoints_total_limit", "3",
        "--dataloader_num_workers", "0",
        "--seed", "42",
        "--output_dir", str(DIR_LORA),
    ]
    if a.reanudar:
        comando += ["--resume_from_checkpoint", "latest"]

    print("Ejecutando:", " ".join(comando))
    sys.exit(subprocess.call(comando))

if __name__ == "__main__":
    main()
