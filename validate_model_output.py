import json
import os
import re
from datetime import datetime
from pathlib import Path


PRODUCTS = {
    "iberia": ("PRECIP", "PRECIP_ACC", "TEMP2m", "TEMP850", "GEOP500",
               "VIENTO10", "VIENTO700", "VIENTO850"),
    "europe": ("GEOP500", "TEMP850", "PRECIP", "PRECIP_ACC", "VIENTO700", "VIENTO850"),
}


def main():
    model = os.environ["MODEL"]
    run = os.environ["MODEL_RUN"]
    steps = [int(value) for value in os.environ["FORECAST_STEPS"].split(",")]
    if model not in ("ECMWF", "GFS"):
        raise ValueError(f"Modelo desconocido: {model}")
    if not re.fullmatch(r"\d{10}", run):
        raise ValueError("Formato de salida inválido.")
    datetime.strptime(run, "%Y%m%d%H")
    if not steps or steps != sorted(set(steps)) or any(
        step < 0 or step > 120 or step % 3 for step in steps
    ):
        raise ValueError("Lista de plazos inválida.")

    all_expected = {
        f"{model}-{region}-{product}-{run}-{step:03d}.png"
        for region, products in PRODUCTS.items()
        for product in products
        for step in steps
        if step != 0 or product not in ("PRECIP", "PRECIP_ACC")
    }
    known_missing = {
        f"{model}-{region}-{product}-{run}-{step:03d}.png"
        for region, products in PRODUCTS.items()
        for product in products
        for step in steps
        if step > 3 and (
            (model == "ECMWF" and product == "PRECIP" and step - 3 not in steps)
            or (model == "GFS" and product in ("PRECIP", "PRECIP_ACC")
                and any(previous not in steps for previous in range(3, step, 3)))
        )
    }
    expected = all_expected - known_missing
    directory = Path(model)
    files = sorted(directory.glob("*.png"))
    actual = {file.name for file in files}
    if actual != expected:
        raise ValueError(
            f"Salida incorrecta: faltan {len(expected - actual)} imágenes y "
            f"sobran {len(actual - expected)}."
        )
    for file in files:
        with file.open("rb") as image:
            if image.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"PNG inválido: {file}")
    manifest = {
        "model": model,
        "run": run,
        "available_steps": steps,
        "missing_steps": sorted(set(range(0, 121, 3)) - set(steps)),
        "missing_images": sorted(known_missing),
        "images": [f"{model}/{file.name}" for file in files],
    }
    Path(f"{model.lower()}-index.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"{model}: {len(files)} imágenes verificadas; "
          f"plazos aún no disponibles: {manifest['missing_steps']}")


if __name__ == "__main__":
    main()
