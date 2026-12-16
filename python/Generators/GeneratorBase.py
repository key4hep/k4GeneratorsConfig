from abc import ABC,abstractmethod
import sys
import importlib
import os, stat
import math
import ReleaseSpecs
import Parameters as ParameterModule
from Parameters import Parameter as ParameterClass
from Particles import Particle as ParticleClass
from Selectors import SelectorKeys

class GeneratorBase(ABC):
    """GeneratorBase class"""

    def __init__(self, procinfo, name, inputFileExtension):

        # general settings of the class
        self.procinfo = procinfo
        self.name = name
        self.procDBName = f"{name}ProcDB"
        self.inputFileExtension    = inputFileExtension

        # basic checks
        self.canDoBeamstrahlung(["Madgraph", "Whizard"])
        self.canDoPolarisation(["Sherpa", "Madgraph", "Whizard"])

        # set the Selectors Dictionary
        self.selectorsDict = dict()
        self.setSelectorsDict()
        self.validateSelectorsDict()

        # derive the LO EW parameters consistently and check the requested EW scheme
        self.checkModelParameters()
        self.checkEWScheme()

        # set the default model parameters:
        self.setDefaultModelParameters()
        # set the Generator specific parameters
        self.setModelParameters()

        # define OutDir as generator name + process name, we assume that we are in the working directory
        self.outdir = (
            f"{self.name}/{self.procinfo.get('procname')}"
        )

        # configure the filenames
        self.GeneratorDatacardBase = f"{self.procinfo.get('procname')}"
        self.key4hepScript = f"{self.outdir}/Run_{self.procinfo.get('procname')}"

        # add ISR and BST if requested
        if self.procinfo.get("isrmode"):
            self.GeneratorDatacardBase += "_ISR"
            self.key4hepScript += "_ISR"

            if self.procinfo.get("beamstrahlung") is not None:
                self.GeneratorDatacardBase += (
                    "_BST" + self.procinfo.beamstrahlung.lower()
                )
                self.key4hepScript += "_BST" + self.procinfo.beamstrahlung.lower()

        # take care of the extensions of the filenames
        self.GeneratorDatacardName = (
            self.GeneratorDatacardBase + "." + self.inputFileExtension
        )
        self.key4hepScript += ".sh"

        # composition of file+directory
        self.GeneratorDatacard = f"{self.outdir}/{self.GeneratorDatacardName}"

        # four types of global variables for the file content
        self.__datacardContent = ""
        self.__key4hepContent  = ""
        self.__analysisContent = ""
        self.__optfileContent  = ""

        # optional file configuration
        self.__optionalFileExtension = ""
        self.__optionalFileName      = ""
        self.__optionalFile          = ""
        self.__optionalFileUsed      = False

        # the KEY4HEP environment setup is independent of the generator, so we can prepare it at the initialization stage:
        self.prepareKey4hepScript()

        # the analysis depends only on the process, not on the generator, so we can prepare it at the initialization stage:
        self.prepareAnalysisContent()

        # the generator settings are stored in a public member:
        self.gen_settings = self.procinfo.settings.get_block(self.name.lower())
        if self.gen_settings is not None:
            self.gen_settings = {k.lower(): v for k, v in self.gen_settings.items()}

        # the generator ProcDB settings are stored in a public member:
        try:
            generatorProcDB      = importlib.import_module(f"Generators.{self.procDBName}")
            # get the ClassObject
            generatorProcDBClass = getattr(generatorProcDB,self.procDBName)
            # execute the object
            self.procDB          = generatorProcDBClass(self.procinfo)
        except ModuleNotFoundError:
            #print(f"{self.procDBName} python module not found for {self.procinfo.get('_proclabel')}, no standard settings available")
            # load the baseclass in this case to ensure execution
            baseClass = "ProcDBBase"
            generatorProcDB      = importlib.import_module(f"Generators.{baseClass}")
            # get the ClassObject
            generatorProcDBClass = getattr(generatorProcDB,baseClass)
            # execute the object
            self.procDB          = generatorProcDBClass(self.procinfo)
        except AttributeError:
            print(f"{self.procDBName} class could not be loaded with getattr for {self.procinfo.get('_proclabel')} or class initialization did not work")
        except:
            # all that remains is an excption from the execution of the modules
            print(f"Execution of {self.procDBName} for {self.procinfo.get('_proclabel')} resulted in an exception")
            print("Datacard files and execution scripts not written for this generator")
            raise

        self.procDBparameters  = dict()
        self.procDBparticles  = dict()
        if self.procinfo.settings.get("usedefaults", True):
            self.procDB.execute()
            self.procDBparameters  = self.procDB.getDictParameters()
            self.procDBparticles   = self.procDB.getDictParticles()

    def canDoBeamstrahlung(self, list):
        if self.procinfo.get("beamstrahlung") is not None:
            if self.name not in list:
                print(f"WARNING: Generator {self.name} not available for Beamstrahlung")
                sys.exit()

    def canDoPolarisation(self, list):
        # Check Polarisation
        polFraction = self.procinfo.get_PolarisationFraction();
        if any(item != 0. for item in polFraction):
            if self.name not in list:
                print(f"WARNING: Generator {self.name} not available for Polarisation")
                sys.exit()

    def getModel(self):
        theModel = ""
        try:
            theModel = self.getModelName(self.gen_settings['model'])
        except:
            theModel = self.getModelName(self.procinfo.get('model'))
        return theModel

    @abstractmethod
    def setSelectorsDict(self):
        pass

    def validateSelectorsDict(self):
        # get the allowed keys
        keylistNominal = SelectorKeys().get_ParticleKeys()
        # check that every Generator key is in the predefined list
        for key in self.selectorsDict:
            if key not in keylistNominal:
                raise ValueError(f"{self.name} {key} not found in SelectorKeys list")

    def writeAllSelectors(self):
        selectors = getattr(self.procinfo.settings, "selectors")
        try:
            procselectors = getattr(self.procinfo.settings, "procselectors")
            for proc, sel in procselectors.items():
                if proc != self.procinfo.get("procname"):
                    continue
                for key, value in sel.items():
                    if value.process == self.procinfo.get("procname"):
                        self.writeSelector(value)
        except Exception as e:
            print(f"Failed to pass process specific cuts in {self.name}")
            print(e)
            pass
        for key, value in selectors.items():
            self.writeSelector(value)

    def writeSelector(self, select):
        # get the native key for the selector
        try:
            key = self.selectorsDict[select.name.lower()]
        except:
            print(f"{select.name} cannot be translated into a {self.name} selector")
            print(f"Ignoring the selector")
            return

        # add the selector implementation
        if select.NParticle == 1:
            self.add1ParticleSelector2Card(select, key)
        elif select.NParticle == 2:
            self.add2ParticleSelector2Card(select, key)
        else:
            print(f"{key} is a {select.NParticle} Particle selector, not implemented in {self.name}")

    def getSelectorPairs(self, sel):
        """Flavour pairs of a two particle selector with both particles in the final state.
        The yaml input is either a single pair [f1, f2] or a list of pairs [[f1, f2], ...]"""
        flavs = sel.get_Flavours()
        pairs = flavs if isinstance(flavs[0], (list, tuple)) else [flavs]
        finalState = self.procinfo.get_finalstate_pdgList()
        return [(f1, f2) for f1, f2 in pairs if str(f1) in finalState and str(f2) in finalState]

    @abstractmethod
    def add1ParticleSelector2Card(self, sel, name):
        pass

    @abstractmethod
    def add2ParticleSelector2Card(self, sel, name):
        pass

    @abstractmethod
    def getModelName(self):
        pass

    def setDefaultModelParameters(self):
        self.ModelInputParams = []
        self.addModelParameter('alphaSMZ')
        self.addModelParticleProperty(pdg_code=23, property_type='mass')
        self.addModelParticleProperty(pdg_code=6, property_type='mass')
        self.addModelParticleProperty(pdg_code=6, property_type='width')
        self.addModelParticleProperty(pdg_code=25, property_type='mass')
        self.addModelParticleProperty(pdg_code=25, property_type='width')

    @abstractmethod
    def setModelParameters(self):
        pass

    # inverse alphaEM parameter carrying the coupling of each EW input scheme
    EWSchemeAlphaParameter = {'Gmu': 'alphaEMLOM1', 'alpha0': 'alphaEMM1', 'alphaMZ': 'alphaEMMZM1'}

    def supportedEWSchemes(self):
        """EW input schemes the generator reproduces with the common inputs.
        Override in the generator; None means the generator has a fixed internal EW treatment
        (e.g. Pythia, Babayaga) and the EWScheme setting cannot be applied."""
        return ("Gmu",)

    def getEWScheme(self):
        return self.procinfo.settings.get_ew_scheme()

    def checkEWScheme(self):
        scheme    = self.getEWScheme()
        supported = self.supportedEWSchemes()
        if supported is None:
            if self.procinfo.settings.is_ew_scheme_set():
                print(f"WARNING: {self.name} uses its internal EW treatment, EWScheme {scheme} is not applied")
            return
        if scheme not in supported:
            raise RuntimeError(f"ERROR:{self.name}: EWScheme {scheme} not available, supported: {', '.join(supported)}")

    def addAlphaEMParameter(self):
        # add the alphaEM input of the requested scheme to the model parameters
        self.addModelParameter(self.EWSchemeAlphaParameter[self.getEWScheme()])

    def getCKM(self):
        """The common CKM matrix, None for processes which do not depend on it: pairs of fermions (except top)
        or photons. Everything else has W bosons, in the hard process or in the decays."""
        finalState = [abs(int(pdg)) for pdg in self.procinfo.get_finalstate_pdgList()]
        ckm = self.procinfo.settings.get_CKM()
        if len(finalState) == 2 and all(pdg in (1, 2, 3, 4, 5, 11, 12, 13, 14, 15, 16, 22) for pdg in finalState):
            return None
        return ckm

    def getPythiaCKM(self):
        """Pythia commands for the CKM matrix, also used for the decays of the Madgraph events.
        Values outside of the narrow range Pythia allows are rejected without force"""
        ckm = self.getCKM()
        if ckm is None:
            return {}
        return {f"StandardModel:{name} force": value for name, value in ckm.get_magnitudes().items()}

    def checkModelParameters(self):
        """Derive the LO EW parameters from GF, MW, MZ so that all generators see a consistent set.
        MW and MZ are taken from the particles, i.e. including ParticleData overrides of the input file.
        A value which was set differently before (e.g. by a ParameterSet) is reported and replaced."""
        Gf = ParameterClass.get_info("GFermi").value
        mW = ParticleClass.get_info(24).mass
        mZ = ParticleClass.get_info(23).mass
        # tree-level relations
        sin2thetaLO = 1.- mW**2 / mZ**2
        alphaEMLO   = math.sqrt(2.)/math.pi*Gf*mW**2*sin2thetaLO
        e2          = 4. *math.pi * alphaEMLO
        g1sq        = e2/(1.-sin2thetaLO)
        g2sq        = e2/sin2thetaLO
        vev         = 2.* mZ/math.sqrt(g1sq+g2sq)
        derived = { 'sin2thetaLO' : sin2thetaLO,
                    'alphaEMLO'   : alphaEMLO,
                    'alphaEMLOM1' : 1./alphaEMLO,
                    'VEV'         : vev }
        for name, value in derived.items():
            current = ParameterClass.get_info(name).value
            if not self.isCompatible(current, value):
                print(f"WARNING: {name} not compatible with GF, MW, MZ, replaced")
                print(f" Input: {current} Derived: {value}")
            ParameterClass.set_info(name, value)

    def isCompatible(self, target, prediction):
        # maximum relative deviation
        RelDiffThreshold = 0.001
        if self.procinfo.settings.get("EWParamDevThreshold".lower()) is not None:
            RelDiffThreshold = self.procinfo.settings.get("EWParamDevThreshold".lower())
        # do the safe math
        relDelta = 1.
        # if the target is zero, then take the absolute deviation, if not the relative deviation
        if target > 0.:
            relDelta = abs(target - prediction ) / target
        else:
            relDelta = abs(target - prediction )
        # return compatibility or not
        if relDelta > RelDiffThreshold:
            return False
        return True

    def addModelParameter(self, item):
        if not self.hasModelParameter(item):
            self.ModelInputParams.append({'type' : 'Parameter', 'name' : item})

    def removeModelParameter(self, item):
        if self.hasModelParameter(item):
            self.ModelInputParams.remove({'type' : 'Parameter', 'name' : item})

    def hasModelParameter(self, item):
        if item in self.getModelParameterList():
            return True
        return False

    def getModelParameterList(self):
        paramList = []
        for item in self.ModelInputParams:
            if item['type'] == 'Parameter':
                paramList.append(item['name'])
        return paramList

    def addModelParticleProperty(self, pdg_code, property_type):
        if not self.hasModelParticleProperty(pdg_code, property_type):
            self.ModelInputParams.append({'type' : 'Particle', 'pdg' : pdg_code, 'prop' : property_type})

    def removeModelParticleProperty(self, pdg_code, property_type):
        if self.hasModelParticleProperty(pdg_code, property_type):
            self.ModelInputParams.remove({'type' : 'Particle', 'pdg' : pdg_code, 'prop' : property_type})

    def hasModelParticleProperty(self, pdg_code, property_type):
        if [pdg_code, property_type] in self.getModelParticlePropertyList():
            return True
        return False

    def getModelParticlePropertyList(self):
        particleList = []
        for item in self.ModelInputParams:
            if item['type'] == 'Particle':
                particleList.append([item['pdg'], item['prop']])
        return particleList

    @abstractmethod
    def execute(self):
        pass

    def add2GeneratorDatacard(self,content):
        # data encapsulation: add to the content in the base class
        self.__datacardContent += content

    def getGeneratorDatacard(self):
        # return content
        return self.__datacardContent

    def resetGeneratorDatacard(self):
        # data encapsulation: reset the datacard content to ""
        self.__datacardContent = ""

    @abstractmethod
    def getGeneratorCommand(self,key,value):
        pass

    def addOption2GeneratorDatacard(self,key,value,unit="",replace=True):
        # check if the key is already defined in the datacard, then we take the last one (TBC):
        if replace is True:
            if key in self.__datacardContent:
                self.removeOptionGeneratorDatacard(key)
        # format the line through in the generator specific format
        if value is None:
            line = self.getGeneratorCommand(key,"")
        else:
            line = self.getGeneratorCommand(key,value)
        # add the linebreak
        line += "\n"
        # push to the datacard
        self.add2GeneratorDatacard(line)

    def replaceOptionInGeneratorDatacard(self,key,value):
        # check if the key is already defined in the datacard:
        if key in self.__datacardContent:
            if not isinstance(value, str):
                value = str(value)
            self.__datacardContent = self.__datacardContent.replace(key,value)
        else:
            print(f"Warning: {key} not set as defaults in {self.name}. Ignoring")

    def removeOptionGeneratorDatacard(self, opt):
        lines = self.__datacardContent.split("\n")
        filter_lines = [line for line in lines if opt not in line]
        self.__datacardContent = "\n".join(filter_lines)

    def prepareParameters(self):
        # 2 sources: global and procDB
        # hierarchy: global superseeds procDB
        # extract the Parameters:
        paramList = self.getModelParameterList()
        for param in paramList:
            # make sure that the parameters are in the global scope:
            if param in ParameterModule.ParametersList:
                if not ParameterClass.get_info(param).isParticleProperty:
                    globalParam = ParameterClass.get_info(param)
                    key         = self.getParameterLabel(param)
                    op_name     = self.getParameterOperator(key)
                    # write to datacard
                    self.addOption2GeneratorDatacard(op_name, globalParam.value)
                    # now check and remove operators in procDB if present:
                    if op_name in self.procDBparameters:
                        self.procDB.removeOption(op_name)
            else:
                print(f"Warning::GeneratorBase::prepareParameters: {param} not found")

    @abstractmethod
    def getParameterLabel(self, param):
        pass

    @abstractmethod
    def getParameterOperator(self, name):
        pass

    def prepareParticles(self,add2Datacard=True, writeParticleHeader=False):
        # three sources for the particles: YAML input, global and ProcDB
        # hierarchy: YAML superseeds global superseeds ProcDB
        # create a local dictionary then deal with the writing:
        particleCollection = dict()
        # load the procDB first
        for pdg in self.procDB.getDictParticles():
            # create an empty entry
            particleCollection[pdg] = dict()
            particle =  self.procDB.getDictParticles()[pdg]
            for prop in particle.keys():
                particleCollection[pdg].update({prop.lower(): particle[prop]})
                #particleCollection[pdg].update(particle[prop.lower()])

        # now we overwrite with global
        particleParameterList = self.getModelParticlePropertyList()
        for item in particleParameterList:
            pdg      = item[0]
            prop     = item[1]
            value    = 0
            particle = ParticleClass.get_info(pdg)
            if prop == "mass":
                value = particle.mass
            elif prop == "width":
                value = particle.width
            # need to convert to string for the keys
            pdgstr = str(pdg)
            # add/overwrite
            try:
                particle = particleCollection[pdgstr]
                particle[prop] = value
            except:
                particleCollection[pdgstr] = { prop : value }

        # now as last step we overwrite with the yaml if present:
        # retrieve the particles from the input
        for yamlParticle in self.procinfo.get_inputParticlesList():
            # loop over all attributes
            for attr in dir(yamlParticle):
                # make sure it's not a special attribute
                if not callable(getattr(yamlParticle, attr)) and not attr.startswith("__"):
                    # now we know it's a field name allowed by the generator:
                    if self.getParticleProperty(attr) is not None:
                        value  = getattr(yamlParticle, attr)
                        pdgstr = str(getattr(yamlParticle, 'pdg_code'))
                        # add/overwrite
                        try:
                            particle = particleCollection[pdgstr]
                            particle[attr] = value
                        except:
                            particleCollection[pdgstr] = { attr : value }

        # the list is complete, so we can loop over it to add it to the datacard
        for pdg in particleCollection.keys():
            particle = particleCollection[pdg]
            if writeParticleHeader is True and add2Datacard is True:
                self.addOption2GeneratorDatacard(self.getParticleOperator(pdg,None), None,replace=False)
            for attr in particle:
                value = particle[attr]
                prop  = self.getParticleProperty(attr)
                unit  = self.getParticlePropertyUnit()
                # writing out
                if prop is not None:
                    command = self.getParticleOperator(pdg,prop)
                    if add2Datacard is True:
                        self.addOption2GeneratorDatacard(command, value, unit, replace=False)
                    else:
                        self.replaceOptionInGeneratorDatacard(command,value)

    @abstractmethod
    def getParticlePropertyUnit(self):
        pass

    @abstractmethod
    def getParticleProperty(self, attr):
        pass

    @abstractmethod
    def getParticleOperator(self, pdg, prop):
        pass

    def add2Key4hepScript(self,content):
        # data encapsulation: add to the content in the base class
        self.__key4hepContent += content

    def getKey4hepScript(self):
        # return content
        return self.__key4hepContent

    def resetKey4hepScript(self):
        # data encapsulation: reset the  KEY4HEP script content to ""
        self.__key4hepContent = ""

    def add2Analysis(self,content):
        # data encapsulation: add to the content in the base class
        self.__analysisContent += content

    def getAnalysis(self):
        # return content
        return self.__analysisContent

    def resetAnalysis(self):
        # data encapsulation: reset analysis content to ""
        self.__analysisContent = ""

    def add2OptionalFile(self,content):
        # data encapsulation: add to the content in the base class
        if not self.__optionalFileUsed:
            self.__optionalFileUsed = True
        self.__optfileContent += content

    def getOptionalFileContent(self):
        # return content
        return self.__optfileContent

    def resetOptionalFile(self):
        # data encapsulation: reset the optionalFile content to ""
        self.__optfileContent = ""

    def setOptionalFileNameAndExtension(self,filename,extension):
        # data encapsulation: reset the optionalFile content to ""
        self.__optionalFileExtension = extension
        self.__optionalFileName      = f"{filename}.{self.__optionalFileExtension}"
        self.__optionalFile          = f"{self.outdir}/{filename}.{self.__optionalFileExtension}"
        if not self.__optionalFileUsed:
            self.__optionalFileUsed = True

    def getOptionalFileName(self):
        return self.__optionalFileName

    def readTemplateFile(self):
        # Load default settigns
        try:
            with open(self.getTemplateFile(), "r") as file:
                return file.read()
        except FileNotFoundError as e:
            print("Cannot configure KKMC: Template file not found with error:\n"+str(e))
        return ""

    def getTemplateFile(self):
        return f"{os.path.dirname(__file__)}/{self.name}.template"

    def prepareKey4hepScript(self):
        # set up for key4hep run of event generation
        key4hep_config = "#!/usr/bin/env bash\n"
        key4hep_config += "set -e\n"
        key4hep_config += 'if [ -z "${KEY4HEP_STACK}" ]; then\n'
        # add the server extension for nightlies
        nightlies =""
        if ReleaseSpecs.key4hepUseNightlies.value:
            nightlies = "-nightlies"
        # add the explicite release date if requested
        releaseDate = ""
        if ReleaseSpecs.key4hepReleaseDate.value is not None:
            releaseDate = f" -r {ReleaseSpecs.key4hepReleaseDate.value}"
        # now we can configure the stuff correctly
        key4hep_config += (
            f"    source /cvmfs/sw{nightlies}.hsf.org/key4hep/setup.sh{releaseDate}\n"
        )
        key4hep_config += "fi\n\n"
        # store it
        self.add2Key4hepScript(key4hep_config)

    def prepareAnalysisContent(self):
        # analysis is conditioned on the output format
        outformat = self.procinfo.settings.get_output_format()
        # write the EDM4HEP analysis part based on the final state
        analysis = "\n"
        if outformat == "edm4hep" and self.procinfo.settings.key4HEPAnalysisON():
            analysis += f"key4HEPAnalysis -i {self.GeneratorDatacardBase}.edm4hep -o {self.GeneratorDatacardBase}.root -p "

            for pdg in self.procinfo.get_finalstate_pdgList():
                analysis += f"{pdg},"
            analysis = analysis.rstrip(",")
            analysis +="\n"

        # write the RIVET analysis
        if (outformat == "edm4hep" or outformat == "hepmc3") and self.procinfo.settings.rivetON():
            # first we add the RIVET_ANALYSIS_PATH setting
            analysis += f"export RIVET_ANALYSIS_PATH={self.procinfo.settings.rivetpath}\n"
            # now the actual rivet command
            yodaFile = ""
            if self.procinfo.settings.yodaoutput is not None:
                yodaFile += f"{self.procinfo.settings.yodaoutput}/{self.name}"
            yodaFile += f"{self.GeneratorDatacardBase}.yoda"
            analysis += f"rivet"
            for ana in self.procinfo.settings.analysisname:
                analysis += f" -a {ana}"
            analysis+=f" -o {yodaFile} {self.GeneratorDatacardBase}.hepmc\n"

        # add to the text to the data member
        self.add2Analysis(analysis)

    def finalize(self):
        # the content has been filled, now we write to disk
        self.writeGeneratorDatacard()
        self.writeKey4hepScript()
        self.writeOptionalFile()

    def writeGeneratorDatacard(self):
        with open(self.GeneratorDatacard, "w+") as file:
            file.write(self.__datacardContent)

    def writeKey4hepScript(self):
        # open the file for the evgen generation in EDM4HEP format
        with open(self.key4hepScript, "w+") as file:
            # set up KEY4HEP
            file.write(self.__key4hepContent)
            # set up Analysis
            file.write(self.__analysisContent)
        # make the script executable
        os.chmod(self.key4hepScript, os.stat(self.key4hepScript).st_mode | stat.S_IEXEC)

    def writeOptionalFile(self):
        if self.__optionalFileUsed:
            with open(self.__optionalFile, "w+") as file:
                file.write(self.__optfileContent)

