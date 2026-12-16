#!/usr/bin/env bash
set -e
if [ -z "${KEY4HEP_STACK}" ]; then
    source /cvmfs/sw.hsf.org/key4hep/setup.sh
fi

mg5_aMC MuNuENu200.dat
gunzip Output/Events/run_01/unweighted_events.lhe.gz
ln -sf Output/Events/run_01/unweighted_events.lhe unweighted_events.lhe
pythiaLHERunner -f pythiaMuNuENu200.cmnd -l unweighted_events.lhe -o MuNuENu200.hepmc
convertHepMC2EDM4HEP -i hepmc3 -o edm4hep MuNuENu200.hepmc MuNuENu200.edm4hep

key4HEPAnalysis -i MuNuENu200.edm4hep -o MuNuENu200.root -p 13,-14,-11,12
