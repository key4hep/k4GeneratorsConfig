#!/usr/bin/env bash
set -e
if [ -z "${KEY4HEP_STACK}" ]; then
    source /cvmfs/sw.hsf.org/key4hep/setup.sh
fi

Sherpa MuNuUD200.yaml
convertHepMC2EDM4HEP -i hepmc3 -o edm4hep MuNuUD200.hepmc MuNuUD200.edm4hep

key4HEPAnalysis -i MuNuUD200.edm4hep -o MuNuUD200.root -p 13,-14,2,-1
