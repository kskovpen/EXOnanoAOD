import FWCore.ParameterSet.Config as cms
from PhysicsTools.NanoAOD.common_cff import *

# Adds GenPart_{vx,vy,vz,px,py,pz} (full float precision) as an extension of the GenPart table,
# built from finalGenParticles (the same collection as the standard GenPart table). MC only.
# vx,vy,vz of the HNL daughters give the true decay point (efficiency vs true Lxy, ctau reweighting).
# Taken from the DisplacedJet branch; call add_genpartTables(process) at the end of the MC drivers.

genPartExtendedTable = cms.EDProducer("GenParticlesExtendedTableProducer",
    genparticles = cms.InputTag("finalGenParticles")
)

def add_genpartTables(process):
    process.genPartExtendedTable = genPartExtendedTable
    process.genPartExtendedTask = cms.Task(process.genPartExtendedTable)
    process.nanoTableTaskCommon.add(process.genPartExtendedTask)

    return process
