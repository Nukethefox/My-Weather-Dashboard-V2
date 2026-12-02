import os
from datetime import datetime, timedelta, timezone

import requests
from ecmwf.opendata import Client


def available(session, url):
    response = session.head(url, timeout=(10, 30), allow_redirects=True)
    if response.status_code == 404:
        return False
    response.raise_for_status()
    return True


def gfs_url(run, step):
    date = run.strftime("%Y%m%d")
    hour = run.strftime("%H")
    return (
        "https://nomads.ncep.noaa.gov/pub/data/nccf/com/gfs/prod/"
        f"gfs.{date}/{hour}/atmos/gfs.t{hour}z.pgrb2.0p25.f{step:03d}.idx"
    )


def select_run(session, now, get_url, model):
    now = now.astimezone(timezone.utc)
    candidate = now.replace(
        hour=(now.hour // 6) * 6,
        minute=0, second=0, microsecond=0,
    )
    for _ in range(8):
        if available(session, get_url(candidate, 0)):
            return candidate
        candidate -= timedelta(hours=6)
    raise RuntimeError(f"No se encontró ninguna salida {model} en las últimas 48 horas.")


def ecmwf_url(client, run, step):
    result = client._get_urls(
        date=run.strftime("%Y%m%d"), time=run.hour,
        type="fc", step=step, use_index=False,
    )
    if len(result.urls) != 1:
        raise RuntimeError("ECMWF devolvió una lista inesperada de archivos.")
    return result.urls[0]


def main():
    model = os.environ["MODEL"]
    session = requests.Session()
    if model == "GFS":
        run_url = gfs_url
    elif model == "ECMWF":
        client = Client()
        run_url = lambda candidate, step: ecmwf_url(client, candidate, step)
    else:
        raise ValueError(f"Modelo desconocido: {model}")

    run = select_run(session, datetime.now(timezone.utc), run_url, model)
    steps = [step for step in range(0, 121, 3) if available(session, run_url(run, step))]
    if not steps or steps[0] != 0:
        raise RuntimeError(f"No se puede comprobar el análisis de {model}.")
    run_text = run.strftime("%Y%m%d%H")
    print(f"{model}: salida {run_text}; plazos disponibles: {steps}")
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as output:
        print(f"MODEL_RUN={run_text}", file=output)
        print(f"FORECAST_STEPS={','.join(map(str, steps))}", file=output)


if __name__ == "__main__":
    main()
