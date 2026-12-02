// Mapa topográfico procedural para la presentación: un relieve inventado (dos cerros, una loma, un
// cauce que cruza y tres quebradas que bajan a él) convertido en curvas de nivel con marching squares.
// No es un lugar real; los mapas reales llegan en las escenas del software (MapLibre + PMTiles).

export const MAPA_ANCHO = 1000;
export const MAPA_ALTO = 560;

export interface Topografia {
  /** Curvas de nivel intermedias (un solo path). */
  curvas: string;
  /** Curvas maestras: una de cada cinco, más marcadas. */
  maestras: string;
  /** Cauce principal (permanente). */
  cauce: string;
  /** Quebradas estacionales (se dibujan punteadas). */
  quebradas: string[];
  /** Cada curva por separado, para animarlas una a una. */
  lineas: { d: string; maestra: boolean }[];
}

type P = [number, number];

const PASO = 5; // lado de la celda de la grilla, en unidades del mapa
const NIVELES = 30;

const CAUCE: P[] = [
  [1040, 40], [930, 120], [850, 230], [720, 320], [600, 385], [470, 440], [300, 490], [120, 530], [-40, 575],
];
const QUEBRADAS: P[][] = [
  [[330, 70], [400, 180], [470, 300], [540, 412]],
  [[700, 40], [730, 140], [765, 225], [790, 272]],
  [[150, 250], [210, 350], [255, 430], [300, 490]],
];

// ---------- ruido determinista (siempre el mismo relieve) ----------
function hash(i: number, j: number): number {
  let h = Math.imul(i, 374761393) ^ Math.imul(j, 668265263);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}
function ruido(x: number, y: number): number {
  const i = Math.floor(x), j = Math.floor(y);
  const fx = x - i, fy = y - j;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
  const a = hash(i, j), b = hash(i + 1, j), c = hash(i, j + 1), d = hash(i + 1, j + 1);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}
function fbm(x: number, y: number): number {
  let s = 0, amp = 0.5, f = 1;
  for (let o = 0; o < 4; o++) {
    s += amp * (ruido(x * f, y * f) - 0.5);
    f *= 2.03;
    amp *= 0.5;
  }
  return s;
}

// ---------- curvas suaves ----------
function catmullRom(pts: P[], n = 18): P[] {
  const out: P[] = [];
  for (let k = 0; k < pts.length - 1; k++) {
    const p0 = pts[Math.max(k - 1, 0)], p1 = pts[k], p2 = pts[k + 1], p3 = pts[Math.min(k + 2, pts.length - 1)];
    for (let s = 0; s < n; s++) {
      const t = s / n, t2 = t * t, t3 = t2 * t;
      const c = (i: 0 | 1) =>
        0.5 * (2 * p1[i] + (-p0[i] + p2[i]) * t + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2 + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3);
      out.push([c(0), c(1)]);
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}
const aPath = (pts: P[]) => 'M' + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join('L');

// ---------- relieve ----------
function gauss(x: number, y: number, cx: number, cy: number, sx: number, sy: number): number {
  const dx = (x - cx) / sx, dy = (y - cy) / sy;
  return Math.exp(-(dx * dx + dy * dy));
}

function construirAltura(cauce: P[], quebradas: P[][]) {
  return (x: number, y: number): number => {
    let h =
      1.0 * gauss(x, y, 380, 230, 200, 150) +
      0.75 * gauss(x, y, 730, 140, 150, 110) +
      0.4 * gauss(x, y, 560, 300, 260, 90) +
      0.38 * gauss(x, y, 900, 470, 120, 90) +
      0.3 * gauss(x, y, 110, 130, 160, 120) +
      0.25 * gauss(x, y, 200, 520, 140, 60) +
      0.28 * fbm(x / 110, y / 110) +
      0.05 * fbm(x / 30, y / 30);

    let dc = Infinity;
    for (const [px, py] of cauce) dc = Math.min(dc, (x - px) ** 2 + (y - py) ** 2);
    dc = Math.sqrt(dc);
    h -= 0.55 * Math.exp(-((dc / 30) ** 2)) + 0.22 * Math.exp(-((dc / 130) ** 2));

    for (const q of quebradas) {
      let dq = Infinity, idx = 0;
      for (let k = 0; k < q.length; k++) {
        const d = (x - q[k][0]) ** 2 + (y - q[k][1]) ** 2;
        if (d < dq) { dq = d; idx = k; }
      }
      const avance = idx / (q.length - 1); // más profunda hacia la desembocadura
      h -= 0.2 * (0.3 + 0.7 * avance) * Math.exp(-(dq / 14 ** 2));
    }
    return h;
  };
}

// ---------- marching squares ----------
type Seg = [number, number, number, number];

function encadenar(segs: Seg[]): string[] {
  const clave = (x: number, y: number) => `${Math.round(x * 10)},${Math.round(y * 10)}`;
  const porPunto = new Map<string, number[]>();
  segs.forEach((s, i) => {
    for (const k of [clave(s[0], s[1]), clave(s[2], s[3])]) {
      const l = porPunto.get(k);
      if (l) l.push(i);
      else porPunto.set(k, [i]);
    }
  });
  const usado = new Uint8Array(segs.length);
  const lineas: string[] = [];
  for (let i = 0; i < segs.length; i++) {
    if (usado[i]) continue;
    usado[i] = 1;
    const linea: P[] = [[segs[i][0], segs[i][1]], [segs[i][2], segs[i][3]]];
    for (const adelante of [true, false]) {
      for (;;) {
        const p = adelante ? linea[linea.length - 1] : linea[0];
        const kp = clave(p[0], p[1]);
        const sig = (porPunto.get(kp) ?? []).find((c) => !usado[c]);
        if (sig === undefined) break;
        usado[sig] = 1;
        const s = segs[sig];
        const otro: P = clave(s[0], s[1]) === kp ? [s[2], s[3]] : [s[0], s[1]];
        if (adelante) linea.push(otro);
        else linea.unshift(otro);
      }
    }
    lineas.push(aPath(linea));
  }
  return lineas;
}

function curvasDeNivel(v: Float32Array, nx: number, ny: number, nivel: number): Seg[] {
  const segs: Seg[] = [];
  // Interpolación siempre de izquierda a derecha o de arriba abajo, para que dos celdas vecinas
  // calculen exactamente el mismo punto en el borde que comparten (así las líneas se encadenan).
  const lerp = (x0: number, y0: number, a: number, x1: number, y1: number, b: number): P => {
    const t = (nivel - a) / (b - a);
    return [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t];
  };
  for (let j = 0; j < ny - 1; j++) {
    for (let i = 0; i < nx - 1; i++) {
      const tl = v[j * nx + i], tr = v[j * nx + i + 1], bl = v[(j + 1) * nx + i], br = v[(j + 1) * nx + i + 1];
      const caso = (tl > nivel ? 8 : 0) | (tr > nivel ? 4 : 0) | (br > nivel ? 2 : 0) | (bl > nivel ? 1 : 0);
      if (caso === 0 || caso === 15) continue;
      const x = i * PASO, y = j * PASO, X = x + PASO, Y = y + PASO;
      const arriba = () => lerp(x, y, tl, X, y, tr);
      const abajo = () => lerp(x, Y, bl, X, Y, br);
      const izq = () => lerp(x, y, tl, x, Y, bl);
      const der = () => lerp(X, y, tr, X, Y, br);
      const add = (a: P, b: P) => segs.push([a[0], a[1], b[0], b[1]]);
      switch (caso) {
        case 1: case 14: add(izq(), abajo()); break;
        case 2: case 13: add(abajo(), der()); break;
        case 3: case 12: add(izq(), der()); break;
        case 4: case 11: add(arriba(), der()); break;
        case 6: case 9: add(arriba(), abajo()); break;
        case 7: case 8: add(izq(), arriba()); break;
        case 5: add(izq(), abajo()); add(arriba(), der()); break;
        case 10: add(izq(), arriba()); add(abajo(), der()); break;
      }
    }
  }
  return segs;
}

let cache: Topografia | null = null;

export function topografia(): Topografia {
  if (cache) return cache;
  const cauce = catmullRom(CAUCE, 20);
  const quebradas = QUEBRADAS.map((q) => catmullRom(q, 16));
  const altura = construirAltura(cauce, quebradas);

  const nx = MAPA_ANCHO / PASO + 1, ny = MAPA_ALTO / PASO + 1;
  const v = new Float32Array(nx * ny);
  let min = Infinity, max = -Infinity;
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      const h = altura(i * PASO, j * PASO);
      v[j * nx + i] = h;
      if (h < min) min = h;
      if (h > max) max = h;
    }
  }

  const paso = (max - min) / NIVELES;
  const intermedias: Seg[] = [], maestras: Seg[] = [];
  for (let k = 1; k < NIVELES; k++) {
    const segs = curvasDeNivel(v, nx, ny, min + k * paso);
    (k % 5 === 0 ? maestras : intermedias).push(...segs);
  }

  const lineasIntermedias = encadenar(intermedias);
  const lineasMaestras = encadenar(maestras);
  cache = {
    curvas: lineasIntermedias.join(''),
    maestras: lineasMaestras.join(''),
    cauce: aPath(cauce),
    quebradas: quebradas.map(aPath),
    lineas: [
      ...lineasIntermedias.map((d) => ({ d, maestra: false })),
      ...lineasMaestras.map((d) => ({ d, maestra: true })),
    ],
  };
  return cache;
}
