# Releases without --validate

Version 1.1.0 and earlier fail silently in the cases below, with exit code 0 unless noted. Tell the user that they have one of these releases (the path of the executable contains the date of the Key4hep release), and check every datacard by hand: is the process there, is each cut there.

The surest way around all of this: make and validate the datacards with a clone of the current main branch, which needs only Python and PyYAML, and run them with the installed Key4hep.

## Command line without --make (1.0.1, in the Key4hep release 2026-04-08)

`--help` shows `inputfiles` and `--ecms` instead of `--make` and `--sqrts`:

```bash
k4GeneratorsConfig ZH.yaml                        # writes Run-Cards/GENERATOR/PROCESS/
cd Run-Cards/Sherpa/ZH && ./Run_ZH.sh             # each sample by hand, the name has _ISR with ISR
eventGenerationSummary -f GenerationSummary.dat -d .   # in the directory above Run-Cards
```

`--ecms` drops the cuts of a single process like `--sqrts` in the table. The summary reads only a directory called `Run-Cards`, also for datacards from a clone, and aborts if an `.edm4hep` file in it is broken.

## Whizard's events are not converted (1.0.1)

`convertHepMC2EDM4HEP` crashes ("segmentation violation") on every HepMC file without parton information, which Whizard does not write. The datacards do not matter, so a clone does not help unless its C++ programs are built too. Version 1.1.0 and the Key4hep nightlies have the fix: `source /cvmfs/sw-nightlies.hsf.org/key4hep/setup.sh --spack -r 2026-10-20` was tested and also has `--make` and `--summary`. To stay with the release, add the missing line and convert again, here for a process called `WW`.

```bash
sed '/^U GEV MM/a A 0 GenPdfInfo 11 -11 1 1 0 0 0 0 0' WW.hepmc > WW_partons.hepmc
convertHepMC2EDM4HEP -i hepmc3 -o edm4hep WW_partons.hepmc WW.edm4hep
```

Use the two beam particles in place of `11 -11` if they are different. `Run_WW.sh` stops at the crash, so run whatever comes after the conversion in it by hand.

## Silent failures

| Problem | What to do |
|---|---|
| `--sqrts` (values or file) drops all cuts under `Selectors: Process:` from every generator | write one process per energy in the yaml, see below, and do not use `--sqrts` |
| cuts directly under `Selectors` crash | put them under `Selectors: Process: NAME` |
| a generator that cannot do a process ends the whole run, the datacards after it are missing | list only generators that can do all processes of the file, otherwise use several files |
| no `Model`: no datacards from Madgraph, Sherpa and Whizard | always write `Model: SM` |
| `--nevts` crashes | set `Events` in the yaml, with a second yaml file for the small test |
| `--generate` without `--generator` crashes if the datacards were made with `--sqrts` | one call per generator |
| Sherpa stops at cuts on rapidity, angle, deltaeta, deltarapidity, deltaphi and deltar | use pt, et, eta, theta or mass |
| MadGraph ignores cuts on angle, deltarapidity, deltaphi and deltar | the same |
| Whizard continues without any cuts if one of them is on eta or rapidity ("variable is undefined" in its log) | use pt, theta, energy or mass |
| Pythia's datacard for WW contains no WW process (1.1.0) | add a block `Pythia: {"WeakDoubleBoson:ffbar2WW": "on"}`, or leave Pythia out |
| unknown or misspelled settings are ignored | compare each key with the yaml in SKILL.md and the files in `examples/`; `docs/config.md` was not complete |

One process per energy, the cuts under exactly the same name:

```yaml
Processes:
  ZH_240000: {Final: [23, 25], SqrtS: 240}
  ZH_365000: {Final: [23, 25], SqrtS: 365}
Selectors:
  Process:
    ZH_240000:
      PT: {Min: 20, Flavour: [23, 25]}
    ZH_365000:
      PT: {Min: 20, Flavour: [23, 25]}
```

`ElectronPolarisation` and `PositronPolarisation`, documented in these versions, have no effect: use `PolarisationDensity: [-1, 1]` and `PolarisationFraction: [0.8, 0.3]`. The documented cut names `Y`, `DEta`, `DY`, `DPhi`, `DR` are `Rapidity`, `DeltaEta`, `DeltaRapidity`, `DeltaPhi`, `DeltaR`.
