#!/usr/bin/env python3
"""Check that the input is never dropped silently: cuts, defaults, unsupported generators, number of events."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

MAIN = os.environ.get("K4GC_MAIN", os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "python", "k4GeneratorsConfig.py"))

# the line(s) of a cut 11 < pT < 100 on muons in each generator
PTCUT = {
    "Herwig": ["set /Herwig/Cuts/ChargedLeptonKtCut:MinKT 11*GeV", "set /Herwig/Cuts/ChargedLeptonKtCut:MaxKT 100*GeV"],
    "Madgraph": ["set pt_min_pdg {13: 11}", "set pt_max_pdg {13: 100}"],
    "Pythia": ["1 13 PT > 11", "1 13 PT < 100"],
    "Sherpa": ["- [PT, 13, 11, 100]"],
    "Whizard": ["cuts =  all 11 < Pt <= 100 [e2]"],
}
MUON = "Processes:\n  Mu:\n    Final: [13, -13]\n"


def make(generators, body, *args, model="Model: SM\n"):
    """Return the completed process and the lines of all files, by generator/process."""
    yaml = f"Generators: [{', '.join(generators)}]\nEvents: 100\nSqrtS: 250\n{model}{body}"
    with tempfile.TemporaryDirectory() as tmp:
        with open(f"{tmp}/in.yaml", "w") as file:
            file.write(yaml)
        run = subprocess.run([sys.executable, MAIN, "--make", "--yaml", f"{tmp}/in.yaml", "--outputDir", f"{tmp}/out", *args],
                             cwd=tmp, capture_output=True, text=True)
        cards = {}
        for directory in pathlib.Path(tmp, "out").glob("*/*/"):
            lines = [line.strip() for file in directory.iterdir() for line in file.read_text().splitlines()]
            cards[f"{directory.parent.name}/{directory.name}"] = lines
    return run, cards


class Input(unittest.TestCase):

    def checkCuts(self, cards, process):
        for generator, cuts in PTCUT.items():
            for cut in cuts:
                self.assertIn(cut, cards[f"{generator}/{process}"], generator)

    def test_process_cuts(self):
        cuts = "Selectors:\n  {}:\n    Mu:\n      PT: {{Min: 11, Max: 100, Flavour: [13]}}\n"
        for key in ("Process", "process"):
            run, cards = make(PTCUT, MUON + cuts.format(key))
            self.assertEqual(run.returncode, 0, run.stderr)
            self.checkCuts(cards, "Mu")
            # same cuts if the energies are set on the command line
            run, cards = make(PTCUT, MUON + cuts.format(key), "--sqrts", "91.2", "250")
            self.assertEqual(run.returncode, 0, run.stderr)
            self.checkCuts(cards, "Mu_91200")
            self.checkCuts(cards, "Mu_250000")

    def test_several_process_cuts_with_sqrts(self):
        body = ("Processes:\n  Mu:\n    Final: [13, -13]\n  Tau:\n    Final: [15, -15]\n"
                "Selectors:\n  Process:\n    Mu:\n      PT: {Min: 11, Flavour: [13]}\n      Eta: {Max: 2, Flavour: [13]}\n"
                "    Tau:\n      PT: {Min: 12, Flavour: [15]}\n")
        _, cards = make(["Pythia"], body, "--sqrts", "250")
        self.assertIn("1 13 PT > 11", cards["Pythia/Mu_250000"])
        self.assertTrue([line for line in cards["Pythia/Mu_250000"] if line.startswith("1 13 Eta <")])
        self.assertIn("1 15 PT > 12", cards["Pythia/Tau_250000"])
        self.assertNotIn("1 15 PT > 12", cards["Pythia/Mu_250000"])

    def test_default_model(self):
        generators = ["Madgraph", "Sherpa", "Whizard"]
        _, withModel = make(generators, MUON)
        run, cards = make(generators, MUON, model="")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(cards, withModel)

    def test_unsupported_generator(self):
        # the others still get their datacards, for all processes, and the missing ones are reported
        body = "Processes:\n  ZZ:\n    Final: [23, 23]\n  Mu:\n    Final: [13, -13]\n"
        run, cards = make(["Babayaga", "KKMC", "Sherpa"], body)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(set(cards), {"Sherpa/ZZ", "Babayaga/Mu", "KKMC/Mu", "Sherpa/Mu"})
        self.assertIn("not possible with this generator: Babayaga/ZZ, KKMC/ZZ", run.stdout)

        polarised = MUON + "PolarisationDensity: [-1, 1]\nPolarisationFraction: [0.8, 0.3]\n"
        run, cards = make(["Pythia", "Sherpa"], polarised)
        self.assertEqual(set(cards), {"Sherpa/Mu"})
        self.assertIn("BEAM_1: -0.8", cards["Sherpa/Mu"])

    def test_unknown_generator(self):
        run, cards = make(["Shrepa", "Sherpa"], MUON)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("Shrepa/Mu", run.stderr)
        self.assertTrue(cards["Sherpa/Mu"])

    def test_obsolete_polarisation_keys(self):
        run, _ = make(["Sherpa"], MUON + "ElectronPolarisation: 0.8\n")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("PolarisationFraction", run.stderr)

    def test_pythia_boson_pairs(self):
        # the process has to be switched on, whatever the order of the final state
        for final, process in (([24, -24], "ffbar2WW"), ([-24, 24], "ffbar2WW"), ([23, 23], "ffbar2gmZgmZ")):
            run, cards = make(["Pythia"], f"Processes:\n  VV:\n    Final: {final}\n")
            self.assertIn(f"WeakDoubleBoson:{process} = on", cards["Pythia/VV"])
            self.assertNotIn("not implemented", run.stdout)

    def test_global_cuts(self):
        run, cards = make(PTCUT, MUON + "Selectors:\n  PT: {Min: 11, Max: 100, Flavour: [13]}\n", "--sqrts", "250")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.checkCuts(cards, "Mu_250000")

    def test_check_with_sqrts(self):
        # all generators of a directory with the list of energies
        with tempfile.TemporaryDirectory() as tmp:
            pathlib.Path(tmp, "in.yaml").write_text(f"Generators: [Sherpa]\nEvents: 100\n{MUON}")
            for args in (["--make", "--yaml", "in.yaml", "--sqrts", "250", "--outputDir", "out"],
                         ["--check", "--outputDir", "out", "--refDir", "out"]):
                run = subprocess.run([sys.executable, MAIN, *args], cwd=tmp, capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_missing_yaml(self):
        run, _ = make(["Sherpa"], MUON, "--yaml", "missing.yaml")
        self.assertNotEqual(run.returncode, 0)

    def test_nevts(self):
        run, cards = make(["Pythia"], MUON, "--nevts", "7")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Main:numberOfEvents = 7", cards["Pythia/Mu"])


if __name__ == "__main__":
    unittest.main()
