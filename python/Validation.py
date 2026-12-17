import contextlib
import copy
import difflib
import glob
import importlib
import io
import os
import sys
import tempfile

import YamlInputReader as Reader
from Particles import Particle, ParticleCollection
from Process import Process
from Production import makeGeneratorDatacards
from Selectors import SelectorKeys
from Yaml2Datacard import Yaml2Datacard

GENERATORS = sorted(os.path.basename(name)[:-len("ProcDB.py")]
                    for name in glob.glob(f"{os.path.dirname(os.path.realpath(__file__))}/Generators/*ProcDB.py"))

# the settings read by the code, for the file and for a single process
FILEKEYS = ["Generators", "Processes", "SqrtS", "Model", "Events", "EventMode", "OutputFormat", "OutDir", "ISRMode", "FSRMode",
            "Beamstrahlung", "PolarisationDensity", "PolarisationFraction", "EWScheme", "EWMode", "EWParamDevThreshold",
            "NLO", "Order", "Decay", "Initial", "ParticleData", "Selectors", "Analysis", "UseDefaults"]
PROCESSKEYS = ["Initial", "Final", "SqrtS", "Order", "NLO", "Decay", "RandomSeed", "ISRMode", "FSRMode", "Beamstrahlung",
               "EventMode", "Model"]
CUTKEYS = ["Min", "Max", "Flavour", "Unit"]
OUTPUTFORMATS = ["edm4hep", "hepmc3", "lhe"]


class validateInput(makeGeneratorDatacards):
    """Check the yaml files without writing datacards: is every setting known and does it reach the generators"""

    def __init__(self, args):
        self.nErrors   = 0
        self.nWarnings = 0
        self.indent    = "  "
        self.sqrtsRequested = len(args.sqrts) > 0
        # the datacards are only built in memory, the directory is needed for the list of energies
        args = copy.deepcopy(args)
        args.sqrts = [sqrts if not os.path.exists(sqrts) else os.path.abspath(sqrts) for sqrts in args.sqrts]
        with tempfile.TemporaryDirectory() as tmp:
            args.outputDir = f"{tmp}/Run-Cards"
            super().__init__(args)
        print(f"\nValidation: {self.nErrors} error(s), {self.nWarnings} warning(s)")
        if self.nErrors:
            sys.exit("Validation failed")

    def error(self, message):
        self.nErrors += 1
        print(f"{self.indent}ERROR: {message}")

    def warning(self, message):
        self.nWarnings += 1
        print(f"{self.indent}WARNING: {message}")

    def processFile(self, args):
        self.indent = "  "
        if self.sqrtsRequested and not args.sqrts:
            self.error("--sqrts has no energies for this file, the list for PROCESS.yaml must be called sqrtsPROCESS.yaml")
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                energies = Yaml2Datacard(args).energies
                reader   = Reader.ProcessReader(args.yaml, energies[0])
        except Exception as e:
            self.error(f"file cannot be read: {e}")
            return
        self.checkSettings(reader, energies)
        # without these nothing can be built
        if not reader.settings.get("generators") or not reader.settings.get("processes"):
            return
        self.notes  = set()
        self.indent = "    "
        for sqrts in energies:
            ParticleCollection()
            reader    = Reader.ProcessReader(args.yaml, sqrts)
            processes = reader.get_processes(sqrts)
            for procname, settings in processes.items():
                if not settings.get("final"):
                    continue
                settings.setdefault("randomseed", 4711)
                self.checkProcess(reader, procname, settings)

    # settings
    def checkKeys(self, keys, known, where):
        for key in keys:
            if str(key).lower() not in [name.lower() for name in known]:
                close = difflib.get_close_matches(str(key).lower(), [name.lower() for name in known], n=1)
                hint  = [f", did you mean {name}?" for name in known if close and name.lower() == close[0]]
                self.error(f"{where}{key}: unknown setting, it has no effect{hint[0] if hint else ''}")

    def checkSettings(self, reader, energies):
        settings = reader.settings
        if "randomseed" in settings:
            self.error("RandomSeed: only read for a single process, set it there or use --seed")
        self.checkKeys([key for key in settings if key != "randomseed"], FILEKEYS + GENERATORS, "")

        generators = settings.get("generators") or []
        if not generators:
            self.error("Generators: not set")
        for name in generators:
            if name not in GENERATORS:
                self.error(f"Generators: {name} unknown, available: {', '.join(GENERATORS)}")
        if "events" not in settings:
            self.warning("Events: not set, 0 events will be generated")
        elif not isinstance(settings["events"], int):
            self.warning(f"Events: {settings['events']} is not an integer, it ends up as {reader.get_nevents()} in the datacards")
        if "eventmode" not in settings:
            self.warning("EventMode: not set, the generators have different defaults (Sherpa unweighted, Whizard weighted)")
        outputFormat = str(settings.get("outputformat", "edm4hep")).lower()
        if outputFormat not in OUTPUTFORMATS:
            self.error(f"OutputFormat: {outputFormat} unknown, edm4hep would be used, available: {', '.join(OUTPUTFORMATS)}")

        processes = settings.get("processes") or {}
        if not processes:
            self.error("Processes: not set")
        for name, process in processes.items():
            process = {key.lower(): value for key, value in (process or {}).items()}
            self.checkKeys(process, PROCESSKEYS, f"Processes: {name}: ")
            if not process.get("final"):
                self.error(f"Processes: {name}: Final not set")
            if energies == [0.] and not process.get("sqrts") and not settings.get("sqrts"):
                self.error(f"Processes: {name}: no SqrtS and no --sqrts")
            if ((process.get("beamstrahlung") or settings.get("beamstrahlung"))
                and not process.get("isrmode", settings.get("isrmode"))):
                self.error(f"Processes: {name}: Beamstrahlung has no effect without ISRMode: 1")

        for name, block in (settings.get("selectors") or {}).items():
            if name.lower() != "process":
                self.checkCut(name, block, f"Selectors: ")
                continue
            for process, cuts in (block or {}).items():
                if process not in processes:
                    self.error(f"Selectors: Process: {process}: no process of this name, the cuts have no effect")
                for cut, values in (cuts or {}).items():
                    self.checkCut(cut, values, f"Selectors: {process}: ")

    def checkCut(self, name, values, where):
        self.checkKeys([name], SelectorKeys().get_ParticleKeys(), where)
        self.checkKeys(values or {}, CUTKEYS, f"{where}{name}: ")
        values = {key.lower(): value for key, value in (values or {}).items()}
        if not values.get("flavour"):
            self.error(f"{where}{name}: Flavour not set")
        if name.lower() == "theta" and values.get("unit") not in ("deg", "rad"):
            self.error(f"{where}{name}: Unit has to be deg or rad, without it some generators take the values as eta")

    # datacards
    def build(self, generatorName, reader, procname, settings):
        """Return the datacard and the messages of the generator"""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            process = Process(procname, settings, reader, reader.get_particle_data())
            process.prepareProcess()
            generator = getattr(importlib.import_module(f"Generators.{generatorName}"), generatorName)(process)
            generator.execute()
        return generator.getGeneratorDatacard() + generator.getOptionalFileContent(), output.getvalue().splitlines()

    def checkProcess(self, reader, procname, settings):
        final = [abs(pdg) for pdg in settings["final"]]
        final += [abs(pdg) for children in (settings.get("decay") or reader.get("decay") or {}).values() for pdg in children]
        print(f"  {procname}: {settings.get('initial', reader.get('initial'))} -> {settings['final']}"
              f" at {settings.get('sqrts', reader.get_sqrt_s())} GeV")
        # the sum of the masses, including the changes in ParticleData
        data      = reader.get_particle_data() or {}
        threshold = sum(data.get(pdg, data.get(abs(pdg), {})).get("mass", Particle.get_info(pdg).mass) for pdg in settings["final"])
        sqrts     = settings.get("sqrts", reader.get_sqrt_s())
        if sqrts is not None and sqrts <= threshold:
            self.warning(f"below threshold, the particles in the final state have a mass of {threshold:.1f} GeV")
        for name in reader.get_generators():
            if name not in GENERATORS:
                continue
            try:
                card, messages = self.build(name, reader, procname, settings)
            except RuntimeError as e:
                self.warning(f"{name}: no datacard, {str(e).replace(f'ERROR:{name}: ', '')}")
                continue
            except Exception as e:
                self.error(f"{name}: no datacard because of an error: {type(e).__name__} {e}")
                continue

            nErrors = self.nErrors
            if any("not implemented in" in line for line in messages):
                if reader.settings.get(name.lower()):
                    self.warning(f"{name}: process not known, it has to be switched on in the {name} block of the yaml file")
                else:
                    self.error(f"{name}: process not known, the datacard does not contain a process")
            # a cut which can be removed without changing the datacard is not applied
            for cuts in (reader.selectors, reader.procselectors.get(procname, {})):
                for cut in list(cuts):
                    flavours = getattr(cuts[cut], "flavour", None) or []
                    flavours = [abs(pdg) for item in flavours for pdg in (item if isinstance(item, (list, tuple)) else [item])]
                    if not any(pdg in final for pdg in flavours):
                        if cuts is not reader.selectors:
                            self.error(f"{name}: cut {cut} is on particles which are not in the final state")
                        continue
                    removed = cuts.pop(cut)
                    try:
                        if self.build(name, reader, procname, settings)[0] == card:
                            self.error(f"{name}: cut {cut} is not applied")
                    finally:
                        cuts[cut] = removed
            # whatever the generator has to say, once per file
            for line in messages:
                if line.strip() and "not implemented in" not in line and (name, line) not in self.notes:
                    self.notes.add((name, line))
                    print(f"    {name}: {line.strip()}")
            if self.nErrors == nErrors:
                print(f"    {name}: ok")
