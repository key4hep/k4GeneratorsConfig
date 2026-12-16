#!/usr/bin/env bash
set -e
if [ -z "${KEY4HEP_STACK}" ]; then
    source /cvmfs/sw.hsf.org/key4hep/setup.sh
fi

mg5_aMC ZZ200.dat
gunzip Output/Events/run_01/unweighted_events.lhe.gz
ln -sf Output/Events/run_01/unweighted_events.lhe unweighted_events.lhe
pythiaLHERunner -f pythiaZZ200.cmnd -l unweighted_events.lhe -o ZZ200.hepmc
convertHepMC2EDM4HEP -i hepmc3 -o edm4hep ZZ200.hepmc ZZ200.edm4hep

key4HEPAnalysis -i ZZ200.edm4hep -o ZZ200.root -p 23,23
