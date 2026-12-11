# EXOnanoAOD

Development of custom cms EXO PAG nanoAOD format for HNL displaced search (LRSM)

## Setup in CMSSW

```
source /cvmfs/cms.cern.ch/cmsset_default.sh
cmsrel CMSSW_15_1_0_pre2
cd CMSSW_15_1_0_pre2/src
cmsenv
git cms-init
git cms-addpkg PhysicsTools/NanoAOD
cd PhysicsTools
git clone https://github.com/kskovpen/EXOnanoAOD
cd EXOnanoAOD
git checkout LRSM_HNL
cd ../../
scram b -j10
```

### Release, era and NanoAOD version

| release | drivers' era modifier | conditions | output |
|---|---|---|---|
| `CMSSW_15_1_0_pre2` | `run3_nanoAOD_pre142X` (2022, 2023, 2024 MC); none for 2024 data | `150X_*` | NanoAOD **v15** + the custom tables |

- Use only the release above.
- Older releases (e.g. CMSSW_13_0_x) do not have the `run3_nanoAOD_pre142X` modifier, so the drivers do not run
  there.
- Regenerating the drivers in an older release silently changes the era (e.g. to `run3_nanoAOD_124` = v12).

# Submission

(modify the list of needed datasets, user name, output directory, etc.)

Run both scripts from `test/submit/`:

```
cd PhysicsTools/EXOnanoAOD/test/submit
./createConfig.py
./submitCrab.py
```

## How a production runs

1. **`createConfig.py`** runs `cmsDriver.py` (`--step NANO`, MINIAOD → NANOAOD) once per era and writes
   `driver/step_3_cfg_<run>.py`. There are 8 of them: `run3_{2022,2022EE,2023,2023BPix,2024}_mc` and
   `run3_{2022,2023,2024}` (data).
2. **The drivers are then edited by hand** to add the EXO parts. These blocks are **not** produced by cmsDriver:
   - all drivers:
     - `process.dispJetTable = cms.EDProducer("DispJetTableProducer", ...)`;
     - `process.load("TrackingTools.TransientTrack.TransientTrackBuilder_cfi")`, needed by the DispVtx track
       impact parameters;
     - `process.load('PhysicsTools.EXOnanoAOD.displacedInclusiveVertexing_cff')`;
     - `process.nanoAOD_step += process.displacedInclusiveVertexing` and `+= process.dispJetTable`.
   - MC drivers only, at the end of the customisation section:
     ```python
     from PhysicsTools.EXOnanoAOD.custom_genpartExtended_cff import add_genpartTables
     process = add_genpartTables(process)
     ```

   > **Warning:** re-running `createConfig.py` overwrites the drivers and removes these blocks. A production
   > made with such drivers has **no** DispVtx/EXO tables and no `GenPart_vx`. Run `git diff driver/` after
   > regenerating, and put the blocks back.

3. **`submitCrab.py`**:
   - set `run` (the era key, e.g. `run3_2024_mc`), `tag`/`date`, `user` and the `samples` list at the top;
   - for each dataset it writes `configs/crabConfig_<dataset>_<run>.py`, with
     `psetName = 'driver/step_3_cfg_<run>.py'`, and runs `crab submit`.

   The crab jobs therefore run exactly what is in the driver files.

## What this package adds to the NanoAOD

| collection | producer | content |
|---|---|---|
| `DispVtx` | `DispJetTableProducer` | Displaced vertices from the inclusive vertex finder (`displacedInclusiveSecondaryVertices`, configured in `python/displacedInclusiveVertexing_cff.py`): position `vtx_{x,y,z}`, errors `vtx_c{x,y,z}`, `vtx_chi2`, `vtx_df` (ndof), `vtx_ntracks`, and the four-momentum of the tracks `vtx_{pt,eta,phi,E,mass}`. |
| `DispVtxTracks` | `DispJetTableProducer` | Tracks of the `DispVtx` vertices, stored in consecutive blocks per vertex: `vtx_track{pt,eta,phi,E,charge}`, `vtx_track{dxy,dz}` (absolute, w.r.t. PV[0]), `vtx_trackvtxid` (index of the parent `DispVtx`), and the impact parameters (IPs) below. |
| `Electron`, `Muon` (extension columns) | `DispJetTableProducer` | Extra lepton variables: ID inputs, lepton–jet variables (`ptRatio`, `ptRel`, `closestJetTag*`, …), `dxy`, `dz`, `IP3d`, `IP3dSig`, and the IVF vertex match (`lIVF_match`). |
| `ElectronVtx`, `MuonVtx` / `ElectronTrk`, `MuonTrk` | `DispJetTableProducer` | IVF vertices associated with the electrons / muons (`IVF_*`), and their tracks (`IVF_track*`, with `IVF_trackvtxid`, `IVF_trackelid` / `IVF_trackmuid`). |
| `GenPart` (extension columns, MC only) | `GenParticlesExtendedTableProducer` via `python/custom_genpartExtended_cff.py` | `vx, vy, vz` (production vertex) and `px, py, pz`, at full float precision. The `vx,vy,vz` of a long-lived particle's daughters is its true decay point. |

### DispVtxTracks impact parameters

All values in cm. The `*sig` columns are value / error. They are computed with `IPTools` from the full track
(helix + covariance), so they **cannot be recomputed from the NanoAOD**.

| columns | measured from | sign |
|---|---|---|
| `vtx_tracksigned{IP2D,IP2Dsig,IP3D,IP3Dsig}` | the track's own displaced vertex | along the track momentum (same definition as the 2022 custom NanoAOD) |
| `vtx_trackIP{2D,2Dsig,3D,3Dsig}_pv` | the primary vertex PV[0] (`offlineSlimmedPrimaryVertices[0]`, the same PV as `vtx_trackdxy`) | along the PV → DV flight direction |
| `vtx_trackIP{2D,2Dsig,3D,3Dsig}_dvflight` | the track's own displaced vertex | along the PV → DV flight direction |

How to read them:

- **`_pv`**: how far the track is from the collision point. Long-lived decays give mostly positive values with
  large significance. `|vtx_trackIP2D_pv|` ≈ `vtx_trackdxy`.
- **`tracksigned*` and `_dvflight`**: how compatible the track is with its own vertex. The track was used in the
  vertex fit, so the values are small (significance about 1). With the momentum sign (`tracksigned*`) the sign
  is about 50/50 and carries no information. The flight-direction sign (`_dvflight`) tells whether the point of
  closest approach lies downstream or upstream of the vertex.

### Conventions and pitfalls

- **Track ↔ vertex link:**
  - `DispVtxTracks_vtx_trackvtxid` is the index of the `DispVtx` the track belongs to;
  - the tracks come in blocks: vertex 0's tracks, then vertex 1's, …, i.e. `vtxid = repeat(arange(nDispVtx), DispVtx_vtx_ntracks)`.
  - (Productions before the fix of 2026-12 have `vtx_trackvtxid = 0` for all tracks. Rebuild the index from
    `DispVtx_vtx_ntracks` for those.)
- **At most 100 tracks per vertex** are stored (`ntrack_max = 100`); `vtx_ntracks` counts only the stored ones.
- **−999** in an IP column means IPTools could not compute it.
- **`GenPart_{vx,vy,vz,px,py,pz}` exist only in MC**, and only if the driver calls `add_genpartTables`.
- `vtx_trackdxy` / `vtx_trackdz` are **absolute** values (no sign) and have no error. Use the `_pv` IPs for a
  signed value with a significance.

## Quick local test (before submitting)

Run a driver on a few events of one MINIAOD file:

```
cd PhysicsTools/EXOnanoAOD/test/submit
cp driver/step_3_cfg_run3_2024_mc.py /tmp/test_cfg.py
cat >> /tmp/test_cfg.py <<'EOF'
process.source.fileNames = ['root://cms-xrd-global.cern.ch//store/mc/<...>/MINIAODSIM/<...>.root']
process.maxEvents.input = 100
EOF
cmsRun /tmp/test_cfg.py        # writes step3.root in the current directory
```

Check that the custom branches are there:

```
python3 -c "
import ROOT
t = ROOT.TFile.Open('step3.root').Get('Events')
names = [b.GetName() for b in t.GetListOfBranches()]
for p in ('DispVtx_', 'DispVtxTracks_', 'GenPart_v', 'GenPart_p'):
    print(p, sorted(n for n in names if n.startswith(p)))
"
```

- MC must show:
  - `GenPart_{vx,vy,vz,px,py,pz}`;
  - the 12 `DispVtxTracks_vtx_track*IP*` columns;
  - `DispVtxTracks_vtx_trackvtxid` with values 0, 0, …, 1, 1, … within an event.
- Data: the same, without `GenPart_vx` etc.
