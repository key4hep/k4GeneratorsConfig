from .ProcDBBase import ProcDBBase

class MadgraphProcDB(ProcDBBase):
    """MadgraphProcDB class"""

    def __init__(self, process):
        super().__init__(process)
        self.process = process

    def execute(self):
        # choose as function of DBTag
        tag = self.process.get_DBTag()
        initialState = tag[0]
        finalState   = tag[1]
        if (initialState == [-11,11] or initialState == [-13,13]) and len(finalState) == 2:
            isFermionPair = all( abs(pdg)<=16 for pdg in finalState)
            pdg = abs(finalState[0])
            if isFermionPair:
                self.write_Difermion(pdg)
        elif len(finalState) > 2 and all( abs(pdg)<=16 for pdg in finalState):
            self.write_MultiFermion()

    def write_Difermion(self,pdg):
        self.rundict['set pt_min_pdg'] = f"{{{pdg}: 0 }}"

    def write_MultiFermion(self):
        # the run card keeps the hadron collider cuts (ptl, ptj, etal, drll, drjj, ...) for e+e-:
        # remove them, only the Selectors of the input file are applied
        self.rundict['set no_parton_cut'] = None

