"""Manejo uniforme de fechas y horas.

La base guarda `DateTime` sin zona horaria, y `func.now()` escribe en UTC tanto
en SQLite como en PostgreSQL. El navegador, en cambio, envía las horas en ISO
con zona (`2026-12-05T20:00:00.000Z`). Comparar una contra otra revienta con
"can't compare offset-naive and offset-aware datetimes".

Para que eso no vuelva a pasar, todo lo que entra por la API pasa por
`a_utc_ingenuo` y todo lo que el servidor compara usa `ahora`: dentro de la
aplicación solo circulan horas en UTC y sin zona.
"""
from datetime import datetime, timezone


def ahora() -> datetime:
    """La hora actual en UTC y sin zona, igual que la que guarda la base."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def a_utc_ingenuo(valor: datetime | None) -> datetime | None:
    """Convierte una hora con zona a UTC y le quita la zona. Las que ya vienen
    sin zona se asumen en UTC y se devuelven tal cual."""
    if valor is None or valor.tzinfo is None:
        return valor
    return valor.astimezone(timezone.utc).replace(tzinfo=None)
