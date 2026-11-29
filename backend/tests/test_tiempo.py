"""Fechas con zona horaria y expiración de la sesión.

El navegador envía las horas en UTC con zona (`...Z`) y la base las guarda sin
zona. Comparar una contra otra lanzaba TypeError y la API respondía 500 al
registrar una intervención con cita: estas pruebas fijan el contrato.
"""
from datetime import datetime, timedelta, timezone

from app.services.riesgo import evaluar_y_atender
from app.tiempo import a_utc_ingenuo, ahora

from .conftest import estudiante_por_correo, token


def _caso_con_consejero(db):
    est = estudiante_por_correo(db, "riesgo@u.edu.co")
    resultado = evaluar_y_atender(db, est)
    db.commit()
    return resultado["caso"]


def test_a_utc_ingenuo_quita_la_zona():
    bogota = timezone(timedelta(hours=-5))
    con_zona = datetime(2026, 12, 5, 15, 0, tzinfo=bogota)
    sin_zona = a_utc_ingenuo(con_zona)
    assert sin_zona.tzinfo is None
    assert sin_zona == datetime(2026, 12, 5, 20, 0)   # las 3 p. m. de Bogotá son las 20:00 UTC


def test_a_utc_ingenuo_respeta_lo_que_ya_viene_sin_zona():
    plano = datetime(2026, 12, 5, 15, 0)
    assert a_utc_ingenuo(plano) is plano
    assert a_utc_ingenuo(None) is None


def test_ahora_no_tiene_zona():
    assert ahora().tzinfo is None


def test_intervencion_con_cita_en_formato_del_navegador(client, db):
    """Lo que manda el navegador: ISO en UTC con la Z al final."""
    caso = _caso_con_consejero(db)
    db.commit()
    cita = (ahora() + timedelta(days=5)).replace(microsecond=0)
    r = client.post(f"/api/casos/{caso.id}/intervenciones",
                    headers=token(client, "coord@u.edu.co"),
                    json={"tipo": "ENTREVISTA",
                          "descripcion": "Primera entrevista para entender su situación",
                          "compromisos": "Asistir a todas las clases del corte",
                          "fecha_cita": cita.isoformat() + "Z"})
    assert r.status_code == 201, r.text
    assert r.json()["fecha_cita"].startswith(cita.isoformat()[:16])


def test_no_se_agenda_una_cita_en_el_pasado(client, db):
    caso = _caso_con_consejero(db)
    db.commit()
    pasado = (ahora() - timedelta(days=1)).replace(microsecond=0)
    r = client.post(f"/api/casos/{caso.id}/intervenciones",
                    headers=token(client, "coord@u.edu.co"),
                    json={"tipo": "LLAMADA",
                          "descripcion": "Llamada de seguimiento con el estudiante",
                          "fecha_cita": pasado.isoformat() + "Z"})
    assert r.status_code == 422


def test_la_sesion_caduca(client, db, monkeypatch):
    """RQNF-04: pasados los minutos configurados, el token deja de servir."""
    import app.security as seguridad

    db.commit()
    cabeceras = token(client, "coord@u.edu.co")
    assert client.get("/api/auth/me", headers=cabeceras).status_code == 200

    # Un token emitido como si hubieran pasado las horas de la sesión.
    monkeypatch.setattr(seguridad, "MINUTOS_EXPIRACION_SESION", -1)
    usuario = seguridad.jwt.decode(cabeceras["Authorization"].split()[1],
                                   seguridad.SECRET_KEY, algorithms=[seguridad.ALGORITHM])
    from app.models import Usuario
    vencido = seguridad.crear_token(db.get(Usuario, int(usuario["sub"])))

    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {vencido}"})
    assert r.status_code == 401
    assert "expirada" in r.json()["detail"].lower()
