#!/usr/bin/env bash
set -e
if [ -z "${KEY4HEP_STACK}" ]; then
    source /cvmfs/sw.hsf.org/key4hep/setup.sh
fi

whizard MuNuENu200.sin
mv proc.hepmc MuNuENu200.hepmc
convertHepMC2EDM4HEP -i hepmc3 -o edm4hep MuNuENu200.hepmc MuNuENu200.edm4hep

key4HEPAnalysis -i MuNuENu200.edm4hep -o MuNuENu200.root -p 13,-14,-11,12
