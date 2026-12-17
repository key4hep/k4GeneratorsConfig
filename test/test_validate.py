#!/usr/bin/env python3
"""Check that --validate finds settings without effect and accepts a correct file."""
import os
import subprocess
import sys
import tempfile
import unittest

MAIN = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "python", "k4GeneratorsConfig.py")
GOOD = {"Generators": "[Madgraph, Sherpa, Whizard]", "Events": "100", "EventMode": "unweighted", "SqrtS": "250", "Model": "SM",
        "Processes": "{Mu: {Final: [13, -13]}}"}


def validate(changes, *args):
    """Validate GOOD with changes, a value of None removes the setting"""
    settings = {key: value for key, value in {**GOOD, **changes}.items() if value is not None}
    with tempfile.TemporaryDirectory() as tmp:
        with open(f"{tmp}/in.yaml", "w") as file:
            file.writelines(f"{key}: {value}\n" for key, value in settings.items())
        run = subprocess.run([sys.executable, MAIN, "--validate", "--yaml", f"{tmp}/in.yaml", *args],
                             cwd=tmp, capture_output=True, text=True)
        files = os.listdir(tmp)
    return run, files


class Validate(unittest.TestCase):

    def checkError(self, message, changes, *args):
        run, _ = validate(changes, *args)
        self.assertNotEqual(run.returncode, 0, run.stdout)
        self.assertIn(message, run.stdout)

    def checkGood(self, changes, *args):
        run, files = validate(changes, *args)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(files, ["in.yaml"])
        return run.stdout

    def test_good(self):
        self.assertIn("0 error(s), 0 warning(s)", self.checkGood({}))
        self.checkGood({"SqrtS": None}, "--sqrts", "91.2", "250")
        self.checkGood({"Selectors": "{PT: {Min: 10, Flavour: [13, -13]}, Process: {Mu: {Eta: {Max: 2, Flavour: [13, -13]}}}}"},
                       "--sqrts", "91.2", "250")

    def test_unknown_settings(self):
        self.checkError("isrmodee: unknown setting, it has no effect, did you mean ISRMode?", {"isrmodee": "1"})
        self.checkError("Mu: ordr: unknown setting", {"Processes": "{Mu: {Final: [13, -13], Ordr: [2, 0]}}"})
        self.checkError("RandomSeed", {"RandomSeed": "3"})
        self.checkError("OutputFormat: hepmc unknown", {"OutputFormat": "hepmc"})
        self.checkError("Shrepa unknown", {"Generators": "[Shrepa, Sherpa]"})

    def test_missing_settings(self):
        self.checkError("no SqrtS", {"SqrtS": None})
        self.checkError("Final not set", {"Processes": "{Mu: {Initial: [11, -11]}}"})
        self.checkError("Beamstrahlung has no effect", {"Beamstrahlung": "ILC", "Generators": "[Whizard]"})

    def test_cuts(self):
        for cuts, message in (("{Process: {Muu: {PT: {Min: 10, Flavour: [13]}}}}", "Muu: no process of this name"),
                              ("{DR: {Min: 0.4, Flavour: [13, -13]}}", "DR: unknown setting"),
                              ("{Theta: {Min: 15, Flavour: [13]}}", "Unit has to be deg or rad"),
                              ("{PT: {Min: 10}}", "Flavour not set"),
                              ("{Process: {Mu: {PT: {Min: 10, Flavour: [15]}}}}", "not in the final state")):
            self.checkError(message, {"Selectors": cuts})

    def test_cut_not_applied(self):
        # Whizard has no ET cut and KKMC no cuts at all
        self.checkError("Whizard: cut et is not applied", {"Selectors": "{ET: {Min: 10, Flavour: [13]}}"})
        # neither Sherpa nor MadGraph can cut on the angle between two particles
        run, _ = validate({"Selectors": "{Angle: {Min: 0.5, Flavour: [13, -13]}}"})
        for generator in ("Madgraph", "Sherpa", "Whizard"):
            self.assertIn(f"{generator}: cut angle is not applied", run.stdout)
        self.checkError("KKMC: cut pt is not applied", {"Generators": "[KKMC]", "Selectors": "{PT: {Min: 10, Flavour: [13]}}"})
        # a cut on another particle is not expected in the datacard
        self.checkGood({"Selectors": "{PT: {Min: 10, Flavour: [15]}}"})

    def test_process_not_possible(self):
        zgamma = "{ZA: {Final: [23, 22]}}"
        self.assertIn("KKMC: no datacard", self.checkGood({"Generators": "[KKMC, Sherpa]", "Processes": zgamma}))
        self.checkError("Pythia: process not known", {"Generators": "[Pythia]", "Processes": zgamma})
        self.checkGood({"Generators": "[Pythia]", "Processes": zgamma, "Pythia": "{'WeakBosonAndParton:ffbar2gmZgm': 'on'}"})

    def test_threshold(self):
        zh = {"Processes": "{ZH: {Final: [23, 25]}}"}
        self.assertIn("below threshold", self.checkGood({**zh, "SqrtS": "200"}))
        self.assertNotIn("below threshold", self.checkGood({**zh, "SqrtS": "240"}))

    def test_stops_make(self):
        run, files = validate({"isrmodee": "1"}, "--make", "--outputDir", "out")
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(files, ["in.yaml"])
        run, files = validate({}, "--make", "--outputDir", "out")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("out", files)


if __name__ == "__main__":
    unittest.main()
