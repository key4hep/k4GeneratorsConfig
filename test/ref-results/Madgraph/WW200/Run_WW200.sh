#!/usr/bin/env bash
set -e
if [ -z "${KEY4HEP_STACK}" ]; then
    source /cvmfs/sw.hsf.org/key4hep/setup.sh
fi

mg5_aMC WW200.dat
gunzip Output/Events/run_01/unweighted_events.lhe.gz
ln -sf Output/Events/run_01/unweighted_events.lhe unweighted_events.lhe
pythiaLHERunner -f pythiaWW200.cmnd -l unweighted_events.lhe -o WW200.hepmc
convertHepMC2EDM4HEP -i hepmc3 -o edm4hep WW200.hepmc WW200.edm4hep

key4HEPAnalysis -i WW200.edm4hep -o WW200.root -p 24,-24
