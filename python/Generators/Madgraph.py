import math
from .GeneratorBase import GeneratorBase
from Particles import Particle as part


class Madgraph(GeneratorBase):
    """Madgraph class"""

    def __init__(self, procinfo):
        super().__init__(procinfo, "Madgraph", "dat")

        self.version = "x.y.z"

        self.add_header()
        self.executable = "mg5_aMC"

        self.NbEventsSurplusFactor = 1.002
        self.maxEventsPerRun    = 1000000

        self.setOptionalFileNameAndExtension(f"pythia{self.GeneratorDatacardBase}","cmnd")
        self.fill_PythiaCMND()

    def setSelectorsDict(self):
        # set up the correspondance between the yamlInput and the Sherpa convention
        self.selectorsDict['pt']    = "pt"
        self.selectorsDict['energy']= "e"
        self.selectorsDict['rapidity'] = "eta"
        self.selectorsDict['eta']   = "eta"
        self.selectorsDict['theta'] = "eta"

        self.selectorsDict['mass']     = "mxx"
        self.selectorsDict['angle']     = "Angle"
        self.selectorsDict['deltarapidity'] = "DeltaY"
        self.selectorsDict['deltaphi']      = "DeltaPhi"
        self.selectorsDict['deltar']        = "DeltaR"

    def setModelParameters(self):
        # no alphaS and MZ, these are default
        self.addModelParameter('GFermi')
        # the model loop_qcd_qed_sm_Gmu-full is the G_mu scheme: alphaQED is derived from GF, MW, MZ
        self.addModelParticleProperty(pdg_code=24, property_type='mass')
        self.addModelParticleProperty(pdg_code=23, property_type='width')
        self.addModelParticleProperty(pdg_code=24, property_type='width')

    def execute(self):
        # prepare the datacard
        self.fill_datacard()
        # prepare the key4hep script
        self.fill_key4hepScript()

    def fill_datacard(self):
        self.addOption2GeneratorDatacard("import model",self.getModel())
        # particles
        self.mg_particles = list(
            map(self.pdg_to_madgraph, self.procinfo.get_particlesOfProcessList())
        )
        self.proc = ""
        for i in range(len(self.mg_particles)):
            self.proc += f"{self.mg_particles[i]} "
            if i == 1:
                self.proc += "> "
        if self.procinfo.get("decay"):
            self.add_decay()
        self.addOption2GeneratorDatacard("generate", self.proc)
        # self.addOption2GeneratorDatacard("output", self.outdir+f"/{self.procinfo.get('procname')}")
        self.addOption2GeneratorDatacard("output", "Output")
        # MadGraph caps a run at 1M events: above that, split into equal runs with multi_run,
        # which repeats the run card (nevents is per run) and merges the LHE files.
        # Only the first run uses iseed, MadGraph seeds the following ones itself.
        nevents = int(self.procinfo.settings.get_nevents()*self.NbEventsSurplusFactor)
        if nevents <= self.maxEventsPerRun:
            self.addOption2GeneratorDatacard("launch", None)
        else:
            nruns = math.ceil(nevents/self.maxEventsPerRun)
            nevents = math.ceil(nevents/nruns)
            self.addOption2GeneratorDatacard("launch", "-i")
            self.addOption2GeneratorDatacard("multi_run",nruns)
        # the run_card parameters
        self.addOption2GeneratorDatacard("set iseed", self.procinfo.get_rndmSeed())
        self.addOption2GeneratorDatacard("set EBEAM", self.procinfo.get("sqrts") / 2.0)

        # now add the particles checking for overlap with ProcDB
        self.prepareParameters()
        self.write_CKM()

        # now add the particles checking for overlap with ProcDB
        self.prepareParticles()
        # temporary fix: increase LHE event size (events per run)
        self.addOption2GeneratorDatacard("set nevents", nevents)
        if self.procinfo.get("isrmode"):
            if self.procinfo.get("beamstrahlung") is not None:
                # if self.gen_settings is None:
                #   print("Please set the beamstrahlung parameter as Madgraph:beamstrahlung:---\n\
                #       Options are: cepc240ll, clic3000ll, fcce240ll, fcce365ll, and ilc500ll.\n\
                #       See arxiv 2108.10261 for more details.")
                #   raise(ValueError)
                # else:
                self.addOption2GeneratorDatacard("set pdlabel", self.get_BeamstrahlungPDLABEL())
            else:
                self.addOption2GeneratorDatacard("set pdlabel", "isronlyll")
            self.addOption2GeneratorDatacard("set lpp1", "3")
            self.addOption2GeneratorDatacard("set lpp2", "-3")
        if any(item != 0. for item in self.procinfo.get_PolarisationFraction()):
            self.addOption2GeneratorDatacard("set polbeam1", 100.*self.procinfo.get_PolarisationDensity()[0]*self.procinfo.get_PolarisationFraction()[0])
            self.addOption2GeneratorDatacard("set polbeam2", 100.*self.procinfo.get_PolarisationDensity()[1]*self.procinfo.get_PolarisationFraction()[1])

        for key in self.procDB.getDict():
            self.addOption2GeneratorDatacard(key, self.procDB.getDict()[key])
        # if self.procinfo.settings.get_block("selectors"):
        self.writeAllSelectors()
        # else:
        #     self.add_default_Selectors()
        # now the structure is filled, transfer it to the baseclass

    def write_CKM(self):
        # the model has the expansion to O(lambda^3), i.e. |Vud| = 1-lambda^2/2
        ckm = self.getCKM()
        if ckm is None:
            return
        if self.getModel() != self.getModelName("sm"):
            print(f"WARNING: Madgraph model {self.getModel()}: the CKM matrix of the input file is not applied")
            return
        rho, eta = ckm.get_rho_eta()
        for name, value in (("lamWS", ckm.wolfLambda), ("AWS", ckm.wolfA), ("rhoWS", rho), ("etaWS", eta)):
            self.addOption2GeneratorDatacard(f"set {name}", value)

    def get_BeamstrahlungPDLABEL(self):
        ecm = self.procinfo.sqrts
        accel = self.procinfo.beamstrahlung.lower()
        # accelerator type is more important than the energy to first order
        if accel == "cepc" or accel == "fcc":
            #
            if ecm < 300:
                 return f"{accel}240ll"
            else:
                 return f"fcc365ll"

        elif accel == "ilc":
            # only one option implemented
            return f"{accel}500ll"

        elif accel == "clic":
            # only one option implemented
            return f"{accel}3000ll"
        else:
            print(
                f"No Beamstrahlung setting available for MADGRAPH at this energy {ecm}"
            )
            print("Using ILC at 500GeV")
            return "ilc500ll"

    def add_decay(self):
        # Simple check first that parents are
        # in the main process
        decay_opt = self.procinfo.get("decay")
        decays = " "
        for key in decay_opt:
            if str(key) not in self.procinfo.get_finalstate_pdgString():
                print(
                    "Particle {0} not found in main process. Decay not allowed".format(
                        key
                    )
                )
            parent = part.name_from_pdg(key)
            decays += f", {parent} > "
            for child in decay_opt[key]:
                decays += f"{part.name_from_pdg(child)} "
        self.proc += decays

    def writeAllSelectors(self):
        # "set pt_min_pdg {..}" replaces the complete dictionary in MadGraph:
        # collect the cuts of all flavours first, then write each dictionary once
        self.pdgCuts = {}
        super().writeAllSelectors()
        for name, cuts in self.pdgCuts.items():
            values = ", ".join(f"{flav}: {value}" for flav, value in cuts.items())
            self.add2GeneratorDatacard(f"set {name} {{{values}}}\n")

    def add2ParticleSelector2Card(self, sel, name):
        Min, Max = sel.get_MinMax()
        for f1, f2 in self.getSelectorPairs(sel):
            # MadGraph has a minimum invariant mass per flavour and nothing else
            if name != "mxx" or f1 != -f2:
                print(f"WARNING: Madgraph has no {name} cut for the pair {f1} {f2}, ignoring the selector")
                continue
            self.add_pdg_cut(f"{name}_min_pdg", f1, Min)
            # only opposite sign pairs, as requested
            self.add_pdg_cut("mxx_only_part_antipart", "default", True)
            if float(Max) < self.procinfo.get("sqrts"):
                print(f"WARNING: Madgraph has no maximum {name} cut, ignoring {Max} for the pair {f1} {f2}")

    def add1ParticleSelector2Card(self, sel, name):
        # if the unit is deg or rad, we need to change it:
        unit = ""
        if sel.get_unit() == "rad" or sel.get_unit() == "deg":
            unit = "eta"
        Min, Max = sel.get_MinMax(unit)
        for f in sel.get_Flavours():
            self.add_pdg_cut(f"{name}_min_pdg", f, Min)
            self.add_pdg_cut(f"{name}_max_pdg", f, Max)

    def add_pdg_cut(self, name, flav, value):
        # the cuts apply to particles and antiparticles, MadGraph wants the positive pdg
        flav = flav if flav == "default" else abs(flav)
        self.pdgCuts.setdefault(name, {}).setdefault(flav, value)

    def write_file(self):
        self.fill_run()
        self.write_GeneratorDatacard(self.run)

    def fill_key4hepScript(self):
        key4hepRun = ""
        key4hepRun += self.executable + " " + self.GeneratorDatacardName + "\n"
        # now the running part temporarily on LHE
        key4hepRun += "gunzip Output/Events/run_01/unweighted_events.lhe.gz\n"
        key4hepRun += (
            f"ln -sf Output/Events/run_01/unweighted_events.lhe unweighted_events.lhe\n"
        )
        outformat = self.procinfo.get_output_format()
        # adding the Pythia step a posteriori if hepmc3 or edm4hep are requested:
        if  outformat == "hepmc3" or outformat == "edm4hep":
            key4hepRun += f"pythiaLHERunner -f {self.getOptionalFileName()} -l unweighted_events.lhe -o {self.GeneratorDatacardBase}.hepmc\n"
            # convert if the highest is requested
            if self.procinfo.get_output_format() == "edm4hep":
                key4hepRun += f"convertHepMC2EDM4HEP -i hepmc3 -o edm4hep {self.GeneratorDatacardBase}.hepmc {self.GeneratorDatacardBase}.edm4hep\n"

        self.add2Key4hepScript(key4hepRun)

    def fill_PythiaCMND(self):
        # append the analysis to the content
        # for the errors allow 1 permil failures
        allowedErrors = int(self.procinfo.settings.get_nevents()*0.001)
        content  = f"Main:timesAllowErrors = {allowedErrors}\n"
        content += "Check:epTolErr = 0.01\n"
        content += "Main:WriteHepMC = on\n"
        content += "Beams:frameType = 4\n"
        content += "Main:numberOfEvents = {0}\n".format(self.procinfo.settings.get_nevents())
        # Pythia showers the LHE events with its defaults, i.e. QED ISR from the beams and QED FSR
        # from leptons and quarks: follow the ISR/FSR settings, as for the other generators.
        # The QCD shower and hadronisation stay on (quark final states, top decays).
        if self.procinfo.get("isrmode"):
            content += "PartonLevel:ISR = on\n"
            content += "PDF:lepton = on\n"
        else:
            content += "PartonLevel:ISR = off\n"
            content += "PDF:lepton = off\n"
        if not self.procinfo.get("fsrmode"):
            content += "TimeShower:QEDshowerByL = off\n"
            content += "TimeShower:QEDshowerByQ = off\n"
        # W decays
        for key, value in self.getPythiaCKM().items():
            content += f"{key} = {value}\n"
        self.add2OptionalFile(content)

    def getModelName(self, model):
        # sm or loop_qcd_qed_sm alphaQED, or loop_qcd_qed_sm_Gmu Gmu,MZ,MW
        # modelDict = { 'sm' : 'sm-full'}
        modelDict = { 'sm' : 'loop_qcd_qed_sm_Gmu-full'}
        if model.lower() not in modelDict.keys():
            print(f"Warning::Madgraph: model {model} has no translation in Madgraph Model Dictionary, using {model}")
            return model
        return modelDict[model.lower()]

    def pdg_to_madgraph(self, particle):
        return particle.get("name")

    def getParameterLabel(self, param):
        parameterDict = { 'GFermi' : 'GF', 'alphaSMZ' : 'aS', 'alphaEMM1' : 'aEWM1' , 'alphaEMLOM1' : 'aEWM1'}
        # alphas could be SigmaProcess:alphaSvalue
        if param not in parameterDict.keys():
            print(f"Warning::Madgraph: parameter {param} has no translation in Madgraph Parameter Dictionary")
            return ""
        return parameterDict[param]

    def getParameterOperator(self, name):
        return f"set {name}"

    def getGeneratorCommand(self,key,value):
        return f"{key} {value}"

    def getParticlePropertyUnit(self):
        # not used
        pass

    def getParticleProperty(self, d):
        if d == "mass":
            return "M"
        if d == "width":
            return "W"
        return None

    def getParticleOperator(self, pdg, prop):
        particleName = part.name_from_pdg(int(pdg)).replace("+", "").replace("-", "")
        return f"set {prop}{particleName}"

    def add_header(self):
        self.add2GeneratorDatacard("""#************************************************************
#*                        MadGraph 5                        *
#*                                                          *
#*                *                       *                 *
#*                  *        * *        *                   *
#*                    * * * * 5 * * * *                     *
#*                  *        * *        *                   *
#*                *                       *                 *
#*                                                          *
#*                                                          *
#*    The MadGraph Development Team - Please visit us at    *
#*    https://server06.fynu.ucl.ac.be/projects/madgraph     *
#*                                                          *
#************************************************************
#*                                                          *
#*               Command File for MadGraph 5                *
#*                                                          *
#*     run as ./bin/mg5_aMC  filename                       *
#*                                                          *
#************************************************************"\n""")
