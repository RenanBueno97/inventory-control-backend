import enum


class Role(str, enum.Enum):
    admin = "admin"
    usuario = "usuario"
    vendedor = "vendedor"


class MovementType(str, enum.Enum):
    entrada = "entrada"
    saida = "saida"


class FinancialKind(str, enum.Enum):
    recebimento = "recebimento"
    pagamento = "pagamento"
