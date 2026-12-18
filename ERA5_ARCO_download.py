import sys
import numpy as np
import xarray as xr
import pandas as pd
from argparse import ArgumentParser
from pathlib import Path
import yaml

'''
downloads ERA5 data from some ARCO dataset
this one is tested on the url:
gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3
may not work with other urls

run as:
mpirun -n 4 python ERA5_ARCO_download.py
'''

try:
    sys.stdout.reconfigure(line_buffering=True)
except Exception:
    pass

try:
    from mpi4py import MPI
    comm = MPI.COMM_WORLD
    rank = comm.Get_rank()
    nranks = comm.size
except:
    comm = None
    rank = 0
    nranks = 1

def argument():
    parser = ArgumentParser()
    parser.add_argument('--yamlfile','-y',
                        type=str,
                        required=True,
                        help='file with all parameters')
    return parser.parse_args()

def load_parameters(yamlfile):
    with open(yamlfile) as f:
        Params = yaml.load(f, Loader=yaml.Loader)
    return(Params)

# Load parameters:
# yamlfile = 'ERA5_ARCO_download.yaml'; Params = load_parameters(yamlfile)
Params = load_parameters(argument().yamlfile)

outdir = Params["outdir"]
overwrite = Params["overwrite"]
ERA5_url = Params["ERA5_url"]
short_names = Params["short_names"][0]
latmin = Params["latmin"]
latmax = Params["latmax"]
lonmin = Params["lonmin"]
lonmax = Params["lonmax"]
start_date = Params["start_date"]
end_date = Params["end_date"]

# Open one of the Zarr objects with xarray, the default example opens the geo-chunked surface variables
D = xr.open_zarr(
       ERA5_url,
       chunks=None,
       storage_options=dict(token='anon'),
       consolidated=True,
)

# Normalise coordinates: the dataset stores latitude descending (90 -> -90)
# and longitude in [0, 360). Reorder both to ascending so that latitude/longitude
# slicing below is correct.
lat = D.latitude.values
lat_order = np.argsort(lat)
lon = D.longitude.values
lon_new = (lon + 180) % 360 - 180
lon_order = np.argsort(lon_new)
D = D.isel(latitude=lat_order, longitude=lon_order)
D = D.assign_coords(latitude=lat[lat_order], longitude=lon_new[lon_order])

# SUBSET VARIABLES
# retrieve list of variables in the dataset from the short names
myvars = [var for var in D.data_vars if D[var].attrs.get("short_name") in short_names]
D = D[myvars]

# rename variables to their short names
D = D.rename({var: D[var].attrs.get("short_name") for var in myvars})

# subset lat, lon
D = D.sel(
      latitude=slice(latmin, latmax),
      longitude=slice(lonmin, lonmax)
)

# encode compression of output
encoding = {var: {"zlib": True, "complevel": 5} for var in short_names}

# Loop on dates and daily mean
for day in pd.date_range(start_date, end_date, freq="D")[rank::nranks]:
    daystr = str(day).split(' ')[0]
    outfile = Path(f"{outdir}/ERA5_Med.{daystr}.nc")
    if outfile.exists() and not overwrite:
        print(f"skip (exists): {outfile}")
        continue
    D_day = D.sel(time=slice(day, day + pd.Timedelta(days=1) - pd.Timedelta(seconds=1))).mean(dim="time", keepdims=True).assign_coords(time=[day])
    #
    print(f"saving: {outfile} rank={rank}/{nranks}", flush=True)
    D_day.to_netcdf(outfile, encoding=encoding)
    D_day.close()

D.close()
    

    
    

