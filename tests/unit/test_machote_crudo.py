"""El botón «Descargar machote» entrega el formato de datos crudos (docs/CONTRATO_DATOS.md), con los encabezados que lee el importador."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import openpyxl
import pytest

from backend.app.models import Period
from backend.app.raw import aetops as RA, glp1 as RG
from backend.app.raw.common import read_tables

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("make_machotes", ROOT / "tools" / "make_machotes.py")
mm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mm)

EJEMPLOS = {"aetops": ROOT / "data/ejemplos/AETOPS_crudo_ejemplo.xlsx", "glp1": ROOT / "data/ejemplos/GLP1_crudo_ejemplo.xlsx"}


def _encabezados(path, hoja):
    wb = openpyxl.load_workbook(path, read_only=True)
    try:
        return [c for c in next(wb[hoja].iter_rows(values_only=True))]
    finally:
        wb.close()


@pytest.mark.parametrize("unit,periodicidad,idx", [("aetops", "mensual", 9), ("aetops", "trimestral", 3), ("glp1", "mensual", 9), ("glp1", "trimestral", 3)])
@pytest.mark.parametrize("ejemplo", [False, True])
def test_machote_crudo_tiene_los_encabezados_del_crudo_real(tmp_path, unit, periodicidad, idx, ejemplo):
    p = mm.make_crudo(unit, Period("AETOPS" if unit == "aetops" else "GLP1", periodicidad, 2026, idx), tmp_path, ejemplo)
    wb = openpyxl.load_workbook(EJEMPLOS[unit], read_only=True)
    hojas_ref = list(wb.sheetnames)
    wb.close()
    for h in hojas_ref:
        assert _encabezados(p, h) == _encabezados(EJEMPLOS[unit], h), h
    assert RA.is_raw_workbook(p)


@pytest.mark.parametrize("unit", ["aetops", "glp1"])
def test_machote_crudo_de_ejemplo_lo_lee_el_importador_sin_hallazgos(tmp_path, unit):
    p = mm.make_crudo(unit, Period("AETOPS" if unit == "aetops" else "GLP1", "mensual", 2026, 9), tmp_path, True)
    if unit == "aetops":
        r = RA.load(p)
        assert not r.findings and r.ventas and r.catalogo and r.negados
    else:
        tablas, hall = read_tables(p, RG.SPECS, optional={"negados", "trafico"})
        assert not hall and all(tablas[t] for t in ("ventas", "catalogo", "trafico", "negados"))


def test_el_servicio_entrega_el_machote_crudo():
    from backend.app.web import service as S
    p = S.machote("aetops", "mensual", 2026, 9)
    assert RA.is_raw_workbook(p) and p.suffix == ".xlsx"
