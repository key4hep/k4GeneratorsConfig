---
name: k4gen
description: Set up, check, run and compare Monte Carlo event generation for e+e- and muon colliders (FCC-ee, ILC, CEPC, CLIC, Higgs factories) with k4GeneratorsConfig in Key4hep. Use this whenever someone wants events, datacards, runcards or cross sections from Sherpa, Whizard, MadGraph, Pythia, Herwig, KKMC or Babayaga for a lepton collider process, wants to compare generators, scan in energy, write or fix a k4GeneratorsConfig yaml file, or asks why two generators disagree or why a cut or setting has no effect, even if they only name the process ("ZH at 240 with ISR") and not the tool.
---

# Event generation with k4GeneratorsConfig

One yaml file describes the physics; the tool translates it into a datacard and a run script for each generator. You help a physicist get from a request to samples they can trust.

The thing to guard against is the plausible wrong number. A crash costs minutes; a cut that was silently dropped from one generator looks like physics and can cost weeks. So check at each step that what was asked for is what the generators were told, and say what you did not check.

## 1. Find the tool

- `k4GeneratorsConfig` is on the PATH after `source /cvmfs/sw.hsf.org/key4hep/setup.sh`. In a clone of the repository use `python3 python/k4GeneratorsConfig.py`; making and validating datacards needs only Python and PyYAML, running the generators needs Key4hep.
- Check that `--help` lists `--validate`. If it does not, the release is older and has silent failures: read [references/older-releases.md](references/older-releases.md) before writing anything. Where it differs from the steps below, it wins.

## 2. Settle the physics

Work out from the request: process (initial and final state), energies, generators, number of events, ISR, cuts, beam polarisation, beamstrahlung, decays.

Ask about the choices that change the result and that the request leaves open, in one message, each with the default you would take. Usually that is ISR, and cuts if the cross section needs them to be finite or comparable (photons, Bhabha, anything with a massless t-channel). Do not ask about things with an obvious default; state them instead. If nobody can answer, go on with the defaults and list them as assumptions.

Compare each cut with the kinematics at every energy. For two particles in the final state the largest pt is their momentum in the centre of mass (52 GeV for ZH at 240 GeV, 146 GeV at 365 GeV), so one window can do nothing at one energy and remove most events at another. No tool reports that. Keep what the user asked for, and tell them.

Defaults: e- e+ beams, ISR and FSR off, unpolarised, SM, `EWScheme: Gmu`, unweighted, edm4hep, leading order, and the number of events is meant for each generator, process and energy. Which generators can do which process and which cut is in [references/generators.md](references/generators.md).

## 3. Write the yaml

```yaml
Generators: [Madgraph, Sherpa, Whizard]
OutputFormat: edm4hep        # edm4hep, hepmc3 or lhe
Events: 10000                # an integer, not 10k
EventMode: unweighted        # always set it: the generators' defaults differ
SqrtS: 240
Model: SM
ISRMode: 1                   # 0 or 1

Processes:
  ZH:
    Final: [23, 25]          # PDG codes; Initial: [11, -11] is the default
    Order: [2, 0]            # [EW, QCD], optional

Selectors:
  Process:
    ZH:                      # the name used under Processes
      PT: {Min: 20, Max: 100, Flavour: [23, 25]}

Analysis:
  Tools: [key4hep]           # histograms, needed for --summary figures
```

- `Order` counts powers of the coupling in the amplitude: 2 for two particles in the final state, 3 for three.
- A cut on a fermion needs both signs, `Flavour: [13, -13]`. MadGraph applies a cut on 13 to both, the others only to the one listed.
- Cut only on the particles the user named.
- `Theta` needs `Unit: deg` or `Unit: rad`.
- For several energies leave the yaml alone and use `--sqrts 91.2 240 365`.
- All settings are described in `docs/config.md` of the repository, working files are in `examples/` and `share/ECFAHiggsFactories/`.
- Settings of a single generator go into a block with its name (`Pythia:`, `Herwig:`, `Sherpa: {Run: ...}`). They break the comparison with the others, so use them only on request and say so.

## 4. Validate

```bash
k4GeneratorsConfig --validate --yaml ZH.yaml --sqrts 240 365
```

Pass the same `--sqrts` as for the datacards. It writes nothing. What to do with the messages:

- **unknown setting**: a typo or a wrong name. Fix it.
- **cut is not applied**: this generator would produce a larger phase space than the others. Do not compare it as it is. Offer to drop the generator, to choose a cut that all of them have (KKMC has none at all), or to apply the cut to its events afterwards: the cross section is then multiplied by the fraction of events that pass.
- **process not known**: the datacard would contain no process. Drop the generator, or switch the process on in its block if the user wants that.
- **below threshold** (warning): generators with on-shell particles will fail or give zero. Ask whether the energy is meant.
- **no datacard** (warning): the generator cannot do this process. Tell the user which one and why, and suggest one that can, after validating a copy of the yaml with it. It can stay in the yaml: the others are not affected.

Never drop a generator or a cut on your own to make the errors go away: which comparison is worth having is the user's decision. If they cannot be asked, take the smallest change and put it at the top of your answer.

## 5. Make the datacards and look at them

```bash
k4GeneratorsConfig --make --yaml ZH.yaml --sqrts 240 365 --outputDir cards
```

An existing `cards` directory is first copied to a name with the date. With events inside that copy is large, so choose a new name after a run.

Datacards are in `cards/GENERATOR/PROCESS/`, with `--sqrts` the energy in MeV is added to the name of the process (`ZH_240000`). Read them for one energy and show the user a table with one row per choice that matters (process, energy, ISR, each cut, polarisation) and one column per generator with the line of the card. This is the step where a physicist spots a mistake.

Do not edit the datacards. The yaml is the record of what was done, and the next `--make` would undo the edit. If a card is wrong and the yaml is right, that is a bug: show it and suggest an issue at https://github.com/key4hep/k4GeneratorsConfig/issues.

## 6. Run

First a small test: the same commands with `--nevts 1000` and another `--outputDir`, then

```bash
k4GeneratorsConfig --generate --generator Sherpa --outputDir cards-test
```

Generators run one after the other, so one call per generator shows which one fails. The output is only printed if a run fails. For a single process start `Run_*.sh` in its directory.

Ask before the full run, with the number of samples (generators x processes x energies), events each and a time extrapolated from the test. Integration takes the same time for any number of events, so do not scale the whole test time. Whizard slows to a stop above 2M events. On a shared machine or login node, offer a batch job instead.

If the user will run on another machine, do not assume that its `k4GeneratorsConfig` has these options: version 1.0.1 (Key4hep release 2026-04-08) has no `--validate`, `--generate` or `--summary`. Give the commands that work everywhere, `cd cards/Sherpa/ZH_240000 && ./Run_ZH_240000_ISR.sh` for each datacard, and the summary from [references/older-releases.md](references/older-releases.md).

For a process with two particles in the final state a leading order estimate takes a minute and gives the user a number to check the test against. Label it as your estimate.

A finished job is not yet a sample: check that the `.edm4hep` files exist, that the number of events is the requested one, and that the generator's own output has no errors or warnings about the process or the cuts. Exit code 0 is not enough: Whizard, for one, goes on after an error in the cuts. An `.edm4hep` file of a few hundred bytes is a failed conversion. Version 1.0.1 (Key4hep release 2026-04-08) always fails like this for Whizard; its `.hepmc` file is complete, [references/older-releases.md](references/older-releases.md) has the command to convert it.

## 7. Compare

```bash
k4GeneratorsConfig --summary --outputDir cards
```

Use the command of the installed release here, even if the datacards were made with a clone: `--summary` calls a program that has to be of the same version, and with an older one it writes nothing and still exits with 0. Check that the file is there.

This writes the cross sections to `GenerationSummary.dat` and figures of the distributions. Check each error before using it: for MadGraph the summary can show 0 or a tiny number, take the error from MadGraph's own output then. Show the cross sections with their errors and the difference to a reference generator in percent and in standard deviations, `(a - b) / sqrt(da^2 + db^2)`.

Judge both: with small errors a 0.1% difference can be many standard deviations and harmless, with large errors a 5% difference can hide a bug. For differences you need to explain, run `--validate` on the yaml first: a cut that did not reach one generator is the most common cause. Then go through "Expected differences" in [references/generators.md](references/generators.md), then `docs/found-issues.md`, then compare the cards line by line. Say "not understood" if that is the result. A wrong explanation is worse than none.

If somebody comes with numbers that disagree, start here. Note what is missing to be sure: the cross sections with errors, the cards that were really used, the release. Cards made now can differ from the ones used then.

## What to report

Put first what the user has to know before using the samples: generators that are missing and why, cuts that are not the same everywhere, assumptions you made. Then the results, the yaml and the commands to repeat it. Say plainly what was only written and not run, and then include the commands for the test and the full run.
