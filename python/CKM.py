import cmath
import math
from Parameters import Parameter as ParameterClass


class CKM:
    """Unitary CKM matrix from the Wolfenstein parameters in the PDG definition, valid to all orders in lambda.
    The generators have different inputs (matrix elements, angles, Wolfenstein parameters), all are derived here.
    The setting is a dictionary with any of the keys; what is not given is taken from Parameters.py"""

    Keys = {"lambda": "CKMLambda", "a": "CKMA", "rhobar": "CKMRhoBar", "etabar": "CKMEtaBar"}
    Elements = (("Vud", "Vus", "Vub"), ("Vcd", "Vcs", "Vcb"), ("Vtd", "Vts", "Vtb"))

    def __init__(self, setting=None):
        values = {key: ParameterClass.get_info(name).value for key, name in self.Keys.items()}
        if setting is not None:
            if not isinstance(setting, dict):
                raise ValueError("CKM: expected the Wolfenstein parameters Lambda, A, RhoBar, EtaBar")
            for key, value in setting.items():
                if str(key).lower() not in self.Keys:
                    raise ValueError(f"CKM: {key} unknown, allowed: Lambda, A, RhoBar, EtaBar")
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError(f"CKM: {key} has to be a number, not {value}")
                values[str(key).lower()] = value

        self.wolfLambda = values["lambda"]
        self.wolfA      = values["a"]
        s12 = self.wolfLambda
        s23 = self.wolfA * s12**2
        if not (0 <= s12 < 1 and 0 <= s23 < 1):
            raise ValueError("CKM: Lambda and A*Lambda^2 have to be in the range [0,1)")
        rhoeta = complex(values["rhobar"], values["etabar"])
        # s13*exp(i delta) = Vub*
        vubConj = (self.wolfA * s12**3 * rhoeta * math.sqrt(1 - s23**2)
                   / (math.sqrt(1 - s12**2) * (1 - s23**2 * rhoeta)))
        if abs(vubConj) >= 1:
            raise ValueError("CKM: RhoBar and EtaBar give |Vub| >= 1")
        self.theta12 = math.asin(s12)
        self.theta23 = math.asin(s23)
        self.theta13 = math.asin(abs(vubConj))
        self.delta   = cmath.phase(vubConj)

        c12, c23, c13 = (math.cos(theta) for theta in (self.theta12, self.theta23, self.theta13))
        self.matrix = [[c12*c13, s12*c13, vubConj.conjugate()],
                       [-s12*c23 - c12*s23*vubConj, c12*c23 - s12*s23*vubConj, s23*c13],
                       [s12*s23 - c12*c23*vubConj, -c12*s23 - s12*c23*vubConj, c23*c13]]

    def get_magnitudes(self):
        """|V| as dictionary {"Vud": .., ...}"""
        return {name: round(abs(element), 6)
                for names, row in zip(self.Elements, self.matrix) for name, element in zip(names, row)}

    def get_realMatrix(self):
        """Real matrix for generators without complex elements: |V| with the sign of the real part"""
        return [[round(math.copysign(abs(element), element.real), 6) + 0. for element in row] for row in self.matrix]

    def get_rho_eta(self):
        """rho and eta (without bar) of the Wolfenstein expansion to O(lambda^3): Vub = A lambda^3 (rho - i eta)"""
        norm = self.wolfA * self.wolfLambda**3
        if norm == 0:
            return 0., 0.
        rhoeta = self.matrix[0][2].conjugate() / norm
        return round(rhoeta.real, 6), round(rhoeta.imag, 6)
