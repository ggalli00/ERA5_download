#!/bin/bash

# load python environment

yamlfile=/ERA5_ARCO_download.yaml
mpirun -n 8 python ERA5_ARCO_download.py -y $yamlfile
