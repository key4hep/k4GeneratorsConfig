# What the generators can do here

This is what k4GeneratorsConfig supports, not what the generators can do in general. It changes with the code: if `--validate` disagrees with this page, `--validate` is right.

## Processes

| Generator | Processes |
|---|---|
| Sherpa, Whizard, Madgraph | any SM final state given by PDG codes, up to what the generator can calculate |
| Pythia, Herwig | a fixed list: fermion pairs, WW, ZZ, ZH, H nu_e nu_e, H mu mu; Pythia also neutrino pairs and photon pairs |
| KKMC | e+e- -> f fbar only: quarks up to b, charged leptons, neutrinos |
| Babayaga | e+e- -> e+e-, mu+mu-, gamma gamma only |

Polarisation and beamstrahlung: polarisation in Sherpa, Madgraph and Whizard, beamstrahlung in Madgraph and Whizard, only with `ISRMode: 1`. With both, Whizard's beam spectrum stays unpolarised.

## Cuts

| | pt | et | energy | rapidity | eta | theta | mass | other pairs |
|---|---|---|---|---|---|---|---|---|
| Sherpa | x | x | x | x | x | x | x | not angle |
| Pythia | x | x | | x | x | x | x | x |
| Madgraph | x | | x | as eta | x | x | particle-antiparticle | |
| Whizard | x | | x | x | x | x | x | |
| Herwig | x | as pt | | bosons, top | leptons | leptons | lepton pairs | |
| Babayaga | | | | | | x | | |
| KKMC | | | | | | | | |

"Other pairs" are angle, deltaeta, deltarapidity, deltaphi and deltar. KKMC receives no cuts at all, so no choice of cut makes it comparable: cut on its events afterwards. `pt` and `theta` are the safest for comparisons. A blank means that the generator ignores the cut. MadGraph's rapidity cut is written as a pseudorapidity cut: the same for massless particles, different for Z, W, H and top.

## Expected differences

- **A cut missing in one generator.** Check this first, with `--validate`. With ISR above the Z resonance a missing pt or mass cut can change e+e- -> f fbar by tens of percent (return to the Z, low masses), without ISR usually by little.
- **MadGraph's own lepton cuts.** Without a lower cut on the leptons in the yaml, MadGraph can keep the defaults of its run card: pt > 10 GeV, |eta| < 2.5 and deltaR > 0.4 for charged leptons. `--validate` does not see this. For mu+ mu- H at 250 GeV it removes 7% of the cross section. A pair of fermions alone is not affected. `Output/Cards/run_card.dat` shows them as `ptl`, `etal` and `drll` even if they are not applied, so check the smallest lepton pt in the events. A lower mass cut on the pair switches them off (tested), a pt cut on the leptons should do the same (not tested). To compare, give all generators the same explicit cut.
- **Coupling.** Sherpa, Whizard, Madgraph and Herwig use the G_mu scheme. Babayaga uses alpha(0): its cross sections proportional to alpha^2 are 7.5% lower. For real photons alpha(0) is the better choice, so for gamma gamma Babayaga has the more physical normalisation. Pythia has its own alpha and sin2theta and is usually a few percent off. `EWScheme` does not change Pythia or Babayaga.
- **Off-shell bosons.** Pythia's WW and ZZ have Breit-Wigner masses, and its ZZ includes the photon. The others produce W and Z on the mass shell if they are in the final state. Near threshold this is the dominant difference.
- **ISR.** Sherpa, Whizard, Madgraph, Pythia and Herwig use structure functions with different details, KKMC exponentiated matrix elements. Differences are largest near thresholds and on the Z resonance.
- **MadGraph's default cuts.** With three or more particles in the final state MadGraph can apply its own lepton cuts (pt > 10 GeV, |eta| < 2.5, deltaR > 0.4) unless the card removes them. If MadGraph is low for such a process, look for `set ptl`, `set etal` and `set drll` in its card.
- **Weights.** Samples of weighted and unweighted events agree only if the histograms are filled with the weights.

A difference outside this list, or much larger than these, is worth reporting.
