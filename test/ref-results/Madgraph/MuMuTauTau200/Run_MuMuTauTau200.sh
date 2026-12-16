#!/usr/bin/env bash
set -e
if [ -z "${KEY4HEP_STACK}" ]; then
    source /cvmfs/sw.hsf.org/key4hep/setup.sh
fi

mg5_aMC MuMuTauTau200.dat
gunzip Output/Events/run_01/unweighted_events.lhe.gz
ln -sf Output/Events/run_01/unweighted_events.lhe unweighted_events.lhe
pythiaLHERunner -f pythiaMuMuTauTau200.cmnd -l unweighted_events.lhe -o MuMuTauTau200.hepmc
convertHepMC2EDM4HEP -i hepmc3 -o edm4hep MuMuTauTau200.hepmc MuMuTauTau200.edm4hep

key4HEPAnalysis -i MuMuTauTau200.edm4hep -o MuMuTauTau200.root -p 13,-13,15,-15
