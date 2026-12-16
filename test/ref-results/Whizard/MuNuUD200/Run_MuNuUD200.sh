#!/usr/bin/env bash
set -e
if [ -z "${KEY4HEP_STACK}" ]; then
    source /cvmfs/sw.hsf.org/key4hep/setup.sh
fi

whizard MuNuUD200.sin
mv proc.hepmc MuNuUD200.hepmc
convertHepMC2EDM4HEP -i hepmc3 -o edm4hep MuNuUD200.hepmc MuNuUD200.edm4hep

key4HEPAnalysis -i MuNuUD200.edm4hep -o MuNuUD200.root -p 13,-14,2,-1
