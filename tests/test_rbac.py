from types import SimpleNamespace

from app.models.enums import MovementType, Role
from app.routers.movements import _can_move


def test_entrada_denied_for_vendedor() -> None:
    u = SimpleNamespace(role=Role.vendedor)
    assert _can_move(MovementType.entrada, u) is False


def test_saida_allowed_for_vendedor() -> None:
    u = SimpleNamespace(role=Role.vendedor)
    assert _can_move(MovementType.saida, u) is True


def test_entrada_allowed_for_usuario() -> None:
    u = SimpleNamespace(role=Role.usuario)
    assert _can_move(MovementType.entrada, u) is True
