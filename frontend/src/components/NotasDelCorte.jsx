import { COLOR_NIVEL } from './ui.jsx'

function color(valor) {
  if (valor === null || valor === undefined) return 'var(--mute-d)'
  if (valor < 3) return COLOR_NIVEL.CRITICO
  if (valor < 3.5) return COLOR_NIVEL.MEDIO
  return COLOR_NIVEL.BAJO
}
const texto = (v) => (v === null || v === undefined ? '—' : v.toFixed(1).replace('.', ','))

/**
 * De qué notas está hecho cada corte: una tarjeta por corte con sus
 * calificaciones, el peso de cada una y lo que aporta a la nota final.
 */
export default function NotasDelCorte({ detalle, vigente }) {
  if (!detalle) return null
  return (
    <div className="cortes">
      {detalle.cortes.map((c) => (
        <div className={'corte-card' + (c.corte === vigente ? ' on' : '')} key={c.corte}>
          <header>
            <b>Corte {c.corte}</b>
            <span className="nota" style={{ color: color(c.nota) }}>{texto(c.nota)}</span>
          </header>
          {c.actividades.length === 0 ? (
            <p className="vacio">Sin calificaciones registradas</p>
          ) : (
            <>
              <table>
                <tbody>
                  {c.actividades.map((a) => (
                    <tr key={a.id}>
                      <td>{a.nombre}</td>
                      <td className="peso">{a.peso}%</td>
                      <td className="valor" style={{ color: color(a.valor) }}>{texto(a.valor)}</td>
                      <td className="aporte">+{a.aporte.toFixed(2).replace('.', ',')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <footer>
                {c.peso_registrado < 100
                  ? `Evaluado el ${c.peso_registrado}% del corte`
                  : 'Corte completo · 100%'}
              </footer>
            </>
          )}
        </div>
      ))}
    </div>
  )
}
