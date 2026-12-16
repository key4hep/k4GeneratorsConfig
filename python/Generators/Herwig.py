from .GeneratorBase import GeneratorBase

class Herwig(GeneratorBase):
    """Herwig class"""

    def __init__(self, procinfo):
        super().__init__(procinfo, "Herwig", "in")

        self.version = "x.y.z"

        self.executable = "Herwig"

    def setModelParameters(self):
        # no alphaS and MZ, these are default
        self.addModelParameter('GFermi')
        # alpha(0), used for the QED shower only
        self.addModelParameter('alphaEM')
        # G_mu scheme (set in fill_run): sin2theta and the hard process alpha follow from GF, MW, MZ
        self.addModelParticleProperty(pdg_code=23, property_type='mass')
        self.addModelParticleProperty(pdg_code=23, property_type='width')
        self.addModelParticleProperty(pdg_code=24, property_type='mass')
        self.addModelParticleProperty(pdg_code=24, property_type='width')

    def execute(self):
        # prepare the datacard
        self.fill_datacard()
        # prepare the key4hep script
        self.fill_key4hepScript()

    def fill_datacard(self):
        # prepare the datacard
        self.fill_run()
        # as a last step we need to add the writing out of the EventGenerator
        self.add2GeneratorDatacard(f"saverun {self.GeneratorDatacardBase} EventGenerator\n")

    def fill_run(self):

        initialState = [self.procinfo.get_beam_flavour(1), self.procinfo.get_beam_flavour(2)]
        if initialState[0]*initialState[1] == -121:
            self.add2GeneratorDatacard("read snippets/EECollider.in\n")

        beamA = self.pdg_to_herwig(initialState[0])
        beamB = self.pdg_to_herwig(initialState[1])

        self.add2GeneratorDatacard("cd /Herwig/Generators\n")
        self.addOption2GeneratorDatacard("set EventGenerator:EventHandler:BeamA", f"/Herwig/Particles/{beamA}")
        self.addOption2GeneratorDatacard("set EventGenerator:EventHandler:BeamB", f"/Herwig/Particles/{beamB}")
        self.addOption2GeneratorDatacard("set /Herwig/EventHandlers/Luminosity:Energy",str(self.procinfo.get("sqrts"))+"*GeV")
        self.addOption2GeneratorDatacard("set EventGenerator:NumberOfEvents", self.procinfo.settings.get_nevents())

        self.addOption2GeneratorDatacard("set EventGenerator:RandomNumberGenerator:Seed", self.procinfo.get_rndmSeed())

        # ISR: Herwig's default lepton PDF is the electron structure function
        if not self.procinfo.get("isrmode"):
            self.addOption2GeneratorDatacard(f"set /Herwig/Particles/{beamA}:PDF", "/Herwig/Partons/NoPDF")
            self.addOption2GeneratorDatacard(f"set /Herwig/Particles/{beamB}:PDF", "/Herwig/Partons/NoPDF")

        # FSR: the shower radiates photons by default, the QCD shower stays on
        if not self.procinfo.get("fsrmode"):
            self.addOption2GeneratorDatacard("set /Herwig/Shower/ShowerHandler:Interactions", "QCD")

        self.addOption2GeneratorDatacard("set /Herwig/Model:EW/Scheme", "GMuScheme")

        # now add the model parameters
        self.prepareParameters()
        ckm = self.getCKM()
        if ckm is not None:
            for name, value in (("theta_12", ckm.theta12), ("theta_13", ckm.theta13),
                                ("theta_23", ckm.theta23), ("delta", ckm.delta)):
                self.addOption2GeneratorDatacard(f"set /Herwig/CKM:{name}", round(value, 6))

        # now add the particles checking for overlap with ProcDB
        self.prepareParticles()

        # add the procDB settings
        self.add2GeneratorDatacard("cd /Herwig/MatrixElements\n")
        for key in self.procDB.getDict():
            value = self.procDB.getDict()[key]
            self.addOption2GeneratorDatacard(key,value)

        self.writeAllSelectors()

        # the generator settings from yaml are set last as they superseed all previous settings
        # (read again: Herwig is case sensitive, the keys in gen_settings are lower case)
        settings = self.procinfo.settings.get_block("herwig")
        if settings is not None:
            for key, value in settings.items():
                self.addOption2GeneratorDatacard(key, value)

        # activate writing out the HepMC file
        self.add2GeneratorDatacard("cd /Herwig/Generators\n")
        self.add2GeneratorDatacard("insert EventGenerator:AnalysisHandlers 0 /Herwig/Analysis/HepMCFile\n")
        self.add2GeneratorDatacard(f"set /Herwig/Analysis/HepMCFile:PrintEvent {self.procinfo.settings.get_nevents()}\n")
        self.add2GeneratorDatacard("set /Herwig/Analysis/HepMCFile:Format GenEvent\n")
        self.add2GeneratorDatacard("set /Herwig/Analysis/HepMCFile:Units GeV_mm\n")
        self.add2GeneratorDatacard(f"set /Herwig/Analysis/HepMCFile:Filename {self.GeneratorDatacardBase}.hepmc\n")


    def fill_decay(self):
        #if self.procinfo.get("decay"):
            #self.add_decay()
        return

    def fill_key4hepScript(self):
        key4hepRun = ""
        key4hepRun += self.executable + " read " + self.GeneratorDatacardName + "\n"
        key4hepRun += self.executable + " run " + self.GeneratorDatacardBase + ".run\n"

        if self.procinfo.get_output_format() == "edm4hep":
            key4hepRun += f"convertHepMC2EDM4HEP -i hepmc2 -o edm4hep {self.GeneratorDatacardBase}.hepmc {self.GeneratorDatacardBase}.edm4hep\n"

        self.add2Key4hepScript(key4hepRun)

    def getGeneratorCommand(self,key,value):
        return f"{key} {value}"

    def getParameterLabel(self, param):
        parameterDict = { 'GFermi' : '/Herwig/Model:EW/FermiConstant',
                          'alphaEM' : '/Herwig/Model:EW/AlphaEM',
                          'sin2theta' : '/Herwig/Model:EW/Sin2ThetaW',
                          'alphaSMZ' : '/Herwig/Model:QCD/AlphaS'}
        # alphas could be SigmaProcess:alphaSvalue
        if param not in parameterDict.keys():
            print(f"Warning::Herwig: parameter {param} has no translation in Herwig Parameter Dictionary")
            return ""
        return parameterDict[param]

    def setSelectorsDict(self):
        # set up the correspondance between the yamlInput and the Herwig convention
        self.selectorsDict['pt']       = "KT"
        self.selectorsDict['et']       = "KT"
        self.selectorsDict['eta']      = "Eta"
        self.selectorsDict['theta']    = "Eta"
        self.selectorsDict['rapidity'] = "Rapidity"
        self.selectorsDict['mass']     = "M"

    def add1ParticleSelector2Card(self, sel, name):
        # theta is converted to eta
        Min, Max = sel.get_MinMax("eta" if sel.get_unit() in ("rad", "deg") else "")
        unit = "*GeV" if name == "KT" else ""
        for pdg in sel.get_Flavours():
            if str(pdg) not in self.procinfo.get_finalstate_pdgString().split():
                continue
            cut, variables = self.pdg_to_herwigCut(pdg)
            if name not in variables:
                print(f"WARNING: Herwig has no {name} cut for pdg {pdg}, ignoring the selector")
                continue
            self.insertCut("OneCuts", cut)
            self.addOption2GeneratorDatacard(f"set /Herwig/Cuts/{cut}:Min{name}", f"{Min}{unit}")
            self.addOption2GeneratorDatacard(f"set /Herwig/Cuts/{cut}:Max{name}", f"{Max}{unit}")

    def add2ParticleSelector2Card(self, sel, name):
        Min, Max = sel.get_MinMax()
        flavs = sel.get_Flavours()
        # either a single pair [f1, f2] or a list of pairs [[f1, f2], ...]
        pairs = [flavs] if len(flavs) == 2 and not isinstance(flavs[0], (list, tuple)) else flavs
        for f1, f2 in pairs:
            finalState = self.procinfo.get_finalstate_pdgString().split()
            if str(f1) not in finalState or str(f2) not in finalState:
                continue
            # Herwig has an invariant mass cut for lepton pairs only
            if name != "M" or not all(11 <= abs(f) <= 16 for f in (f1, f2)):
                print(f"WARNING: Herwig has no {name} cut for the pair {f1} {f2}, ignoring the selector")
                continue
            self.insertCut("MultiCuts", "MassCut")
            self.addOption2GeneratorDatacard("set /Herwig/Cuts/MassCut:MinM", f"{Min}*GeV")
            # a limit at sqrts would reject events without ISR by rounding
            if Max < self.procinfo.get("sqrts"):
                self.addOption2GeneratorDatacard("set /Herwig/Cuts/MassCut:MaxM", f"{Max}*GeV")

    def insertCut(self, container, cut):
        # snippets/EECollider.in removes all cuts
        line = f"insert /Herwig/Cuts/Cuts:{container} 0 /Herwig/Cuts/{cut}\n"
        if line not in self.getGeneratorDatacard():
            self.add2GeneratorDatacard(line)

    def getParameterOperator(self, name):
        return f"set {name}"

    def getParticlePropertyUnit(self):
        return "*GeV"

    def getParticleProperty(self, d):
        name = None
        if d == "mass":
            name = "NominalMass"
        if d == "width":
            name = "Width"
        return name

    def getParticleOperator(self, pdg, prop):
        pdgString = self.pdg_to_herwig(abs(int(pdg)))
        return f"set /Herwig/Particles/{pdgString}:{prop}"

    def getModelName(self):
        # not needed for Herwig
        pass

    def pdg_to_herwig(self, pdg, signed=True):
        apdg = abs(pdg)
        if type(pdg) is int:
            particle_mapping = {1: "d", 2: "u", 3: "s", 4: "c", 5: "b", 6: "t",
                                11: "e", 13: "mu", 15: "tau",
                                12: "nu_e", 14: "nu_mu", 16: "nu_tau",
                                21: "g",
                                22: "gamma", 23: "Z0", 24: "W",
                                25: "h0"}
            particle = particle_mapping.get(apdg,"ERROR")
            if not signed:
                return particle
            # continue if we need more
            if particle != "ERROR":
                if apdg <= 6:
                    if pdg > 0:
                        return f"{particle}"
                    else:
                        return f"{particle}bar"
                elif apdg == 11 or apdg == 13 or apdg == 15:
                    if pdg > 0:
                        return f"{particle}-"
                    else:
                        return f"{particle}+"
                elif apdg == 12 or apdg == 14 or apdg == 16:
                    if pdg > 0:
                        return f"{particle}"
                    else:
                        return f"{particle}bar"
                elif apdg == 22 or apdg == 23 or apdg == 25:
                        return f"{particle}"
                elif apdg == 24:
                    if pdg > 0:
                        return f"{particle}+"
                    else:
                        return f"{particle}-"
            else:
                return f"Cant find Herwig id for pdg {pdg}"

    def pdg_to_herwigCut(self, pdg):
        # cut object in Herwig's defaults/Cuts.in and the variables it can cut on
        apdg = abs(int(pdg))
        if apdg in (11, 13, 15):
            return "ChargedLeptonKtCut", ("KT", "Eta")
        if apdg in (12, 14, 16):
            return "LeptonKtCut", ("KT", "Eta")
        cuts = {6: "TopKtCut", 23: "ZBosonKtCut", 24: "WBosonKtCut", 25: "HiggsBosonKtCut"}
        if apdg in cuts:
            return cuts[apdg], ("KT", "Rapidity")
        return None, ()
