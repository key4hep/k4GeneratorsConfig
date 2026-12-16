#!/usr/bin/env python3
"""Check the Herwig datacards: process selection, cuts, ISR/FSR, EW scheme and interface names."""
import os
import re
import subprocess
import sys
import tempfile
import unittest

MAIN = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "python", "k4GeneratorsConfig.py")

# interfaces used in the datacards, from the Herwig and ThePEG sources
INTERFACES = {
    "EventGenerator:EventHandler": {"BeamA", "BeamB"},
    "EventGenerator": {"NumberOfEvents", "AnalysisHandlers"},
    "EventGenerator:RandomNumberGenerator": {"Seed"},
    "/Herwig/EventHandlers/Luminosity": {"Energy"},
    "/Herwig/Shower/ShowerHandler": {"Interactions"},
    "/Herwig/Model": {"EW/Scheme", "EW/FermiConstant", "EW/AlphaEM", "QCD/AlphaS"},
    "/Herwig/CKM": {"theta_12", "theta_13", "theta_23", "delta"},
    "/Herwig/Analysis/HepMCFile": {"PrintEvent", "Format", "Units", "Filename"},
    "SubProcess": {"MatrixElements"},
    "MEee2gZ2ll": {"Allowed"},
    "MEee2gZ2qq": {"MinimumFlavour", "MaximumFlavour"},
    "MEee2VV": {"Process", "MassOption"},
    "/Herwig/Cuts/Cuts": {"OneCuts", "MultiCuts"},
    "/Herwig/Cuts/ChargedLeptonKtCut": {"MinKT", "MaxKT", "MinEta", "MaxEta"},
    "/Herwig/Cuts/HiggsBosonKtCut": {"MinKT", "MaxKT", "MinRapidity", "MaxRapidity"},
    "/Herwig/Cuts/ZBosonKtCut": {"MinKT", "MaxKT", "MinRapidity", "MaxRapidity"},
    "/Herwig/Cuts/WBosonKtCut": {"MinKT", "MaxKT", "MinRapidity", "MaxRapidity"},
    "/Herwig/Cuts/MassCut": {"MinM", "MaxM"},
}
PARTICLE = re.compile(r"/Herwig/Particles/(e-|e\+|Z0|W\+|h0|t)$")


def make(final, extra="", sqrts=250):
    """Datacard and run script for one final state."""
    yaml = (f"Generators: [Herwig]\nOutputFormat: edm4hep\nOutDir: Run-Cards\nEvents: 100\n"
            f"SqrtS: {sqrts}\nModel: SM\nProcesses:\n  Test:\n    Final: {final}\n{extra}")
    with tempfile.TemporaryDirectory() as tmp:
        with open(f"{tmp}/in.yaml", "w") as file:
            file.write(yaml)
        run = subprocess.run([sys.executable, MAIN, "--make", "--yaml", f"{tmp}/in.yaml", "--outputDir", f"{tmp}/out"],
                             cwd=tmp, capture_output=True, text=True)
        directory = f"{tmp}/out/Herwig/Test"
        if run.returncode or not os.path.isdir(directory):
            raise RuntimeError(run.stdout + run.stderr)
        card = script = None
        for name in os.listdir(directory):
            with open(f"{directory}/{name}") as file:
                if name.endswith(".in"):
                    card = file.read().splitlines()
                elif name.endswith(".sh"):
                    script = file.read()
    return card, script


class HerwigDatacards(unittest.TestCase):

    def checkInterfaces(self, card):
        for line in card:
            if line.split()[0] not in ("set", "insert"):
                continue
            obj, interface = line.split()[1].rsplit(":", 1)
            if PARTICLE.match(obj):
                self.assertIn(interface, {"NominalMass", "Width", "PDF"}, line)
            else:
                self.assertIn(obj, INTERFACES, line)
                self.assertIn(interface, INTERFACES[obj], line)

    def test_leptons(self):
        for pdg, name in ((13, "Muon"), (15, "Tau")):
            card, _ = make([pdg, -pdg])
            self.assertIn("insert SubProcess:MatrixElements 0 MEee2gZ2ll", card)
            self.assertIn(f"set MEee2gZ2ll:Allowed {name}", card)
            self.checkInterfaces(card)

    def test_quarks(self):
        for pdg in range(1, 7):
            card, _ = make([pdg, -pdg], sqrts=500)
            self.assertIn("insert SubProcess:MatrixElements 0 MEee2gZ2qq", card)
            self.assertIn(f"set MEee2gZ2qq:MinimumFlavour {pdg}", card)
            self.assertIn(f"set MEee2gZ2qq:MaximumFlavour {pdg}", card)
            self.checkInterfaces(card)

    def test_bosons(self):
        for final, lines in (([23, 23], ["insert SubProcess:MatrixElements 0 MEee2VV", "set MEee2VV:Process ZZ"]),
                             ([24, -24], ["insert SubProcess:MatrixElements 0 MEee2VV", "set MEee2VV:Process WW"]),
                             ([23, 25], ["insert SubProcess:MatrixElements 0 MEee2ZH"])):
            card, _ = make(final)
            for line in lines:
                self.assertIn(line, card)
            self.checkInterfaces(card)

    def test_isr(self):
        noPDF = "set /Herwig/Particles/e-:PDF /Herwig/Partons/NoPDF"
        self.assertIn(noPDF, make([13, -13])[0])
        self.assertNotIn(noPDF, make([13, -13], "ISRMode: 1\n")[0])

    def test_fsr(self):
        noQED = "set /Herwig/Shower/ShowerHandler:Interactions QCD"
        self.assertIn(noQED, make([13, -13])[0])
        self.assertNotIn(noQED, make([13, -13], "FSRMode: 1\n")[0])

    def test_gmu_scheme(self):
        # the G_mu scheme takes GF, MW and MZ; sin2theta would be overwritten
        card = make([13, -13])[0]
        self.assertIn("set /Herwig/Model:EW/Scheme GMuScheme", card)
        for key in ("EW/FermiConstant", "W+:NominalMass", "Z0:NominalMass"):
            self.assertEqual(sum(key in line for line in card), 1, key)
        self.assertFalse([line for line in card if "Sin2ThetaW" in line])

    def selectors(self, text, final=(13, -13)):
        return make(list(final), "Selectors:\n  Process:\n    Test:\n" + text)[0]

    def test_pt_cut(self):
        card = self.selectors("      PT: {Min: 20, Max: 45.6, Flavour: [-13, 13]}\n")
        self.assertEqual(card.count("insert /Herwig/Cuts/Cuts:OneCuts 0 /Herwig/Cuts/ChargedLeptonKtCut"), 1)
        self.assertIn("set /Herwig/Cuts/ChargedLeptonKtCut:MinKT 20*GeV", card)
        self.assertIn("set /Herwig/Cuts/ChargedLeptonKtCut:MaxKT 45.6*GeV", card)
        self.checkInterfaces(card)

    def test_theta_cut(self):
        card = self.selectors("      Theta: {Min: 90, Max: 135, Unit: deg, Flavour: [13]}\n")
        values = {line.split()[1].split(":")[1]: float(line.split()[2])
                  for line in card if line.startswith("set /Herwig/Cuts/ChargedLeptonKtCut")}
        self.assertAlmostEqual(values["MinEta"], -0.881374, places=5)
        self.assertAlmostEqual(values["MaxEta"], 0., places=5)

    def test_mass_cut(self):
        card = self.selectors("      Mass: {Min: 50, Max: 200, Flavour: [[13, -13]]}\n")
        self.assertIn("insert /Herwig/Cuts/Cuts:MultiCuts 0 /Herwig/Cuts/MassCut", card)
        self.assertIn("set /Herwig/Cuts/MassCut:MinM 50*GeV", card)
        self.assertIn("set /Herwig/Cuts/MassCut:MaxM 200*GeV", card)
        self.checkInterfaces(card)

    def test_mass_cut_at_sqrts(self):
        # rounding would reject the events at m = sqrts
        card = self.selectors("      Mass: {Min: 50, Max: 250, Flavour: [[13, -13]]}\n")
        self.assertIn("set /Herwig/Cuts/MassCut:MinM 50*GeV", card)
        self.assertFalse([line for line in card if "MaxM" in line])

    def test_user_settings_keep_case(self):
        card = make([13, -13], "Herwig:\n  set /Herwig/Shower/ShowerHandler:Interactions: ALL\n")[0]
        self.assertEqual([line for line in card if "Interactions" in line],
                         ["set /Herwig/Shower/ShowerHandler:Interactions ALL"])

    def test_output(self):
        card, script = make([13, -13])
        self.assertIn("set /Herwig/Analysis/HepMCFile:PrintEvent 100", card)
        self.assertEqual(card[-1], "saverun Test EventGenerator")
        for command in ("Herwig read Test.in", "Herwig run Test.run",
                        "convertHepMC2EDM4HEP -i hepmc2 -o edm4hep Test.hepmc Test.edm4hep"):
            self.assertIn(command, script)


if __name__ == "__main__":
    unittest.main()
