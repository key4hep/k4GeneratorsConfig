#!/usr/bin/env python3
"""Check the datacards of boson pair and four fermion processes: process, couplings and cuts."""
import os
import subprocess
import sys
import tempfile
import unittest

PYTHON = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "python")
MAIN = os.path.join(PYTHON, "k4GeneratorsConfig.py")
sys.path.insert(0, PYTHON)
from CKM import CKM
EXTENSION = {"Sherpa": ".yaml", "Whizard": ".sin", "Madgraph": ".dat", "Pythia": ".dat", "Herwig": ".in"}

SEMILEPTONIC = [13, -14, 2, -1]
ZZ = [13, -13, 15, -15]


def make(generator, final, selectors="", sqrts=None, extra=""):
    """Lines of the datacard for one final state, optionally with --sqrts."""
    order = "[2,0]" if len(final) == 2 else "[4,0]"
    yaml = (f"Generators: [{generator}]\nOutputFormat: edm4hep\nOutDir: Run-Cards\nEvents: 100\n"
            f"SqrtS: 200\nModel: SM\nProcesses:\n  Test:\n    Final: {final}\n    Order: {order}\n{extra}")
    if selectors:
        yaml += f"Selectors:\n  Process:\n    Test:\n{selectors}"
    with tempfile.TemporaryDirectory() as tmp:
        with open(f"{tmp}/in.yaml", "w") as file:
            file.write(yaml)
        command = [sys.executable, MAIN, "--make", "--yaml", f"{tmp}/in.yaml", "--outputDir", f"{tmp}/out"]
        name = "Test"
        if sqrts is not None:
            command += ["--sqrts", str(sqrts)]
            name = f"Test_{int(sqrts*1000)}"
        run = subprocess.run(command, cwd=tmp, capture_output=True, text=True)
        card = f"{tmp}/out/{generator}/{name}/{name}{EXTENSION[generator]}"
        if run.returncode or not os.path.isfile(card):
            raise RuntimeError(run.stdout + run.stderr)
        with open(card) as file:
            return [line.strip() for line in file]


class FourFermionDatacards(unittest.TestCase):

    def test_pythia_boson_pairs(self):
        # W+W- is sorted as [-24, 24]
        for final in ([24, -24], [-24, 24]):
            card = make("Pythia", final)
            self.assertIn("WeakDoubleBoson:ffbar2WW = on", card)
            self.assertIn("PhaseSpace:useBreitWigners = off", card)
        card = make("Pythia", [23, 23])
        self.assertIn("WeakDoubleBoson:ffbar2gmZgmZ = on", card)
        # no virtual photons; the cross section is zero without the Breit-Wigner
        self.assertIn("WeakZ0:gmZmode = 2", card)
        self.assertNotIn("PhaseSpace:useBreitWigners = off", card)

    def test_herwig_boson_pairs(self):
        for final, process in (([24, -24], "WW"), ([23, 23], "ZZ")):
            card = make("Herwig", final)
            self.assertIn(f"set MEee2VV:Process {process}", card)
            self.assertIn("set MEee2VV:MassOption OnMassShell", card)

    def test_process(self):
        self.assertIn("- 11 -11 -> 13 -14 2 -1:", make("Sherpa", SEMILEPTONIC))
        self.assertIn("Order: {QCD: 0, EW: 4}", make("Sherpa", SEMILEPTONIC))
        # Whizard: quarks are lower case, antiquarks upper case
        self.assertIn("process proc = e1, E1 => e2, N2, u, D", make("Whizard", SEMILEPTONIC))
        self.assertIn("generate e- e+ > mu- vm~ u d~", make("Madgraph", SEMILEPTONIC))

    def test_ckm_default(self):
        # the same matrix in all generators: elements, angles or Wolfenstein parameters
        card = "\n".join(make("Sherpa", SEMILEPTONIC))
        self.assertIn('CKM: {Matrix_Elements: {"0,0": 0.974005, "0,1": 0.226499, "0,2": 0.003615, "1,0": -0.226366,', card)
        for line in ("vckm11 = 0.974005", "vckm12 = 0.226499", "vckm21 = -0.226366", "vckm33 = 0.999172"):
            self.assertIn(line, make("Whizard", SEMILEPTONIC))
        for line in ("set lamWS 0.2265", "set AWS 0.79"):
            self.assertIn(line, make("Madgraph", SEMILEPTONIC))
        # Pythia rejects values outside of its range without force
        self.assertIn("StandardModel:Vcb force = 0.040529", make("Pythia", [24, -24]))
        self.assertIn("set /Herwig/CKM:theta_12 0.228483", make("Herwig", [24, -24]))

    def test_ckm_input(self):
        unit = "CKM: {Lambda: 0}\n"
        self.assertIn('CKM: {Matrix_Elements: {"0,0": 1.0, "0,1": 0.0, "0,2": 0.0, "1,0": 0.0, "1,1": 1.0, "1,2": 0.0, '
                      '"2,0": 0.0, "2,1": 0.0, "2,2": 1.0}}', make("Sherpa", SEMILEPTONIC, extra=unit))
        for line in ("vckm11 = 1.0", "vckm12 = 0.0", "vckm21 = 0.0"):
            self.assertIn(line, make("Whizard", SEMILEPTONIC, extra=unit))
        self.assertIn("set lamWS 0", make("Madgraph", SEMILEPTONIC, extra=unit))
        self.assertIn("StandardModel:Vud force = 1.0", make("Pythia", [24, -24], extra=unit))
        self.assertIn("set /Herwig/CKM:theta_12 0.0", make("Herwig", [24, -24], extra=unit))
        # the other parameters keep their default, the keys are case insensitive
        self.assertIn("set AWS 0.79", make("Madgraph", SEMILEPTONIC, extra="ckm: {lambda: 0.2}\n"))

    def test_ckm_invalid(self):
        for setting in ("{Lamda: 0.2}", "{Lambda: 1.2}", "{A: large}", "[0.2, 0.8]"):
            with self.assertRaises(RuntimeError, msg=setting):
                make("Sherpa", SEMILEPTONIC, extra=f"CKM: {setting}\n")

    def test_ckm_unitary(self):
        ckm = CKM({"Lambda": 0.3, "A": 0.9, "RhoBar": 0.2, "EtaBar": 0.4})
        for i, row1 in enumerate(ckm.matrix):
            for j, row2 in enumerate(ckm.matrix):
                product = sum(a*b.conjugate() for a, b in zip(map(complex, row1), map(complex, row2)))
                self.assertAlmostEqual(abs(product - (i == j)), 0, places=12)

    def test_ckm_only_where_needed(self):
        # no W bosons in fermion pair production at tree level
        self.assertFalse([line for line in make("Sherpa", [2, -2]) if line.startswith("CKM:")])
        self.assertFalse([line for line in make("Whizard", [13, -13]) if line.startswith("vckm")])

    def test_madgraph_default_cuts(self):
        # the default cuts are removed before the requested ones are set
        card = make("Madgraph", ZZ, "      PT: {Min: 5, Max: 100, Flavour: [13, -13]}\n")
        self.assertLess(card.index("set no_parton_cut"), card.index("set pt_min_pdg {13: 5}"))
        self.assertNotIn("set no_parton_cut", make("Madgraph", [13, -13]))

    def test_madgraph_several_flavours(self):
        # each "set x_pdg {..}" overwrites the previous one
        card = make("Madgraph", ZZ, "      PT: {Min: 5, Max: 100, Flavour: [13, -13, 15, -15]}\n")
        self.assertEqual([line for line in card if "_pdg" in line],
                         ["set pt_min_pdg {13: 5, 15: 5}", "set pt_max_pdg {13: 100, 15: 100}"])

    def test_mass_pairs(self):
        # one pair, list with one pair, list with two pairs
        for flavour, pairs in (("[13, -13]", 1), ("[[13, -13]]", 1), ("[[13, -13], [15, -15]]", 2)):
            cut = f"      Mass: {{Min: 10, Max: 200, Flavour: {flavour}}}\n"
            card = make("Sherpa", ZZ, cut)
            self.assertEqual([line for line in card if "Mass," in line],
                             ["- [Mass, 13, -13, 10, 200]", "- [Mass, 15, -15, 10, 200]"][:pairs])
            card = " ".join(make("Whizard", ZZ, cut))
            for pair in ("[e2,E2]", "[e3,E3]")[:pairs]:
                self.assertIn(f"all 10 < M <= 200 {pair}", card)
            card = make("Madgraph", ZZ, cut)
            self.assertIn("set mxx_min_pdg " + ("{13: 10}", "{13: 10, 15: 10}")[pairs - 1], card)
            self.assertFalse([line for line in card if "mxx_max_pdg" in line])

    def test_whizard_observables(self):
        # Whizard ignores cuts on unknown observables, the names are case sensitive
        for selector, name in (("PT", "Pt"), ("Energy", "E"), ("Rapidity", "Rap"), ("Eta", "Eta"), ("Theta", "Theta")):
            card = make("Whizard", ZZ, f"      {selector}: {{Min: 1, Max: 2, Flavour: [13]}}\n")
            self.assertIn(f"cuts =  all 1 < {name} <= 2 [e2]", card)

    def test_cuts_in_energy_scan(self):
        # --sqrts extends the process name, the cuts have to follow
        cuts = ("      PT: {Min: 5, Max: 100, Flavour: [13]}\n"
                "      Mass: {Min: 10, Max: 200, Flavour: [[13, -13], [15, -15]]}\n")
        for sqrts in (200, 240.5):
            card = make("Sherpa", ZZ, cuts, sqrts)
            self.assertIn(f"BEAM_ENERGIES: {sqrts/2}", card)
            for line in ("- [PT, 13, 5, 100]", "- [Mass, 13, -13, 10, 200]", "- [Mass, 15, -15, 10, 200]"):
                self.assertIn(line, card)


if __name__ == "__main__":
    unittest.main()
