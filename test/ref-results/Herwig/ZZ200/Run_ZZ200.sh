#!/usr/bin/env bash
set -e
if [ -z "${KEY4HEP_STACK}" ]; then
    source /cvmfs/sw.hsf.org/key4hep/setup.sh
fi

Herwig read ZZ200.in
Herwig run ZZ200.run
convertHepMC2EDM4HEP -i hepmc2 -o edm4hep ZZ200.hepmc ZZ200.edm4hep

key4HEPAnalysis -i ZZ200.edm4hep -o ZZ200.root -p 23,23
