import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Checkbox } from '@/components/ui/checkbox'
import { Slider } from '@/components/ui/slider'
import { Progress } from '@/components/ui/progress'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { SCENE } from './scene'
import {
  AGENTES, CAPAS, CONF, CORRECCIONES, DEC, FIGS, GANTT, HIP, LIM_TEC, MESES, MODELO, PENDIENTES,
  PRESETS, REFS, REG, REQ, RESUMEN, RIESGOS, TAREAS, type Conf,
} from './data'

const KEY = 'plan-bomberos-tareas'
const confCls: Record<Conf, string> = {
  v: 'text-ok border-ok', i: 'text-amb border-amb', e: 'text-muted-foreground border-muted-foreground', p: 'text-primary border-primary',
}
function Tag({ c }: { c: Conf }) {
  return <Badge variant="outline" className={cn('whitespace-nowrap rounded-full px-2 py-0 text-[13px] font-semibold align-[1px]', confCls[c])}>{CONF[c]}</Badge>
}

function Section({ id, title, alt, children }: { id: string; title: string; alt?: boolean; children: ReactNode }) {
  return (
    <section id={id} className={cn('px-[max(5vw,16px)] py-[clamp(28px,4vw,60px)]', alt && 'bg-panel')}>
      <div className="mx-auto max-w-[1240px]">
        <h2 className="mb-4 text-[clamp(28px,3.4vw,38px)] font-bold">{title}</h2>
        {children}
      </div>
    </section>
  )
}

const NAV = [['capas', 'Capas'], ['requisitos', 'Requisitos'], ['limites', 'Límites'], ['decisiones', 'Decisiones'], ['capacidad', 'Intervalo X'], ['modelo', 'Modelo'], ['cronograma', 'Cronograma'], ['tareas', 'Tareas'], ['validacion', 'Validación'], ['riesgos', 'Riesgos'], ['pendientes', 'Pendientes'], ['referencias', 'Referencias']]

function Capacidad() {
  const [n, setN] = useState(20), [k, setK] = useState(3), [u, setU] = useState(25)
  const t = PRESETS.map(([, toa]) => (n * toa * k) / (u / 100))
  const mx = Math.max(...t)
  const ctl: [string, number, (v: number) => void, number, number, number, string][] = [
    ['Bomberos en el canal (N)', n, setN, 5, 40, 1, String(n)],
    ['Retransmisiones por paquete (k)', k, setK, 1, 5, 1, String(k)],
    ['Uso máximo del canal (U)', u, setU, 10, 40, 5, `${u} %`],
  ]
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,.9fr)_minmax(0,1.1fr)]">
      <Card>
        <CardContent className="pt-6">
          <p className="mb-2">Tiempo en aire calculado con la fórmula de Semtech para un paquete de posición de ~50 bytes (supuesto). No incluye telemetría ni colisiones: la realidad es peor. <Tag c="i" /></p>
          {ctl.map(([lab, val, set, min, max, step, out]) => (
            <div key={lab} className="mt-5">
              <div className="mb-3 flex justify-between font-semibold"><span>{lab}</span><span className="tabular-nums">{out}</span></div>
              <Slider value={[val]} min={min} max={max} step={step} onValueChange={(v) => set(v[0])} aria-label={lab} />
            </div>
          ))}
          <div className="mt-6 rounded-md border bg-background px-3 py-2 text-lg font-semibold">T_mín = N × ToA × k / U</div>
          <Button variant="outline" className="mt-3 h-11" onClick={() => { setN(20); setK(3); setU(25) }}>Volver a 20 · 3 · 25 %</Button>
        </CardContent>
      </Card>
      <div>
        {PRESETS.map(([name, toa], i) => (
          <div key={name} className="grid grid-cols-[7.5em_minmax(0,1fr)_5em] items-center gap-3 border-b py-2.5">
            <div><b>{name}</b><br /><small className="text-muted-foreground">ToA {Math.round(toa * 1000)} ms</small></div>
            <div className="h-6 overflow-hidden rounded border bg-background">
              <div className={cn('h-full transition-[width] duration-300 motion-reduce:transition-none', i === 1 ? 'bg-primary' : 'bg-char')} style={{ width: `${(t[i] / mx) * 100}%` }} />
            </div>
            <div className="whitespace-nowrap text-right font-semibold tabular-nums">{Math.round(t[i])} s</div>
          </div>
        ))}
        <p className="mt-3 text-sm text-muted-foreground">En rojo, el preset inicial del plan (MediumFast). El umbral de 25 % viene de un blog técnico. <Tag c="e" /> Smart broadcast de Meshtastic trae por defecto un mínimo de 30 s y 100 m. <Tag c="v" /></p>
      </div>
    </div>
  )
}

function Tareas() {
  const [done, setDone] = useState<Record<string, boolean>>(() => {
    try { return JSON.parse(localStorage.getItem(KEY) || '{}') } catch { return {} }
  })
  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(done)) } catch { /* sin almacenamiento */ } }, [done])
  const total = useMemo(() => TAREAS.reduce((a, p) => a + p[2].length, 0), [])
  const c = Object.values(done).filter(Boolean).length
  return (
    <>
      <p className="text-sm text-muted-foreground">Marca las tareas a medida que las completes. El avance queda guardado solo en este navegador.</p>
      <Progress value={(c / total) * 100} className="mt-3 h-2.5" aria-label="Avance de tareas" />
      <p className="mt-1 text-sm text-muted-foreground">{c} de {total} tareas completadas</p>
      <div className="mt-4 grid gap-x-10 lg:grid-cols-2">
        {TAREAS.map(([fase, meses, list], pi) => (
          <div key={fase} className="mt-6">
            <h3 className="text-[22px] font-bold">{fase} <span className="ml-2 font-sans text-[15px] font-medium text-muted-foreground">{meses}</span></h3>
            {list.map(([t, d], ti) => {
              const id = `t${pi}-${ti}`
              return (
                <label key={id} htmlFor={id} className="grid cursor-pointer grid-cols-[28px_minmax(0,1fr)] gap-2.5 border-b py-3">
                  <Checkbox id={id} className="mt-1 h-5 w-5" checked={!!done[id]} onCheckedChange={(v) => setDone((s) => ({ ...s, [id]: v === true }))} />
                  <div>
                    <b className={cn('font-semibold', done[id] && 'text-muted-foreground line-through')}>{t}</b>
                    <p className="mt-1 text-[15px] text-muted-foreground">{d}</p>
                  </div>
                </label>
              )
            })}
          </div>
        ))}
      </div>
    </>
  )
}

function Matriz() {
  const P = ['Alta', 'Media', 'Baja'], I = ['Medio', 'Alto', 'Crítico']
  const lv = ['', 'bg-amb/15', 'bg-primary/20', 'bg-primary/35']
  return (
    <div className="grid grid-cols-[3.8em_repeat(3,minmax(0,1fr))] gap-1.5">
      <div />
      {I.map((x) => <div key={x} className="text-center text-[13px] text-muted-foreground">{x}</div>)}
      {[2, 1, 0].map((pr, r) => (
        <div key={pr} className="contents">
          <div className="flex items-center text-[13px] text-muted-foreground">{P[r]}</div>
          {[0, 1, 2].map((im) => (
            <div key={im} className={cn('flex min-h-[92px] flex-wrap content-start gap-1.5 rounded-md p-2', lv[Math.min(3, Math.max(1, pr + im))])}>
              {RIESGOS.filter((x) => x[1] === pr && x[2] === im).map((x) => (
                <span key={x[0]} className="rounded border bg-background px-1.5 py-0.5 text-[13px]">{x[0]}</span>
              ))}
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}

function Copiar() {
  const [m, setM] = useState('')
  return (
    <div className="mt-4 flex flex-wrap items-center gap-3">
      <Button className="h-11" onClick={async () => { try { await navigator.clipboard.writeText(RESUMEN); setM('Copiado.') } catch { setM('No se pudo copiar en este visor.') } }}>Copiar resumen de investigación</Button>
      <span className="text-sm text-muted-foreground" aria-live="polite">{m}</span>
    </div>
  )
}

const kindCls = { n: 'bg-primary', x: 'bg-amb', f: 'bg-char' }

export default function App() {
  return (
    <>
      <header className="bg-field px-[max(5vw,16px)] py-[clamp(28px,4vw,60px)] text-white">
        <div className="mx-auto grid max-w-[1240px] items-end gap-[clamp(20px,4vw,56px)] md:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
          <div>
            <h1 className="text-[clamp(34px,5vw,54px)] font-bold">Contabilidad y localización de bomberos con beacons wearables</h1>
            <p className="mt-4 max-w-[72ch] text-lg text-red-50">Proyecto de título aplicado. Tres capas: contabilidad automática por LoRa, ubicación gruesa por GNSS y ancla de acceso, y búsqueda RIT de distancia y dirección por UWB. Complementa el SCI; no reemplaza el PASS ni los procedimientos.</p>
            <p className="mt-3 text-sm text-red-200">Estado al 26 de noviembre de 2026: checkpoint cerrado, plan listo para partir la Fase 0. Wearable autónomo, sin integración con radios.</p>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {FIGS.map(([b, s]) => (
              <div key={b} className="border-t-[3px] border-[#ffd166] pt-2">
                <b className="block font-display text-[clamp(30px,4vw,44px)] leading-none">{b}</b>
                <span className="text-sm text-red-100">{s}</span>
              </div>
            ))}
          </div>
        </div>
      </header>

      <section className="scene border-b bg-panel px-[max(5vw,16px)] py-6" aria-label="Arquitectura en el incidente">
        <div className="mx-auto max-w-[1240px]">
          <div className="overflow-x-auto" dangerouslySetInnerHTML={{ __html: SCENE }} />
          <div className="mt-3 flex flex-wrap gap-x-6 gap-y-2 text-sm text-muted-foreground">
            <span><i className="mr-1.5 inline-block w-7 border-t-[3px] border-dashed border-primary align-middle" />LoRa 915–928 MHz (Meshtastic, malla)</span>
            <span><i className="mr-1.5 inline-block w-7 border-t-[3px] border-amb align-middle" />UWB: distancia y ángulo, solo ante mayday</span>
            <span><i className="mr-1.5 inline-block w-7 border-t-[3px] border-dotted border-char align-middle" />WiFi local carro → tablet</span>
          </div>
        </div>
      </section>

      <nav aria-label="Secciones" className="z-10 border-b bg-background lg:sticky lg:top-0">
        <div className="flex gap-1 overflow-x-auto whitespace-nowrap px-[max(5vw,16px)] py-1.5">
          {NAV.map(([id, l]) => <a key={id} href={`#${id}`} className="flex-none rounded-md px-3 py-2.5 text-[15px] font-semibold hover:bg-panel focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary">{l}</a>)}
        </div>
      </nav>

      <main>
        <Section id="objetivo" title="El objetivo es que el CI sepa quién está dentro y que el RIT llegue a quien cayó">
          <div className="grid gap-[clamp(20px,3vw,44px)] md:grid-cols-2">
            <div>
              <p className="max-w-[72ch]">Diseñar, construir y validar en condiciones reales un wearable autónomo que entregue al comandante del incidente contabilidad automática (quién está, desde cuándo, estado y alarmas), ubicación gruesa y una herramienta de distancia y dirección para los últimos metros de la búsqueda RIT.</p>
              <p className="mt-3"><b>Criterio de éxito:</b> se cumplen H1–H3 y la interfaz obtiene SUS ≥ 70 con comandantes reales. <Tag c="i" /></p>
            </div>
            <Card>
              <CardHeader className="pb-2"><CardTitle className="font-display text-[22px]">Correcciones que sostienen el diseño</CardTitle></CardHeader>
              <CardContent>
                <ul className="list-disc space-y-1.5 pl-5">{CORRECCIONES.map(([t, c]) => <li key={t}>{t} <Tag c={c} /></li>)}</ul>
              </CardContent>
            </Card>
          </div>
        </Section>

        <Section id="capas" alt title="Tres capas: la contabilidad funciona aunque falle la ubicación">
          <div className="grid gap-4 lg:grid-cols-3">
            {CAPAS.map((c) => (
              <Card key={c.k} className={cn('border-t-[5px] bg-background', c.c)}>
                <CardHeader className="pb-2"><CardTitle className="font-display text-[22px]">{c.k}. {c.t}</CardTitle></CardHeader>
                <CardContent>
                  <p>{c.q}</p>
                  <dl className="mt-2 grid grid-cols-[max-content_minmax(0,1fr)] gap-x-3 gap-y-1 text-[15px]">
                    {c.d.map(([a, b]) => <div key={a} className="contents"><dt className="font-semibold">{a}</dt><dd className="text-muted-foreground">{b}</dd></div>)}
                  </dl>
                </CardContent>
              </Card>
            ))}
          </div>
          <p className="mt-4 text-sm text-muted-foreground">Transversal: batería, temperatura interna del módulo (también como alerta térmica para el CI), cifrado en canal privado y privacidad de los datos de los voluntarios.</p>
        </Section>

        <Section id="requisitos" title="Alcance y requisitos: lo que el sistema debe hacer, escrito para probarlo">
          <div className="grid gap-4 md:grid-cols-2">
            <Card><CardHeader className="pb-2"><CardTitle className="font-display text-[22px]">Incluye</CardTitle></CardHeader><CardContent>Wearable propio (PCB), gateway en el carro, interfaz para tablet y laptop, ancla de acceso, receptor RIT, carcasa y ensayos térmicos, validación en entrenamiento y en incidentes reales en modo sombra.</CardContent></Card>
            <Card><CardHeader className="pb-2"><CardTitle className="font-display text-[22px]">No incluye</CardTitle></CardHeader><CardContent>Certificación NFPA o SUBTEL comercial; reemplazo del PASS o de la radio; integración con radios del cuerpo; dependencia de teléfono o radio; posición absoluta en interiores (PDR, POINTER); datos del ERA MSA G1; voz.</CardContent></Card>
          </div>
          <div className="mt-5 overflow-x-auto">
            <Table>
              <TableHeader><TableRow><TableHead className="w-16">Id</TableHead><TableHead>Requisito (EARS)</TableHead></TableRow></TableHeader>
              <TableBody>{REQ.map(([id, t]) => <TableRow key={id}><TableCell className="whitespace-nowrap font-mono text-sm">{id}</TableCell><TableCell>{t}</TableCell></TableRow>)}</TableBody>
            </Table>
          </div>
        </Section>

        <Section id="limites" alt title="Los límites vienen de la física, la regulación y el calor">
          <div className="grid gap-[clamp(20px,3vw,44px)] lg:grid-cols-2">
            <div>
              <h3 className="mb-2 text-[22px] font-bold">Técnicos y físicos</h3>
              <ul className="list-disc space-y-1.5 pl-5">{LIM_TEC.map(([t, c]) => <li key={t}>{t} <Tag c={c} /></li>)}</ul>
              <h3 className="mb-2 mt-5 text-[22px] font-bold">Tiempo y equipo</h3>
              <p>Una persona, ~12 meses, que además es bombero activo (riesgo de doble rol en incidentes).</p>
            </div>
            <div>
              <h3 className="mb-2 text-[22px] font-bold">Regulación (Resolución 1985 de SUBTEL y otras)</h3>
              <div className="overflow-x-auto rounded-md border bg-background">
                <Table>
                  <TableHeader><TableRow><TableHead>Tema</TableHead><TableHead>Regla</TableHead><TableHead>Estado</TableHead></TableRow></TableHeader>
                  <TableBody>{REG.map(([a, b, c]) => <TableRow key={a}><TableCell className="font-semibold">{a}</TableCell><TableCell>{b}</TableCell><TableCell><Tag c={c} /></TableCell></TableRow>)}</TableBody>
                </Table>
              </div>
            </div>
          </div>
        </Section>

        <Section id="decisiones" title="Ocho decisiones técnicas, cada una con su alternativa descartada">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            {DEC.map(([t, e, d, r, c]) => (
              <Card key={t}>
                <CardHeader className="pb-2"><CardTitle className="font-display text-[21px]">{t}</CardTitle></CardHeader>
                <CardContent className="text-[15px]">
                  <p className="font-semibold">{e}</p>
                  <dl className="mt-2 grid grid-cols-[max-content_minmax(0,1fr)] gap-x-3 gap-y-1">
                    <dt className="font-semibold">Descartado</dt><dd className="text-muted-foreground">{d}</dd>
                    <dt className="font-semibold">Razón</dt><dd className="text-muted-foreground">{r}</dd>
                    <dt className="font-semibold">Base</dt><dd><Tag c={c} /></dd>
                  </dl>
                </CardContent>
              </Card>
            ))}
          </div>
        </Section>

        <Section id="capacidad" alt title="El intervalo X sale de una fórmula, no de una preferencia"><Capacidad /></Section>

        <Section id="modelo" title="El modelo de datos registra cada evento para medir las hipótesis">
          <div className="grid gap-[clamp(20px,3vw,44px)] lg:grid-cols-2">
            <div className="overflow-x-auto">
              <Table>
                <TableHeader><TableRow><TableHead>Tabla</TableHead><TableHead>Columnas clave</TableHead></TableRow></TableHeader>
                <TableBody>{MODELO.map(([a, b]) => <TableRow key={a}><TableCell className="font-mono text-sm">{a}</TableCell><TableCell>{b}</TableCell></TableRow>)}</TableBody>
              </Table>
            </div>
            <div className="space-y-4">
              <div><h3 className="text-[22px] font-bold">Software</h3><p>Gateway en Python con la librería <code className="font-mono text-sm">meshtastic</code> por serial, SQLite y una PWA servida a la tablet por WiFi local. ATAK como vista opcional (plugin oficial de Meshtastic). Sin nube.</p></div>
              <div><h3 className="text-[22px] font-bold">Mensajes</h3><p>Posición y telemetría por los puertos estándar de Meshtastic; mayday, inmovilidad, acceso y térmica por un puerto de aplicación privada con protobuf propio, en canal privado. Unidades WGS84, hPa, °C; tiempos en UTC.</p></div>
              <div><h3 className="text-[22px] font-bold">Piso por barómetro (H4)</h3><p>Δh ≈ (P_ancla − P_wearable) × 8,3 m/hPa; piso = redondear(Δh / 3 m). El calor del incendio puede sesgarlo: eso se mide.</p></div>
              <div><h3 className="text-[22px] font-bold">Parámetros iniciales</h3><p>T_latido 60 s · T_reposo 300 s · T_inmóvil 30 s · R_uwb ≥ 15 m a través de 1 muro · alerta térmica 60 °C.</p></div>
            </div>
          </div>
        </Section>

        <Section id="cronograma" alt title="Doce meses: núcleo hasta julio, extensiones después">
          <div className="overflow-x-auto">
            <div className="min-w-[720px]">
              <div className="grid min-h-[34px] grid-cols-[15em_repeat(12,minmax(0,1fr))] items-center border-b">
                <div />{MESES.map((m) => <div key={m} className="text-center text-[13px] text-muted-foreground">{m}</div>)}
              </div>
              {GANTT.map(([t, s, a, b, k]) => (
                <div key={t} className="grid min-h-[46px] grid-cols-[15em_repeat(12,minmax(0,1fr))] items-center border-b">
                  <div className="pr-2 text-[15px] font-semibold">{t}<small className="block text-[13px] font-normal text-muted-foreground">{s}</small></div>
                  <div className={cn('h-5 rounded', kindCls[k])} style={{ gridColumn: `${a + 1} / ${b + 2}` }} />
                </div>
              ))}
            </div>
          </div>
          <div className="mt-3 flex flex-wrap gap-x-6 gap-y-2 text-sm text-muted-foreground">
            <span><i className="mr-1.5 inline-block h-2.5 w-5 rounded-sm bg-primary align-middle" />Núcleo obligatorio</span>
            <span><i className="mr-1.5 inline-block h-2.5 w-5 rounded-sm bg-amb align-middle" />Extensión</span>
            <span><i className="mr-1.5 inline-block h-2.5 w-5 rounded-sm bg-char align-middle" />Formalización y cierre</span>
          </div>
        </Section>

        <Section id="tareas" title="Tareas con criterio de aceptación verificable"><Tareas /></Section>

        <Section id="validacion" alt title="Cuatro hipótesis y la UX deciden si el sistema sirve">
          <div className="overflow-x-auto rounded-md border bg-background">
            <Table>
              <TableHeader><TableRow><TableHead>Hipótesis</TableHead><TableHead>Métrica</TableHead><TableHead>Escenario</TableHead><TableHead>Umbral</TableHead></TableRow></TableHeader>
              <TableBody>{HIP.map((h) => <TableRow key={h[0]}><TableCell className="whitespace-nowrap font-semibold">{h[0]}</TableCell><TableCell>{h[1]}</TableCell><TableCell>{h[2]}</TableCell><TableCell className="whitespace-nowrap">{h[3]}</TableCell></TableRow>)}</TableBody>
            </Table>
          </div>
          <p className="mt-3 text-sm text-muted-foreground">Motivación citable: según Project Mayday 2021, el 68 % de los oficiales al mando no tenía la contabilidad en su poder al momento de un mayday.</p>
        </Section>

        <Section id="riesgos" title="Los riesgos más altos son el alcance y las autorizaciones">
          <div className="grid gap-[clamp(20px,3vw,44px)] lg:grid-cols-2">
            <div>
              <Matriz />
              <p className="mt-2 text-sm text-muted-foreground">Filas: probabilidad. Columnas: impacto.</p>
            </div>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader><TableRow><TableHead>Riesgo</TableHead><TableHead>Mitigación</TableHead><TableHead>Señal de alerta</TableHead></TableRow></TableHeader>
                <TableBody>{RIESGOS.map((r) => <TableRow key={r[0]}><TableCell className="font-semibold">{r[0]}</TableCell><TableCell>{r[3]}</TableCell><TableCell>{r[4]}</TableCell></TableRow>)}</TableBody>
              </Table>
            </div>
          </div>
        </Section>

        <Section id="pendientes" alt title="Quedan cuatro pendientes, ninguno bloquea la Fase 1">
          <div className="grid gap-[clamp(20px,3vw,44px)] lg:grid-cols-2">
            <ul className="list-disc space-y-1.5 pl-5">{PENDIENTES.map((p) => <li key={p}>{p}</li>)}</ul>
            <div>
              <h3 className="mb-2 text-[22px] font-bold">Instrucciones para agentes de coding</h3>
              <ul className="list-disc space-y-1.5 pl-5">{AGENTES.map((p) => <li key={p}>{p}</li>)}</ul>
              <Copiar />
            </div>
          </div>
        </Section>

        <Section id="referencias" title="Referencias consultadas (26-11-2026)">
          <ul className="grid list-disc gap-x-10 gap-y-1.5 pl-5 md:grid-cols-2">
            {REFS.map(([t, h]) => <li key={h}><a href={h} className="text-primary underline-offset-2 hover:underline">{t}</a></li>)}
          </ul>
        </Section>
      </main>

      <footer className="border-t px-[max(5vw,16px)] py-8 text-sm text-muted-foreground">
        <div className="mx-auto max-w-[1240px]">Plan de desarrollo, versión de trabajo. Las etiquetas indican la confianza de cada afirmación: verificado con fuente, inferencia propia, evidencia limitada o por verificar.</div>
      </footer>
    </>
  )
}
