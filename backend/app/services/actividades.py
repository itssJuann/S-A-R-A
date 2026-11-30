"""Las actividades que componen la nota de cada corte (RQF-03).

La nota de un corte es el promedio ponderado de sus actividades. Cuando se
registra o se cambia una, la nota del corte se vuelve a consolidar, y a partir
de ahí todo sigue igual: el motor de riesgo lee la nota del corte, no las
actividades.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Actividad, Matricula, Nota


class ErrorActividad(Exception):
    """La configuración de actividades del corte no es válida."""


def actividades_de(db: Session, matricula_id: int, corte: int) -> list[Actividad]:
    return list(db.scalars(
        select(Actividad)
        .where(Actividad.matricula_id == matricula_id, Actividad.corte == corte)
        .order_by(Actividad.id)))


def consolidar(db: Session, matricula: Matricula, corte: int, usuario_id: int) -> float | None:
    """Recalcula la nota del corte como promedio ponderado de sus actividades.

    Devuelve la nota consolidada, o None si el corte no tiene actividades.
    """
    actividades = actividades_de(db, matricula.id, corte)
    if not actividades:
        return None

    total_peso = sum(float(a.peso) for a in actividades)
    if total_peso <= 0:
        raise ErrorActividad("Los pesos de las actividades deben ser mayores que cero")
    # Mientras el corte esté incompleto se promedia sobre lo evaluado hasta ahora,
    # para que la nota parcial sea comparable con la escala de 0 a 5.
    consolidada = round(
        sum(float(a.valor) * float(a.peso) for a in actividades) / total_peso, 2)

    nota = db.scalar(select(Nota).where(Nota.matricula_id == matricula.id, Nota.corte == corte))
    if nota is None:
        db.add(Nota(matricula_id=matricula.id, corte=corte,
                    valor=consolidada, registrada_por=usuario_id))
    else:
        nota.valor = consolidada
        nota.registrada_por = usuario_id
    db.flush()
    return consolidada


def peso_registrado(db: Session, matricula_id: int, corte: int,
                    excluir: str | None = None) -> float:
    """Suma de los pesos ya registrados en el corte, para avisar al docente."""
    return round(sum(float(a.peso) for a in actividades_de(db, matricula_id, corte)
                     if a.nombre != excluir), 2)
