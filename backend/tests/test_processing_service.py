from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.services.processing_service import is_stale_processing


def doc(status, minutos):
    return SimpleNamespace(
        processing_status=status,
        updated_at=datetime.now(timezone.utc) - timedelta(minutes=minutos),
    )


def test_processando_recente_nao_e_travado():
    assert not is_stale_processing(doc("processing", 2))


def test_processando_ha_muito_tempo_e_travado():
    assert is_stale_processing(doc("processing", 60))


def test_outros_status_nunca_sao_travados():
    for status in ("pending", "completed", "error"):
        assert not is_stale_processing(doc(status, 600))
