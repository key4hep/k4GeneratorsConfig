#!/usr/bin/env bash
set -e
if [ -z "${KEY4HEP_STACK}" ]; then
    source /cvmfs/sw.hsf.org/key4hep/setup.sh
fi

whizard WW200.sin
mv proc.hepmc WW200.hepmc
convertHepMC2EDM4HEP -i hepmc3 -o edm4hep WW200.hepmc WW200.edm4hep

key4HEPAnalysis -i WW200.edm4hep -o WW200.root -p 24,-24
