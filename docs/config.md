# Settings
The following are a list of user settings that are common to all event generators. Note that the input key is case-insensitive.

## General Settings

- **Generators**: A list of generators {cite}`Alwall:2014hca,Bahr:2008pv,Kilian:2007gr,Sherpa:2024mfk,Bierlich:2022pfr,Jadach:2022mbe,CarloniCalame:2000pz,Campbell:2022qmc,Bellm:2015jjp` whose runcards should be generated. One generator must be specified from the currently supported set of:

```yaml
Generators:
  - Babayaga
  - Herwig
  - KKMC
  - Madgraph
  - Pythia
  - Sherpa
  - Whizard

```
- **Model**: Name of the model (default: SM)

- **SqrtS**: $\sqrt{s}$ in GeV.

- **ISRMode**: Enable Initial State Radiation (ISR):
```yaml
ISRMode: 1
```
default: 0 (turned off)

- **RandomSeed**: Seed for the event generation, set for each process under **Processes** (or for all with `--seed`)

- **OutputFormat**: Format in which the monte-carlo events will be written out to. Currently supported options are edm4hep, hepmc3 and lhe (default: edm4hep)

- **OutDir**: The directory to which the run-cards will be saved. Current default is $PWD/Run-Cards.

- **Events**: Number of Monte-Carlo events to be generated.

- **EWScheme**: electroweak input scheme, common to all generators (default: Gmu). In all schemes the inputs are $\alpha$, $M_W$, $M_Z$ with $\sin^2\theta_W = 1 - M_W^2/M_Z^2$; the schemes differ in the value of $\alpha$:
  - `Gmu`: $\alpha_{G_\mu} = \sqrt{2} G_F M_W^2 \sin^2\theta_W/\pi$
  - `alpha0`: $\alpha(0)$ (Thomson limit)
  - `alphaMZ`: $\alpha(M_Z)$
```yaml
EWScheme: Gmu
```
  The LO parameters ($\sin^2\theta_W$, $\alpha_{G_\mu}$, vev) are derived from $G_F$ and the W and Z masses used for the process, including **ParticleData** overrides. Generators which cannot reproduce the requested scheme refuse to write a datacard. Currently Madgraph, Sherpa and Whizard support `Gmu`, KKMC supports all three schemes (for **EWMode** 0), and Pythia and Babayaga use their internal EW treatment.

- **EWParamDevThreshold**: threshold for issueing a warning if a LO EW parameter set by a parameter set deviates by more than this relative amount from the value derived from $G_F$, $M_W$, $M_Z$ (it is then replaced by the derived value)

- **NLO**: perturbative order, `lo` (default) or `qed`. Only Babayaga uses it: `qed` turns on its QED and electroweak corrections

- **Processes**: A list of processes which runcards should be generated. Each process should have its own unique name. Under these headings you can
				 specify the initial and final states, a list of pdg codes, to be generated and at what order e.g [EW,QCD].
```yaml
Processes:
  Muon:
     Initial: [11, -11]
     Final: [13, -13]
  MuonNeutrino:
     Initial: [11, -11]
     Final: [14, -14]
  Tau:
     Initial: [11, -11]
     Final: [15, -15]
  TauNeutrino:
     Initial: [11, -11]
     Final: [16, -16]
```

## Particle Data

Particle properties can be modified with respect to the default:

- **ParticleData**: The user can set various particle properties such as mass and width. Note it is expected of the user to set a consistent input scheme.
					The particles are identified using the corresponding PDG number

```yaml
ParticleData:
  25:
    mass: 125
    width: 0
  11:
    mass: 0.0005111
    width: 0
  23:
    mass: 91.1876
    width: 2.4952
  24:
    mass: 80.379
    width: 2.085
```

## Phase Space

By default, no restrictions are applied on the available phase space. If necessary:
- **Selectors**: Some basic one and two particle phasespace cuts can be set. Each will need to be set with a minimum and maximum value as well as the flavour(s)
				it should be applied to.
  - **One Particle Selectors**:
  	- **PT**: Cut on the transverse momenta
  	- **ETA**: Cut on the pseduorapidity
  	- **Rapidity**: Cut on the Rapidity
  	- **ET**: Cut on the Transverse energy
  	- **Energy**: Cut on the energy
  	- **Theta**: Cut on the polar angle, needs `Unit: deg` or `Unit: rad`

  - **Two Particle Selectors**:
  	- **Mass**: Cut on the invariant mass of two particles
  	- **Angle**: Cut on the angular separation in radians
  	- **DeltaEta**: Cut on the pseudorapidity separation
  	- **DeltaRapidity**: Cut on the rapidity separation
  	- **DeltaPhi**: Cut on the azimuthal separation in radians
  	- **DeltaR**: Cut on the R separation

Cuts directly under **Selectors** apply to all processes, cuts for a single process are set under **Process** and its name:
```yaml
Selectors:
  PT:
    Min: 10
    Flavour: [13, -13]
  Process:
    Muon:
      Theta:
        Min: 15
        Max: 165
        Unit: deg
        Flavour: [13, -13]
```
Not every generator can apply every cut, `--validate` reports the cuts which are missing in a datacard.


## Generator Specific Settings
Here we summarise the settings available to a subset of generators.


- **Beam Polarization**: Polarized beams are available for Madgraph, Sherpa and Whizard. It can be set as follows
```yaml
PolarisationDensity: [-1, 1]
PolarisationFraction: [0.8, 0.3]
```
The entries refer to the two particles of **Initial** (default: electron, positron): **PolarisationDensity** is the sign (1 or -1) and **PolarisationFraction** the degree of polarisation (0 to 1).
- **Beamstrahlung**: is turned on by specifying the type of accelerator. Allowed values are: ILC, FCC, C3, CEPC, HALFHF.
```yaml
Beamstrahlung: ILC
```
Note that **Beamstrahlung** is conditional on **ISRmode** being on. The **Beamstrahlung** and **SqrtS** variables are used to configure the settings of the generators. For **SqrtS** a vicinity search (within 10GeV) is performed. In case the requested setting does not exist, a replacement setting is used and printed as a warning.

## Analysis
Postgeneration analyses can be performed either using Rivet {cite}`Bierlich:2024vqo, Bierlich:2019rhm` and/or key4hep {cite}`Ganis:2021vgv, Key4hep:2022xly`
```
Analysis:
  Tools: [key4hep, rivet]
  RivetAnalysis: [MC_XS, MC_ZINC,...]
  RivetPath: /path/to/analysis
```
