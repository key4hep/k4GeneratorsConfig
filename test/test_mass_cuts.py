#!/usr/bin/env python3
"""Check the invariant mass cuts in the Whizard and MadGraph datacards."""
import glob
import os
import subprocess
import sys
import tempfile
import unittest

MAIN = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "python", "k4GeneratorsConfig.py")


def make(generator, cut, final=(13, -13, 25)):
    """Lines of the datacard for one mass cut."""
    yaml = (f"Generators: [{generator}]\nOutputFormat: edm4hep\nOutDir: Run-Cards\nEvents: 100\n"
            f"SqrtS: 250\nModel: SM\nProcesses:\n  Test:\n    Final: {list(final)}\n"
            f"Selectors:\n  Process:\n    Test:\n      Mass: {cut}\n")
    with tempfile.TemporaryDirectory() as tmp:
        with open(f"{tmp}/in.yaml", "w") as file:
            file.write(yaml)
        run = subprocess.run([sys.executable, MAIN, "--make", "--yaml", f"{tmp}/in.yaml", "--outputDir", f"{tmp}/out"],
                             cwd=tmp, capture_output=True, text=True)
        cards = [name for name in glob.glob(f"{tmp}/out/{generator}/Test/Test.*") if name.endswith((".sin", ".dat"))]
        if run.returncode or len(cards) != 1:
            raise RuntimeError(run.stdout + run.stderr)
        with open(cards[0]) as file:
            return [line.strip() for line in file]


class MassCuts(unittest.TestCase):

    def test_whizard(self):
        # a single pair and a list of pairs give the same cut
        for flavour in ("[13, -13]", "[[13, -13]]"):
            card = make("Whizard", f"{{Min: 66, Max: 116, Flavour: {flavour}}}")
            self.assertIn("cuts =  all 66 < M <= 116 [e2,E2]", card)

    def test_madgraph(self):
        for flavour in ("[13, -13]", "[[13, -13]]", "[-13, 13]"):
            card = make("Madgraph", f"{{Min: 66, Max: 116, Flavour: {flavour}}}")
            self.assertIn("set mxx_min_pdg {13: 66}", card)
            self.assertIn("set mmllmax 116", card)
            self.assertFalse([line for line in card if "mxx_max_pdg" in line])

    def test_madgraph_one_limit(self):
        card = make("Madgraph", "{Max: 116, Flavour: [13, -13]}")
        self.assertIn("set mmllmax 116", card)
        self.assertFalse([line for line in card if "mxx_min_pdg" in line])
        card = make("Madgraph", "{Min: 66, Flavour: [13, -13]}")
        self.assertIn("set mxx_min_pdg {13: 66}", card)
        self.assertFalse([line for line in card if "max" in line])

    def test_madgraph_other_pairs(self):
        for pdg, name in ((5, "mmbbmax"), (2, "mmjjmax")):
            self.assertIn(f"set {name} 116", make("Madgraph", f"{{Max: 116, Flavour: [{pdg}, -{pdg}]}}", (pdg, -pdg)))

        self.assertIn("set mmaamax 116", make("Madgraph", "{Max: 116, Flavour: [22, 22]}", (22, 22)))

if __name__ == "__main__":
    unittest.main()
