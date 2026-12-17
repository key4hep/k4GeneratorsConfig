import yaml
import os
import Selectors
import Parameters as ParameterModule
from Parameters import Parameter as ParameterClass

def processExtension(sqrts):
    """Suffix of the process names for an energy set with --sqrts, empty if the energy is taken from the yaml file"""
    if sqrts == 0:
        return ""
    return "_" + str(int(sqrts*1000))

class ProcessReader:
    """Class for loading YAML files"""

    def __init__(self, file, sqrts):
        self.file = file
        self.settings = None
        self.anatools = None
        if not os.path.isfile(file):
            raise FileNotFoundError(file)
        else:
            self.load_file()

        for key, value in self.settings.items():
            if key.lower() == "events":
                try:
                    if "k" in value:
                        nvts = int(value.split("k")[0]) * 1e3
                        setattr(self, "events", nvts)
                    elif "m" in value:
                        nvts = int(value.split("m")[0]) * 1e6
                        setattr(self, "events", nvts)
                except:
                    setattr(self, "events", value)
            else:
                setattr(self, key.lower(), value)
        self.CheckObsoleteKeys()
        self.LoadCuts(sqrts)
        self.CheckDefaults()
        self.LoadAnalysis()

    def load_file(self):
        with open(self.file, "r") as file:
            self.settings = yaml.safe_load(file)
        self.settings = {k.lower(): v for k, v in self.settings.items()}

    def is_set(self, key):
        return hasattr(self, key)

    def get(self, key, default=None):
        try:
            return getattr(self, key)
        except:
            return default

    def get_block(self, key):
        try:
            return self.settings[key]
        except:
            return None

    def get_subblock(self, k1, k2):
        try:
            return self.settings[k1][k2]
        except:
            return None

    def get_generators(self):
        if not self.is_set("generators"):
            raise ValueError("No Generators set!")
        return getattr(self, "generators")

    def get_processes(self, sqrtsOverride=0):
        processes = getattr(self, "processes")
        if not processes:
            raise ValueError("No processes defined!")
        # Set all keys to be lower case
        for proc, value in processes.items():
            processes[proc] = {k.lower(): v for k, v in value.items()}
        # overwrite now sqrts with new value
        # now calculate the process extension if necessary
        if sqrtsOverride != 0:
            processes = {proc + processExtension(sqrtsOverride): value for proc, value in processes.items()}
            for proc, values in processes.items():
                values["sqrts"] = sqrtsOverride

        return processes

    def get_output_format(self):
        outformat = ""
        # check for presence, if not: edm4hep
        try:
            outformat = self.settings["outputformat"].lower()
        except:
            return "edm4hep"

        validFormats = ["edm4hep", "hepmc3", "lhe"]
        # check that only supported formats are requested
        if outformat not in validFormats:
            print("OutputFormat " + outformat + " not supported, using key4hep")
            return "edm4hep"

        return outformat

    def get_Beamstrahlung(self):
        return self.get("beamstrahlung", None)

    def get_PythiaTune(self):
        return self.settings.get("pythiatune", None)

    def get_PolarisationDensity(self):
        # value check:
        if self.settings.get("polarisationdensity") is not None:
            if any(item != 1 and item != -1 for item in self.settings.get("polarisationdensity")):
                print(f"{self.file}: PolarisationDensity invalid: only 1 and -1 are valid settings, list set to [1, -1]")
                return [1, -1]
        return self.settings.get("polarisationdensity", [1, -1])

    def get_PolarisationFraction(self):
        # value check:
        if self.settings.get("polarisationfraction") is not None:
            if any(item > 1 or item < 0 for item in self.settings.get("polarisationfraction")):
                print(f"{self.file} PolarisationFraction out of bounds: minimum 0, maximum 1, values set to 0")
                return [0, 0]
        return self.settings.get("polarisationfraction", [0, 0])

    def get_sqrt_s(self):
        return self.get("sqrts", None)

    def get_particle_data(self):
        return self.get("particledata", None)

    def get_model(self):
        return self.get("model", "SM")

    def get_nevents(self):
        return self.get("events", 0)

    def get_isr_mode(self):
        return self.get("isrmode", 0)

    def get_ew_mode(self):
        return self.get("ewmode", 0)

    # electroweak input schemes: inputs (alpha, MW, MZ), sin2theta_W = 1 - MW^2/MZ^2 in all schemes
    #   Gmu    : alpha derived from GF, MW, MZ (default)
    #   alpha0 : alpha(0), Thomson limit
    #   alphaMZ: alpha(MZ)
    EWSchemes = ("Gmu", "alpha0", "alphaMZ")

    def get_ew_scheme(self):
        scheme = str(self.get("ewscheme", "Gmu"))
        for known in self.EWSchemes:
            if scheme.lower() == known.lower():
                return known
        raise ValueError(f"EWScheme {scheme} unknown, allowed values: {', '.join(self.EWSchemes)}")

    def is_ew_scheme_set(self):
        return self.get("ewscheme", None) is not None

    def get_weighted_mode(self):
        return self.get("eventmode", "unweighted")

    def set(self,key,value):
        setattr(self,key,value)

    def CheckObsoleteKeys(self):
        # these keys were documented but never had an effect: do not produce unpolarised events silently
        for key in ("electronpolarisation", "positronpolarisation"):
            if key in self.settings:
                raise ValueError(f"{self.file}: {key} is not a valid setting, use PolarisationDensity and PolarisationFraction")

    def CheckDefaults(self):
        defaultName = ["initial", "isrmode", "beamstrahlung", "decay", "nlo", "model"]
        defaultValue = [[11, -11], None, None, None, "lo", "SM"]
        for name, value in zip(defaultName, defaultValue):
            if not self.is_set(name):
                setattr(self, name, value)

    def LoadCuts(self,sqrtsOverride):
        # if self.get_block("selectors"):
        self.selectors = {}
        self.procselectors = {}
        if self.get_block("selectors"):
            for name, block in self.get_block("selectors").items():
                if name.lower() == "process":
                    for proc, cuts in (block or {}).items():
                        # the cuts have to follow the process names, which are extended if sqrts is overridden
                        proc += processExtension(sqrtsOverride)
                        self.procselectors[proc] = {key: Selectors.Selectors(proc, key, sel)
                                                    for key, sel in (cuts or {}).items()}
                    continue
                self.selectors[name.lower()] = Selectors.Selectors("", name.lower(), block)

    def LoadAnalysis(self):
        self.anasettings = self.get_block("analysis")
        if self.anasettings is not None:
            self.anasettings = {k.lower(): v for k, v in self.anasettings.items()}
            self.anatools = self.anasettings["tools"]
            self.anatools = [k.lower() for k in self.anatools]
            if "rivet" in self.anatools:
                # check for rivet path
                if "RIVET_ANALYSIS_PATH" in os.environ:
                    self.rivetpath = os.environ["RIVET_ANALYSIS_PATH"]
                    if "rivetpath" in self.settings:
                        self.rivetpath = self.anasettings["rivetpath"]
                else:
                    try:
                        self.rivetpath = self.anasettings["rivetpath"]
                    except:
                        print("Rivet Analysis path has not been found")
                        self.anatools.remove("rivet")
                # Set the analysis name
                try:
                    self.analysisname = self.anasettings["rivetanalysis"]
                except:
                    print("No rivet analysis specified. Using MC_XS instead.")
                    print("Set an analysis with Analysis: RivetAnalysis: Name")
                    self.analysisname = ["MC_XS"]
                # Set yoda info
                try:
                    self.yodaoutput = self.anasettings["yodaoutdir"]
                except:
                    self.yodaoutput = None

    def rivetON(self):
        if self.anatools is not None:
            return "rivet" in self.anatools


    def key4HEPAnalysisON(self):
        if self.anatools is not None:
            return "key4hep" in self.anatools

class SQRTSReader:
    """Class for loading YAML files with center of mass energies"""

    def __init__(self, file):
        self.file = file
        if not os.path.isfile(self.file):
            raise FileNotFoundError(self.file)
        else:
            self.load_file()

    def load_file(self):
        with open(self.file, "r") as file:
            self.settings = yaml.safe_load(file)
        self.settings = {k.lower(): v for k, v in self.settings.items()}

    def energies(self):
        ecmsList = []
        for key, value in self.settings.items():
            ecmsList.extend(value)
        return ecmsList

class ParameterSetReader:
    """Class for loading YAML files with the parameter settings"""

    def __init__(self, file, tag):
        self.file = file
        # if it's the default, overwrite the choice
        if not os.path.isfile(self.file):
            raise FileNotFoundError(self.file)
        else:
            self.load_file(tag)

    def load_file(self, tag):
        with open(self.file, "r") as file:
            settings = yaml.safe_load(file)

        # now we can safe the requested tag to the settings:
        settings = settings.get(tag, None)
        if settings is None:
            raise FileNotFoundError(f"Error: tag {tag} not found in {self.file}")
        # check the validity of the keys and store in the global dictionary
        for key in settings.keys():
            if key not in ParameterModule.ParametersList:
                print(f"Warning! parameterTag: {tag} unknown key: {key} ignored")
            else:
                try:
                    param = ParameterClass.get_info(key)
                    param.value = settings[key]
                except ValueError as e:
                    print("Error setting ParameterSet parameter: parameter not coded in Parameters.py")
                    print(e)
                    exit()

