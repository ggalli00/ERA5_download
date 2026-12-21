#!/bin/bash

# load python environment on GAIA-sftp-medsea
source /home/ggalli00/VENVS/miniconda3/etc/profile.d/conda.sh
conda activate /home/ggalli00/VENVS/cds-dl

yamlfile=/home/ggalli00/ERA5/git/ERA5_download/ERA5_ARCO_download.yaml

mpirun -n 6 python ERA5_ARCO_download.py -y $yamlfile
