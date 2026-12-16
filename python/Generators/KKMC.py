import os, sys
from .GeneratorBase import GeneratorBase
import Parameters as ParameterModule
from Parameters import Parameter as ParameterClass

class KKMC(GeneratorBase):
    """KKMC class"""

    def __init__(self, procinfo):
        super().__init__(procinfo, "KKMC", "dat")

        self.version = "x.y.z"
        self.executable = "KKMC-fcc.exe"

        self.add2GeneratorDatacard(self.readTemplateFile())

    def supportedEWSchemes(self):
        # with KeyELW=0 the Born is fixed by alfinv and sin2thetaW: any alpha can be used
        return ("Gmu", "alpha0", "alphaMZ")

    def setModelParameters(self):
        # there are some parameters we cannot set
        self.removeModelParticleProperty(pdg_code=6, property_type='width')
        self.removeModelParticleProperty(pdg_code=25, property_type='mass')
        self.removeModelParticleProperty(pdg_code=25, property_type='width')
        # parameters to be set
        self.addModelParameter('GFermi')
        # KKMC has a single coupling input (alfinv, xpar(30)) used in the Born.
        # Without DIZET (KeyELW=0) it takes the alpha of the requested EW scheme, otherwise
        # sigma differs from the other generators, e.g. by (137.036/132.185)^2 ~ 7.5% for G_mu,
        # see https://github.com/key4hep/k4GeneratorsConfig/issues/87
        # With DIZET (KeyELW=1) alfinv is the Thomson-limit input to the EW library.
        if self.procinfo.settings.get_ew_mode() == 0:
            self.addAlphaEMParameter()
        else:
            self.addModelParameter('alphaEMM1')
        self.addModelParameter('sin2thetaLO')
        # need to ensure MZ, Mtop are set:
        self.addModelParticleProperty(pdg_code=23, property_type='mass')
        self.addModelParticleProperty(pdg_code=23, property_type='width')
        self.addModelParticleProperty(pdg_code=6,  property_type='mass')

    def execute(self):
        # prepare the datacard
        self.fill_datacard()
        # prepare the key4hep script
        self.fill_key4hepScript()

    def fill_datacard(self):
        if (
            abs(self.procinfo.get_beam_flavour(1)) != 11
            or abs(self.procinfo.get_beam_flavour(1)) != 11
        ):
            print(
                f"KKMC not implemented for initial state {self.KKMC_beam1} {self.KKMC_beam2}"
            )
            return

        finalstate = self.procinfo.get_finalstate_pdgList()
        if len(finalstate) != 2:
            print("WARNING: KKMC is only for e+e- -> f fbar")
            sys.exit()
        if abs(int(finalstate[0])) != abs(int(finalstate[1])) or abs(int(finalstate[0])) > 16 or (abs(int(finalstate[0])) > 5 and abs(int(finalstate[0])) < 11):
            print(f"WARNING: Final states {finalstate} not allowed in KKMC")
            sys.exit()
        self.finalstate = self.pdg_to_KKMC(finalstate[0])
        self.replaceOptionInGeneratorDatacard("_seed", self.procinfo.get_rndmSeed())
        self.replaceOptionInGeneratorDatacard("_energy", self.procinfo.get("sqrts"))
        self.replaceOptionInGeneratorDatacard("_besdelta", 0)
        # TODO add bes
        self.replaceOptionInGeneratorDatacard("_besmode", 0)
        self.replaceOptionInGeneratorDatacard("_ewmode", self.procinfo.settings.get_ew_mode())
        self.replaceOptionInGeneratorDatacard("_isrmode", self.procinfo.get("isrmode"))
        self.replaceOptionInGeneratorDatacard("_fsrmode", self.procinfo.settings.get("fsrmode", 0))
        self.replaceOptionInGeneratorDatacard("_FINALSTATES", f"  {self.finalstate}              1")

        # output format only hepm2 or hepmc3, the actual version is detected by the linked library, so strip the number
        if self.procinfo.get("eventmode") == "unweighted":
            self.replaceOptionInGeneratorDatacard("_wgtmode", "0")
        else:
            self.replaceOptionInGeneratorDatacard("_wgtmode", "1")

        # now take care of the EW parameters
        for param in self.getModelParameterList():
            # make sure that the parameters are in the global scope:
            if param in ParameterModule.ParametersList:
                globalParam = ParameterClass.get_info(param)
                key         = self.getParameterLabel(param)
                self.replaceOptionInGeneratorDatacard(key, globalParam.value)
            else:
                raise RuntimeError(f"ERROR:{self.name}: {param} not found in global parameter list")
        # now take care of the particles
        self.prepareParticles(add2Datacard=False)

    def add_decay(self):
        print("DECAY specified, cannot be implmented in KKMC")

    def fill_key4hepScript(self):
        key4hepRun = ""
        key4hepRun += "KKMCee -c  {0} --nevts {2} -o {1}.hepmc\n".format(
            self.GeneratorDatacardName,
            self.GeneratorDatacardBase,
            self.procinfo.settings.get_nevents(),
        )
        outformat = self.procinfo.get_output_format()
        if outformat == "edm4hep":
            key4hepRun += f"convertHepMC2EDM4HEP -i hepmc3 -o edm4hep {self.GeneratorDatacardBase}.hepmc {self.GeneratorDatacardBase}.edm4hep\n"
        elif outformat == "lhe":
            print("KKMC cannot provide LHE files, hepmc3 files will be produced")

        self.add2Key4hepScript(key4hepRun)

    def getParameterLabel(self, param):
        parameterDict = { 'GFermi' : '_GFermi', 'alphaSMZ' : '_alphaSMZ', 'alphaEMM1': '_alphaEMM1', 'alphaEMLOM1': '_alphaEMM1', 'alphaEMMZM1': '_alphaEMM1', 'sin2thetaLO': '_sin2thetaW'}
        # alphas could be SigmaProcess:alphaSvalue
        if param not in parameterDict.keys():
            print(f"Warning::KKMC: parameter {param} has no translation in KKMC Parameter Dictionary")
            return ""
        return parameterDict[param]

    def getParticlePropertyUnit(self):
        # not used
        pass

    def getParticleProperty(self, d):
        name = None
        if d == "mass":
            name = "MASS"
        if d == "width":
            name = "WIDTH"
        return name

    def getParticleOperator(self, pdg, prop):
        if prop == "MASS":
            return f"_mass{pdg}"
        elif prop == "WIDTH":
            return f"_width{pdg}"

    def pdg_to_KKMC(self, pdg):
        apdg = abs(400 + int(pdg))
        return f"{apdg}"

    def add1ParticleSelector2Card(self, sel, name):
        # not used by KKMC
        pass

    def add2ParticleSelector2Card(self, sel, name):
        # not used by KKMC
        pass

    def getGeneratorCommand(self, key, value):
        # not used by KKMC
        pass

    def getModelName(self):
        # not used by KKMC
        pass

    def getParameterOperator(self, name):
        # not used by KKMC
        pass

    def setSelectorsDict(self):
        # not used by KKMC
        pass
