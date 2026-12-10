# Known Issues

The issues are ordered in inverse chronological order

- [x] : the problem has been solved
- [ ] : the problem is under investigation

## Generator Configuration in Key4hep

- [x] [Issue](https://github.com/key4hep/key4hep-spack/pull/763): Configuration of WHIZARD missing environment variable on ALMA in Key4hep.  CI failed on ALMA, not on UBUNTU. The WHIZARD environment was not set up consistently in Key4hep.

- [x] [Issue](https://github.com/key4hep/key4hep-spack/issues/721): Configuration of MADGRAPH incomplete in key4hep. The MADGRAPH model file for the standard EW scheme is not shipped with the distribution, it has to be installed in addition.

## k4GeneratorsConfig Issues

- [x] [Issue](https://github.com/key4hep/k4GeneratorsConfig/issues/87): KKMC cross section for e+e- -> mu+mu- low by 7.5%. Without DIZET (`ewmode: 0`) KKMC used alpha(0) in the Born, while MADGRAPH and SHERPA use the G_mu scheme. The ratio (137.036/132.184)^2 = 1.0748 matches the observed 1.0749. KKMC now uses the alpha of the common **EWScheme** setting (default G_mu) when `ewmode` is 0. The LO EW parameters are now derived from GF, MW, MZ for all generators, so that a ParticleData change of MW or MZ also updates sin2theta and alpha.

- [x] [Issue](https://github.com/key4hep/k4GeneratorsConfig/issues/87): SHERPA cos(theta) deviating bin by bin by up to 3%. The SHERPA card contained `EVENT_GENERATION_MODE: unweighted`, which SHERPA 3.1 does not recognise: it silently generated Weighted events (weights 0.95-1.05 of the cross section for e+e- -> mu+mu-, following its integration grid), while the key4hep analysis filled histograms without the event weight. The card now uses SHERPA's spelling (`Unweighted`), which gives events of equal weight, and the analysis fills histograms with the event weight, normalised to the number of events.

## Generator Issues

The generators are listed in alphabetical order.

### Madgraph

- [ ]  [Issue](https://github.com/key4hep/k4GeneratorsConfig/issues/33): Inconsistent kinematics with ISR in MADGRAPH. The system detected a decreased cross section with ISR due to event rejection. An adhoc fix was applied in MADGRAPH.

### Sherpa

- [x] [Issue](https://gitlab.com/sherpa-team/sherpa/-/issues/655): Inconsistent cross-section from Sherpa. Our automated test discovered that Sherpa was underestimating the total cross-section. The bug was found and fixed in a subsequent [merge request](https://gitlab.com/sherpa-team/sherpa/-/merge_requests/1086).

### Whizard

- [ ] [Issue](https://github.com/key4hep/k4GeneratorsConfig/issues/86): Whizard slows down to a stop for more than 2M events.
