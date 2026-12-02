import os
import tempfile
import requests
import matplotlib.pyplot as plt 
import matplotlib.colors as mcolors
import matplotlib.patheffects as path_effects
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import xarray as xr
import numpy as np
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import parse_qs
import time
from precipitation import three_hour_precipitation

# ==========================================
# 1. PALETAS DE COLORES PERSONALIZADAS
# ==========================================

# Tus umbrales originales en m/s y sus colores hexadecimales
raw_wind_stops_kmh = [
    (0, '#00edda'), (14, '#17c947'), (29, '#399128'), (40, '#d9ff00'),
    (47, '#ffaa00'), (54, '#ff913d'), (65, '#ff5d28'), (79, '#ff0000'),
    (90, '#be0000'), (112, '#96005a'), (140, '#be00be'), (180, '#f700ff'),
    (234, '#00c8ff'), (288, '#a0e6ff'), (360, '#ffffff'), (374, '#ffffff')
]

min_wk = raw_wind_stops_kmh[0][0]
max_wk = raw_wind_stops_kmh[-1][0]

wk_cdict = {'red': [], 'green': [], 'blue': []}
for val, hex_color in raw_wind_stops_kmh:
    norm_pos = min(max((val - min_wk) / (max_wk - min_wk), 0.0), 1.0)
    rgb = mcolors.to_rgb(hex_color)
    wk_cdict['red'].append((norm_pos, rgb[0], rgb[0]))
    wk_cdict['green'].append((norm_pos, rgb[1], rgb[1]))
    wk_cdict['blue'].append((norm_pos, rgb[2], rgb[2]))

custom_wind_cmap = mcolors.LinearSegmentedColormap('custom_wind_kmh_hex', wk_cdict)
wind_levels_kmh = [0, 14, 29, 40, 47, 54, 65, 79, 90, 112, 140, 180, 234, 288, 360, 374]

# Tu nueva paleta térmica basada en umbrales fijos en °C
raw_temp_stops = [
    (-72, '#1919f3'), (-65, '#2517dc'), (-50, '#4d158e'), (-40, '#7c1fa3'),
    (-35, '#8c23aa'), (-30, '#9f29b1'), (-28, '#a32cb3'), (-23, '#b035b6'),
    (-17, '#895be6'), (-11, '#2993f3'), (-5, '#03aaf4'), (1, '#00c0dd'),
    (3, '#00c6ed'), (4, '#00caf9'), (5, '#0ccdff'), (8, '#5ad1fe'),
    (10, '#9dd4f8'), (12, '#77d3e2'), (14, '#5bd1ce'), (17, '#36c399'),
    (19, '#3bb983'), (20, '#34bb6a'), (22, '#2bbb31'), (23, '#53cd14'),
    (25, "#dde000"), (26, '#d7b800'), (27, "#f24500"), (30, '#e32400'),
    (32, '#cc0400'), (35, '#b00200'), (40, '#8d0000')
]

min_t = raw_temp_stops[0][0]
max_t = raw_temp_stops[-1][0]

t_cdict = {'red': [], 'green': [], 'blue': []}
for temp_c, hex_color in raw_temp_stops:
    norm_pos = (temp_c - min_t) / (max_t - min_t)
    rgb = mcolors.to_rgb(hex_color)
    t_cdict['red'].append((norm_pos, rgb[0], rgb[0]))
    t_cdict['green'].append((norm_pos, rgb[1], rgb[1]))
    t_cdict['blue'].append((norm_pos, rgb[2], rgb[2]))

custom_temp_cmap = mcolors.LinearSegmentedColormap('custom_temp_hex', t_cdict)
temp_levels = np.arange(-72, 41, 2)  # mismo rango que la paleta, para no distorsionar los colores

# Tu nueva paleta de precipitación (tasa en mm/h)
raw_precip_stops = [
    (0.0, '#ffffff'), (0.5, '#85a2e4'), (1.5, '#5a87f7'), (2.2, '#06ba71'),
    (3.2, '#09c002'), (4.2, '#2ccf00'), (5.2, '#6bda00'), (7.0, '#a9df00'),
    (8.0, '#a5df00'), (10.0, '#e1e400'), (12.0, '#f8e600'), (16.0, '#ec7e00'),
    (22.0, '#c51718'), (30.0, '#e03b61'), (47.0, '#f25a9c'), (60.0, '#fa6ebe'),
    (80.0, '#ffbaed')
]

min_p = raw_precip_stops[0][0]
max_p = raw_precip_stops[-1][0]

p_cdict = {'red': [], 'green': [], 'blue': []}
for val, hex_color in raw_precip_stops:
    norm_pos = min(max((val - min_p) / (max_p - min_p), 0.0), 1.0)
    rgb = mcolors.to_rgb(hex_color)
    p_cdict['red'].append((norm_pos, rgb[0], rgb[0]))
    p_cdict['green'].append((norm_pos, rgb[1], rgb[1]))
    p_cdict['blue'].append((norm_pos, rgb[2], rgb[2]))

custom_precip_cmap = mcolors.LinearSegmentedColormap('custom_precip_hex', p_cdict)
precip_levels = [0, 0.5, 1, 2, 4, 6, 10, 15, 20, 30, 45, 60, 80]

# Paleta de precipitación acumulada (mm totales) basada en tus mismos colores
raw_precip_acc_stops = [
    (0.0,   '#ffffff'), (1.0,   '#85a2e4'), (3.0,   '#5a87f7'), (5.0,   '#06ba71'),
    (10.0,  '#09c002'), (15.0,  '#2ccf00'), (20.0,  '#6bda00'), (30.0,  '#a9df00'),
    (40.0,  '#a5df00'), (50.0,  '#e1e400'), (60.0,  '#f8e600'), (80.0,  '#ec7e00'),
    (100.0, '#c51718'), (120.0, '#e03b61'), (150.0, '#f25a9c'), (200.0, '#b83361'),
    (250.0, '#800040'), (300.0, '#59002d'), (400.0, '#36001c'), (500.0, '#1a000d')
]

min_pa = raw_precip_acc_stops[0][0]
max_pa = raw_precip_acc_stops[-1][0]

pa_cdict = {'red': [], 'green': [], 'blue': []}
for val, hex_color in raw_precip_acc_stops:
    norm_pos = min(max((val - min_pa) / (max_pa - min_pa), 0.0), 1.0)
    rgb = mcolors.to_rgb(hex_color)
    pa_cdict['red'].append((norm_pos, rgb[0], rgb[0]))
    pa_cdict['green'].append((norm_pos, rgb[1], rgb[1]))
    pa_cdict['blue'].append((norm_pos, rgb[2], rgb[2]))

custom_precip_acc_cmap = mcolors.LinearSegmentedColormap('custom_precip_acc_hex', pa_cdict)
precip_acc_levels = [0, 1, 3, 5, 10, 15, 20, 30, 40, 50, 60, 80, 100, 125, 150, 200, 250, 300, 400, 500]

# ==========================================
# 2. CONFIGURACIÓN DE PRODUCTOS Y REGIONES
# ==========================================
PRODUCTS = {
    'TEMP2m': {
        'name': 'Temperatura (°C) 2m',
        'levels': temp_levels,
        'cmap': custom_temp_cmap,
        'filter_param': 'lev_2_m_above_ground=on&var_TMP=on',
        'grib_filter': {'typeOfLevel': 'heightAboveGround', 'level': 2},
        'process': lambda ds: ds['t2m'] - 273.15
    },
    'TEMP850': {
        'name': 'Temperatura (°C) 850hPa (~1500m)',
        'levels': temp_levels,
        'cmap': custom_temp_cmap,
        'filter_param': 'lev_850_mb=on&var_TMP=on',
        'grib_filter': {'typeOfLevel': 'isobaricInhPa', 'level': 850},
        'process': lambda ds: ds['t'] - 273.15
    },
    'PRECIP': {
        'name': 'Precipitación (mm/3h)',
        'levels': precip_levels,
        'cmap': custom_precip_cmap,
        'filter_param': 'lev_surface=on&var_APCP=on',
        'grib_filter': {'typeOfLevel': 'surface'},
        'process': lambda ds: ds['tp']
    },
    'PRECIP_ACC': {
        'name': 'Precipitación Acumulada Total (mm)',
        'levels': precip_acc_levels,          # <- Usar los niveles de acumulado
        'cmap': custom_precip_acc_cmap,      # <- Usar la paleta de acumulado        
        'filter_param': 'lev_surface=on&var_APCP=on',
        'grib_filter': {'typeOfLevel': 'surface'},
        'process': lambda ds: ds['tp']
    },
    'GEOP500': {
        'name': 'Geopotencial (dam) 500hPa (~5520m) + Presión Superficie (hPa)',
        'levels': np.arange(490, 614, 4),
        'cmap': 'jet',
        'filter_param': 'lev_500_mb=on&var_HGT=on&lev_mean_sea_level=on&var_PRMSL=on',
        'grib_filter': {'typeOfLevel': 'isobaricInhPa', 'level': 500},
        'process': lambda ds: ds['gh'] / 10.0
    },
    'VIENTO10': {
        'name': 'Viento (km/h) 10m',
        'levels': wind_levels_kmh,
        'cmap': custom_wind_cmap,
        'filter_param': 'lev_10_m_above_ground=on&var_UGRD=on&var_VGRD=on',
        'grib_filter': {'typeOfLevel': 'heightAboveGround', 'level': 10},
        'process': lambda ds: np.sqrt(ds['u10']**2 + ds['v10']**2) * 3.6
    },
    'VIENTO850': {
        'name': 'Viento (km/h) 850hPa',
        'levels': wind_levels_kmh,
        'cmap': custom_wind_cmap,
        'filter_param': 'lev_850_mb=on&var_UGRD=on&var_VGRD=on',
        'grib_filter': {'typeOfLevel': 'isobaricInhPa', 'level': 850},
        'process': lambda ds: np.sqrt(ds['u']**2 + ds['v']**2) * 3.6
    },
    'VIENTO700': {
        'name': 'Viento (km/h) 700hPa',
        'levels': wind_levels_kmh,
        'cmap': custom_wind_cmap,
        'filter_param': 'lev_700_mb=on&var_UGRD=on&var_VGRD=on',
        'grib_filter': {'typeOfLevel': 'isobaricInhPa', 'level': 700},
        'process': lambda ds: np.sqrt(ds['u']**2 + ds['v']**2) * 3.6
    }
}

REGIONS = {
    'iberia': {
        'display_name': 'PENÍNSULA IBÉRICA',
        'extent': [-10.5, 4.5, 35.5, 44.5],
        'subregion_url': 'leftlon=-25&rightlon=25&toplat=60&bottomlat=25',
        'products': ['PRECIP', 'PRECIP_ACC', 'TEMP2m', 'TEMP850', 'GEOP500', 'VIENTO10', 'VIENTO700', 'VIENTO850']
    },
    'europe': {
        'display_name': 'EUROPA',
        'extent': [-25, 45, 30, 65],
        'subregion_url': 'leftlon=-35&rightlon=50&toplat=70&bottomlat=25',
        'products': ['GEOP500', 'TEMP850', 'PRECIP', 'PRECIP_ACC', 'VIENTO700', 'VIENTO850']
    }
}

# ==========================================
# 3. SELECCIÓN DE RUN Y GESTIÓN DE TIEMPOS
# ==========================================
now = datetime.now(timezone.utc)
available_time = now - timedelta(hours=4.8)
if os.environ.get("MODEL_RUN"):
    available_time = datetime.strptime(os.environ["MODEL_RUN"], "%Y%m%d%H").replace(tzinfo=timezone.utc)
year_str = available_time.strftime("%Y")
month_str = available_time.strftime("%m")
day_str = available_time.strftime("%d")
current_hour_utc = available_time.hour

run_hours = [0, 6, 12, 18]
run_hour_int = max([h for h in run_hours if h <= current_hour_utc], default=18)
run_str = f"{run_hour_int:02d}"
date_key = f"{year_str}{month_str}{day_str}"

print(f"-> Último Run seleccionado: {date_key} {run_str}Z")

output_dir = "GFS"
os.makedirs(output_dir, exist_ok=True)

run_datetime = datetime(int(year_str), int(month_str), int(day_str), run_hour_int, 0, tzinfo=timezone.utc)

# ----------------------------------------------------
# GESTIÓN DINÁMICA DE PLAZOS (Gfs: cada 3h hasta +120h, cada 6h hasta +384h)
# ----------------------------------------------------
# Para producción completa, descomentar esta linea y comentar la siguiente:
# forecast_hours = list(range(0, 121, 3)) + list(range(126, 385, 6))

# no usaremos la producción completa de +300h, eso tardaria mucho, haremos solo 5 dias (120h)
forecast_hours = range(0, 123, 3)
if os.environ.get("FORECAST_STEPS"):
    forecast_hours = [int(step) for step in os.environ["FORECAST_STEPS"].split(",")]
    if not forecast_hours or forecast_hours != sorted(set(forecast_hours)) or any(
        hour < 0 or hour > 120 or hour % 3 for hour in forecast_hours
    ):
        raise ValueError("FORECAST_STEPS contiene plazos inválidos.")

# Estado de acumulación independiente para cada región
cumulative_precip = {reg: None for reg in REGIONS}
precipitation_frames = {}

# Inicializar contadores y cronómetro global
image_counters = {reg: {prod: 0 for prod in REGIONS[reg]['products']} for reg in REGIONS}
total_images = 0
start_time_global = time.time()

def download_with_retries(url, attempts=4, timeout=(10, 90)):
    """Devuelve la respuesta válida o None. Reintenta con espera creciente."""
    for attempt in range(attempts):
        try:
            response = requests.get(url, timeout=timeout)
            if response.status_code == 200 and len(response.content) > 1000:
                return response
            # 404 = el plazo aún no está publicado; reintentar cuesta poco
            print(f"    intento {attempt + 1}/{attempts}: HTTP {response.status_code}, {len(response.content)} bytes")
        except requests.exceptions.RequestException as e:
            print(f"    intento {attempt + 1}/{attempts}: {type(e).__name__}")
        if attempt < attempts - 1:
            time.sleep(5 * (attempt + 1))
    return None

def accumulate_precip(state, values, lons, lats, start_step, end_step, forecast_hour):
    """Acumula intervalos GRIB sin volver a sumar períodos solapados."""
    if not isinstance(start_step, int) or not isinstance(end_step, int):
        raise ValueError("faltan los límites del intervalo de precipitación")
    if start_step < 0 or start_step >= end_step or end_step != forecast_hour:
        raise ValueError(f"intervalo de precipitación inválido: {start_step}-{end_step} para +{forecast_hour}h")

    values = np.asarray(values)
    if state is None:
        if start_step != 0:
            raise ValueError(f"falta precipitación desde +0h hasta +{start_step}h")
        base = np.zeros_like(values)
    else:
        if (values.shape != state['total'].shape
                or not np.array_equal(lons, state['lons'])
                or not np.array_equal(lats, state['lats'])):
            raise ValueError("ha cambiado la rejilla de precipitación")
        if start_step == state['start'] and end_step > state['end']:
            base = state['base']
        elif start_step == state['end']:
            base = state['total']
        else:
            raise ValueError(
                f"intervalo {start_step}-{end_step} incompatible con la acumulación "
                f"disponible hasta +{state['end']}h"
            )

    total = base + values
    return {
        'start': start_step,
        'end': end_step,
        'base': base,
        'total': total,
        'lons': np.copy(lons),
        'lats': np.copy(lats)
    }

def crop_to_download_region(ds, subregion_url):
    """Recorta la descarga común a la rejilla original de la región."""
    bounds = parse_qs(subregion_url)
    left = float(bounds['leftlon'][0])
    right = float(bounds['rightlon'][0])
    bottom = float(bounds['bottomlat'][0])
    top = float(bounds['toplat'][0])
    lons = np.where(ds.longitude.values > 180, ds.longitude.values - 360, ds.longitude.values)
    lats = ds.latitude.values
    if lons.ndim != 1 or lats.ndim != 1:
        raise ValueError("la rejilla de la descarga común no es regular")
    lon_indices = np.flatnonzero((lons >= left) & (lons <= right))
    lat_indices = np.flatnonzero((lats >= bottom) & (lats <= top))
    if (not len(lon_indices) or not len(lat_indices)
            or not np.isclose(lons[lon_indices].min(), left)
            or not np.isclose(lons[lon_indices].max(), right)
            or not np.isclose(lats[lat_indices].min(), bottom)
            or not np.isclose(lats[lat_indices].max(), top)
            or not np.allclose(np.diff(lons[lon_indices]), 0.25)
            or not (np.allclose(np.diff(lats[lat_indices]), 0.25)
                    or np.allclose(np.diff(lats[lat_indices]), -0.25))):
        raise ValueError("la descarga común no cubre toda la región solicitada")
    return ds.isel(longitude=lon_indices, latitude=lat_indices)

# ==========================================
# 4. BUCLE DE PROCESAMIENTO ROBUSTO
# ==========================================
temp_dir = tempfile.TemporaryDirectory(prefix='gfs_grib_')
for f_hour in forecast_hours:
    f_str = f"{f_hour:03d}"
    valid_datetime_utc = run_datetime + timedelta(hours=f_hour)
    
    valid_datetime_local = valid_datetime_utc.astimezone(ZoneInfo("Europe/Madrid"))
    valid_local_str = valid_datetime_local.strftime("%d/%m %H:00")

    print(f"Procesando plazo +{f_str}h...")
    
    downloaded = set()
    temp_files = set()
    precipitation_frames = {}
    for reg_key, reg_config in REGIONS.items():
        for prod_key in reg_config['products']:
            config = PRODUCTS[prod_key]
            source_region = 'europe' if prod_key in REGIONS['europe']['products'] else reg_key
            source_product = 'PRECIP_ACC' if prod_key == 'PRECIP' else prod_key
            grib_filename = os.path.join(temp_dir.name, f"gfs_{source_product}_{source_region}_f{f_str}.grib2")
            temp_files.add(grib_filename)
            ds = None
            ds_source = None

            # La acumulada no existe en el análisis (+000h)
            if prod_key in ('PRECIP', 'PRECIP_ACC') and f_hour == 0:
                continue
            if prod_key in ('PRECIP', 'PRECIP_ACC') and any(
                previous_hour not in forecast_hours for previous_hour in range(3, f_hour, 3)
            ):
                print(f" -> Sin datos para {prod_key} ({reg_key}) en +{f_str}h: faltan plazos anteriores.")
                continue

            grib_filter = dict(config['grib_filter'])
            if prod_key in ('PRECIP', 'PRECIP_ACC'):
                grib_filter['stepType'] = 'accum'
            
            try:
                url = (
                    f"https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl?"
                    f"file=gfs.t{run_str}z.pgrb2.0p25.f{f_str}&{config['filter_param']}&"
                    f"subregion=&{REGIONS[source_region]['subregion_url']}&dir=%2Fgfs.{date_key}%2F{run_str}%2Fatmos"
                )
                
                response = None if grib_filename in downloaded else download_with_retries(url)
                if response is None and grib_filename not in downloaded and reg_key == 'iberia' and source_region == 'europe':
                    print(f" -> Aviso: descarga común fallida; intentando la región {reg_key}.")
                    source_region = reg_key
                    grib_filename = os.path.join(temp_dir.name, f"gfs_{source_product}_{source_region}_f{f_str}.grib2")
                    temp_files.add(grib_filename)
                    url = (
                        f"https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl?"
                        f"file=gfs.t{run_str}z.pgrb2.0p25.f{f_str}&{config['filter_param']}&"
                        f"subregion=&{reg_config['subregion_url']}&dir=%2Fgfs.{date_key}%2F{run_str}%2Fatmos"
                    )
                    response = download_with_retries(url)

                if response is not None:
                    with open(grib_filename, "wb") as f:
                        f.write(response.content)

                if response is not None or grib_filename in downloaded:
                    
                    backend_kwargs = {'filter_by_keys': grib_filter, 'indexpath': ''}
                    if prod_key in ('PRECIP', 'PRECIP_ACC'):
                        backend_kwargs['read_keys'] = ['startStep', 'endStep', 'stepUnits']
                    ds_source = xr.open_dataset(grib_filename, engine="cfgrib", backend_kwargs=backend_kwargs)
                    ds = crop_to_download_region(ds_source, reg_config['subregion_url']) \
                        if reg_key != source_region else ds_source
                    lons = ds["longitude"].values
                    lats = ds["latitude"].values
                    lons = np.where(lons > 180, lons - 360, lons)
                    
                    data_values = config['process'](ds)

                    if prod_key in ('PRECIP', 'PRECIP_ACC'):
                        if reg_key not in precipitation_frames:
                            attrs = ds['tp'].attrs
                            if (attrs.get('GRIB_stepType') != 'accum' or attrs.get('GRIB_stepUnits') != 1
                                    or attrs.get('GRIB_units') != 'kg m**-2'):
                                raise ValueError("el GRIB no contiene acumulación con intervalos en horas")
                            previous = cumulative_precip[reg_key]
                            current = accumulate_precip(
                                previous, data_values, lons, lats,
                                attrs.get('GRIB_startStep'), attrs.get('GRIB_endStep'), f_hour
                            )
                            cumulative_precip[reg_key] = current
                            precipitation_frames[reg_key] = (current, previous)
                        current, previous = precipitation_frames[reg_key]
                        if prod_key == 'PRECIP':
                            previous_values = previous['total'] if previous is not None else None
                            previous_hour = previous['end'] if previous is not None else None
                            data_values = three_hour_precipitation(
                                current['total'], previous_values, f_hour, previous_hour
                            )
                        else:
                            data_values = current['total']
                    downloaded.add(grib_filename)

                    filename_png = f"GFS-{reg_key}-{prod_key}-{date_key}{run_str}-{f_str}.png"
                    filepath = os.path.join(output_dir, filename_png)
                    
                    fig = plt.figure(figsize=(10, 7.5), facecolor='white')
                    ax = plt.axes(projection=ccrs.PlateCarree(), facecolor='white')
                    ax.set_extent(reg_config['extent'], crs=ccrs.PlateCarree())

                    ax.add_feature(cfeature.LAND, facecolor='#f0f0f0')
                    ax.add_feature(cfeature.OCEAN, facecolor='#e8f4f8')
                    ax.add_feature(cfeature.COASTLINE, edgecolor='#333333', linewidth=1.1)
                    ax.add_feature(cfeature.BORDERS, edgecolor='#666666', linestyle=':', linewidth=0.8)

                    contour = ax.contourf(
                        lons, lats, data_values, levels=config['levels'], cmap=config['cmap'], transform=ccrs.PlateCarree(), extend='both', alpha=0.9
                    )

                    

                    # Si es un mapa de viento, pintamos las barbas de dirección de forma segura
                    if 'VIENTO' in prod_key:
                        try:
                            if '10' in prod_key:
                                u_var, v_var = 'u10', 'v10'
                            else:
                                u_var, v_var = 'u', 'v'
                                
                            u_comp = np.array(ds[u_var].values, dtype=float) * 3.6
                            v_comp = np.array(ds[v_var].values, dtype=float) * 3.6
                            
                            if u_comp.ndim == 1:
                                u_comp = u_comp.reshape(lats.shape[0], lons.shape[0])
                                v_comp = v_comp.reshape(lats.shape[0], lons.shape[0])
                            
                            skip = 3 if reg_key == 'iberia' else 6

                            if lons.ndim == 1 and lats.ndim == 1:
                                barb_lons = lons[::skip]
                                barb_lats = lats[::skip]
                            else:
                                barb_lons = lons[::skip, ::skip]
                                barb_lats = lats[::skip, ::skip]

                            ax.barbs(
                                barb_lons, barb_lats,
                                u_comp[::skip, ::skip], v_comp[::skip, ::skip],
                                transform=ccrs.PlateCarree(),
                                length=5, color='black', alpha=0.7, linewidth=0.5
                            )
                        except Exception as wind_err:
                            print(f" -> Aviso: No se pudieron pintar las barbas de viento: {wind_err}")

                    # Si es precipitación o acumulado y estamos en Iberia, pintamos los valores en modo grid (estilo Meteociel)
                    if ('PRECIP' in prod_key) and reg_key == 'iberia':
                        step_grid = 2 
                        for yi in range(0, lats.shape[0], step_grid):
                            for xi in range(0, lons.shape[0], step_grid):
                                val = data_values[yi, xi]
                                # Pintar solo si hay algo de precipitación para no saturar con ceros
                                if val >= 1.0:
                                    lon_val = lons[xi] if lons.ndim == 1 else lons[yi, xi]
                                    lat_val = lats[yi] if lats.ndim == 1 else lats[yi, yi]
                                    
                                    if reg_config['extent'][0] <= lon_val <= reg_config['extent'][1] and \
                                       reg_config['extent'][2] <= lat_val <= reg_config['extent'][3]:
                                        
                                        txt = ax.text(
                                            lon_val, lat_val, f"{val:.0f}",
                                            color='black', fontsize=6, fontweight='bold',
                                            ha='center', va='center', transform=ccrs.PlateCarree()
                                        )
                                        txt.set_path_effects([
                                            path_effects.withStroke(linewidth=2, foreground='white')
                                        ])

                    # Si es temperatura en Iberia o Europa, usamos isolíneas etiquetadas limpias
                    if 'TEMP' in prod_key:
                        temp_contours = ax.contour(
                            lons, lats, data_values, levels=np.arange(-40, 45, 4), 
                            colors='black', linewidths=0.7, transform=ccrs.PlateCarree(), alpha=0.8
                        )
                        t_labels = ax.clabel(temp_contours, inline=True, fontsize=7, fmt='%d', colors='black')
                        for txt in t_labels:
                            txt.set_path_effects([
                                path_effects.withStroke(linewidth=2.5, foreground='white')
                            ])

                    # Si es GEOP500, añadimos las isolíneas de presión a nivel del mar (PRMSL) en hPa
                    if prod_key == 'GEOP500':
                        ds_p_source = None
                        try:
                            ds_p_source = xr.open_dataset(grib_filename, engine="cfgrib", backend_kwargs={'filter_by_keys': {'typeOfLevel': 'meanSea'}, 'indexpath': ''})
                            ds_p = crop_to_download_region(ds_p_source, reg_config['subregion_url']) \
                                if reg_key != source_region else ds_p_source
                            p_values = ds_p['prmsl'].values / 100.0  # Pascales a hPa
                            p_levels = np.arange(960, 1040, 4)       # Isolíneas de presión cada 4 hPa
                            
                            pressure_contours = ax.contour(
                                lons, lats, p_values, levels=p_levels, colors='black', linewidths=0.7, transform=ccrs.PlateCarree()
                            )
                            clabels = ax.clabel(pressure_contours, inline=True, fontsize=7, fmt='%d hPa', colors='black')
                            for txt in clabels:
                                txt.set_path_effects([
                                    path_effects.withStroke(linewidth=2.5, foreground='white')
                                ])
                        except Exception as p_err:
                            print(f" -> Aviso: No se pudieron pintar isolíneas de presión: {p_err}")
                        finally:
                            if ds_p_source is not None:
                                ds_p_source.close()

                
                    cbar = plt.colorbar(contour, ax=ax, orientation='horizontal', pad=0.03, shrink=0.85)
                    cbar.set_label(config['name'], color='black', fontsize=10)
                    cbar.ax.tick_params(labelsize=7, labelcolor='black')

                    if 'TEMP' in prod_key:
                        desired_ticks = np.arange(-30, 41, 2)
                        cbar.ax.set_xlim(-30, 40)
                        cbar.set_ticks(desired_ticks)
                        cbar.set_ticklabels([str(t) for t in desired_ticks])
                    elif 'VIENTO' in prod_key:
                        cbar.set_ticks(wind_levels_kmh)
                        cbar.set_ticklabels([str(int(t)) for t in wind_levels_kmh])
                    elif prod_key == 'PRECIP_ACC':
                        cbar.set_ticks(precip_acc_levels)
                        cbar.set_ticklabels([str(p) for p in precip_acc_levels])
                    elif prod_key == 'PRECIP':
                        cbar.set_ticks(precip_levels)
                        cbar.set_ticklabels([str(p) for p in precip_levels])

                    plt.title(
                        f"GFS 0.25° [{reg_config['display_name']}]\n"
                        f"Salida: {day_str}/{month_str}/{year_str} {run_str}:00 UTC | Plazo: +{f_str}h (Válido: {valid_local_str} local)",
                        color='black', fontsize=10.5, fontweight='bold', loc='left', pad=12
                    )

                    fig.text(
                        0.98, 0.02, "© Andreu Busom",
                        color='white', fontsize=11, alpha=0.9,
                        ha='right', va='bottom', transform=ax.transAxes,
                        fontweight='bold',
                        path_effects=[path_effects.withStroke(linewidth=2, foreground='black')]
                    )

                    plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor=fig.get_facecolor())
                    plt.close(fig)
                    image_counters[reg_key][prod_key] += 1
                    total_images += 1
                    print(f" -> Guardado [{reg_key} | {prod_key}]: {filepath}")
                else:
                    print(f" -> Aviso: Descarga fallida para {prod_key} ({reg_key}) en plazo +{f_str}h tras varios intentos.")
                    
            except Exception as sub_e:
                print(f" -> Error en producto {prod_key} ({reg_key}): {sub_e}")
                
            finally:
                if ds_source is not None:
                    ds_source.close()
                plt.close('all')

    for tmp_file in temp_files:
        try:
            if os.path.exists(tmp_file):
                os.remove(tmp_file)
        except OSError as rm_e:
            print(f" -> No se pudo borrar {tmp_file}: {rm_e}")

temp_dir.cleanup()

elapsed_time = time.time() - start_time_global
avg_time = (elapsed_time / total_images) if total_images > 0 else 0

print("\n¡Proceso completado con éxito!")
print(f"Total de imágenes generadas: {total_images}")
print(f"Tiempo total: {elapsed_time:.2f} segundos (~{elapsed_time/60:.1f} minutos)")
print(f"Tiempo medio por imagen: {avg_time:.2f} segundos")
for reg_key, prods in image_counters.items():
    print(f"  - Región [{reg_key.upper()}]:")
    for prod_key, count in prods.items():
        print(f"      {prod_key}: {count} imágenes")