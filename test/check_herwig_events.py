#!/usr/bin/env python3
"""Check the flavour and the pT cut in the Herwig events: check_herwig_events.py Run-Cards/Herwig"""
import glob
import math
import sys

# process: final state lepton, pT cut (without ISR and FSR the generated leptons respect it)
SAMPLES = {"Muon91.2": (13, 20.), "Muon350": (13, None), "Tau91.2": (15, None), "Tau350": (15, None)}


def readEvents(filename):
    """Particles (pdg, pT, status) of each event in a HepMC2 ASCII file."""
    event = None
    with open(filename) as file:
        for line in file:
            if line.startswith("E "):
                if event is not None:
                    yield event
                event = []
            elif line.startswith("P ") and event is not None:
                field = line.split()
                event.append((int(field[2]), math.hypot(float(field[3]), float(field[4])), int(field[8])))
    if event is not None:
        yield event


def check(filename, lepton, ptMin):
    nEvents = wrongFlavour = belowCut = 0
    for event in readEvents(filename):
        nEvents += 1
        pdgs = {pdg for pdg, _, _ in event}
        # tau decays give muons, so only the tau can be excluded in the muon samples
        if not {lepton, -lepton} <= pdgs or (lepton == 13 and 15 in pdgs):
            wrongFlavour += 1
        elif ptMin and any(abs(pdg) == lepton and status == 1 and pt < ptMin * (1 - 1e-6)
                           for pdg, pt, status in event):
            belowCut += 1
    print(f"{filename}: {nEvents} events, {wrongFlavour} with the wrong flavour, {belowCut} below the pT cut")
    return nEvents > 0 and wrongFlavour == 0 and belowCut == 0


if __name__ == "__main__":
    success = True
    for process, (lepton, ptMin) in SAMPLES.items():
        files = glob.glob(f"{sys.argv[1]}/{process}/*.hepmc")
        if len(files) != 1:
            print(f"{process}: expected one hepmc file, found {len(files)}")
            success = False
        success = all([success] + [check(name, lepton, ptMin) for name in files])
    sys.exit(0 if success else 1)
