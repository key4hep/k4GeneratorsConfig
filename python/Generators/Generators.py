import importlib
import os

class Generators:
    """Generator class"""

    # generator and process combinations without datacards, collected for the summary at the end:
    # refused: the generator cannot do what was requested, failed: anything unexpected
    refused = []
    failed  = []

    def __init__(self, settings):
        self.generator_list = settings.get_generators()

    def runGeneratorConfiguration(self, proc_info):

        # first set process info
        self.proc_info = proc_info

        # second import and run the configuration of the generators
        for generatorName in self.generator_list:
            # get the module
            try:
                generator   = importlib.import_module(f"Generators.{generatorName}")
                # get the ClassObject
                generatorClass = getattr(generator,generatorName)
                # execute the object
                generatorObj = generatorClass(self.proc_info)
                # execute the generator
                generatorObj.execute()
                # finalize the generator
                generatorObj.finalize()

            except ModuleNotFoundError:
                self.noDatacard(self.failed, generatorName)
                print(f"{generatorName} python module not found for {self.proc_info.get('_proclabel')}")
            except AttributeError as e:
                self.noDatacard(self.failed, generatorName)
                print(f"{generatorName} class could not be loaded with getattr for {self.proc_info.get('_proclabel')} or class initialization did not work with message:")
                print(e)
            except RuntimeError as e:
                self.noDatacard(self.refused, generatorName)
                print(f"Error during runtime: {e}")
                print(f"Datacard files and execution scripts not written for generator {generatorName}")
            except:
                # all that remains is an exception from the execution of the modules
                print(f"Execution of {generatorName} for {self.proc_info.get('_proclabel')} resulted in an exception, check the module for problems with loading doownstream modules like the corresponding ProcDB etc")
                print("Datacard files and execution scripts not written for this generator")
                raise

    def noDatacard(self, collection, generatorName):
        procname = self.proc_info.get("procname")
        collection.append(f"{generatorName}/{procname}")
        # an empty directory would be taken for a process to be run by --generate
        # (the generator directory is only removed if no other process is left)
        try:
            os.rmdir(f"{generatorName}/{procname}")
            os.rmdir(generatorName)
        except OSError:
            pass
