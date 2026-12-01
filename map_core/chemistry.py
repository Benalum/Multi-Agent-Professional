"""Initial chemistry roles; competency is unknown until measured."""
from . import Expert, Registry

def chemistry_registry():
    registry = Registry()
    roles = {
        'general chemistry': 'chemistry mole moles stoichiometry acid base gas equilibrium bond',
        'organic chemistry': 'organic carbon alkane alkene stereochemistry reaction polymer',
        'inorganic chemistry': 'inorganic metal coordination ligand crystal oxidation',
        'physical chemistry': 'physical thermodynamics entropy enthalpy kinetics equilibrium gas',
        'analytical chemistry': 'analytical titration chromatography spectroscopy concentration calibration',
        'biochemistry': 'biochemistry protein enzyme metabolism amino dna',
        'quantum chemistry': 'quantum orbital orbitals electron wavefunction molecular hybridization',
    }
    for name, topics in roles.items():
        registry.register(Expert(name, frozenset(topics.split())))
    return registry
