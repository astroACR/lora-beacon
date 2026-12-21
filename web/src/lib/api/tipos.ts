// Contrato B4 tal como lo entrega el servidor (server/lora_beacon/api/entidades.py).
// La interfaz no calcula estados: el estado, las insignias, las alertas y los avisos vienen del
// motor (SW-CON-03). Las horas son ISO 8601 con desfase (hora local del servidor).

export type Perfil = 'ci' | 'ayudante_general' | 'operador_rf';
export type RolPantalla = 'principal' | 'secundaria';

export type EstadoBombero =
  | 'mayday'
  | 'cancelado_bombero'
  | 'inmovil'
  | 'termica'
  | 'sin_reporte'
  | 'bateria_baja'
  | 'ok'
  | 'sin_equipo'; // D93: personal nominal sin wearable (no cuenta como OK RF)

export type EstadoAlarma = 'activa' | 'reconocida' | 'cancelada';

export type ConfirmadoPor = 'radiofrecuencia' | 'visual' | 'companero' | 'otro'; // D31

export type MotivoDesenlace = 'sale_del_incidente' | 'error_de_enlace'; // D63

/** D80: la cuadrilla tiene menos de N_mín_cuadrilla integrantes (aviso, no bloquea). */
export interface AvisoMinimo {
  integrantes: number;
  minimo: number;
}

export type AvisoEnlace = 'sin_reporte' | 'bateria_baja' | 'sin_clave_gateway' | 'clave_gateway_sin_informar';

export interface Utm {
  zona: number;
  letra: string;
  este: number;
  norte: number;
}

export interface Posicion {
  lat: number;
  lon: number;
  alt_m: number | null;
  ts: string | null; // null: antigüedad desconocida (última posición del mayday, D67)
  utm: Utm;
}

interface EstadoNodo {
  estado: EstadoBombero; // D43
  insignias: EstadoBombero[];
  alimentacion_externa: boolean;
  primer_contacto: string | null;
  ultimo_contacto: string | null; // SIS-CON-01
  posicion: Posicion | null; // SIS-UBI-02 (A8)
  inmovil_desde: string | null;
  bat_pct: number | null;
  temp_c: number | null;
  modo: string | null; // SIS-CON-08
  estado_local: string | null;
  tiene_clave_gw: boolean | null;
  rssi: number | null;
  snr: number | null;
  hops: number | null;
  channel_utilization: number | null;
  air_util_tx: number | null;
}

export interface Cuerpo {
  nombre: string;
  sigla: string;
  comuna: string | null;
  region: string | null;
  color_institucional: string | null;
  zona_utm: '18S' | '19S' | 'auto';
}

export interface Oficialidad {
  id: number;
  cargo: string;
  ambito: 'comandancia' | 'compania';
  tipo: 'operativo' | 'administrativo';
  orden_mando: number;
  patron_clave_radial: string | null;
}

export interface Especialidad {
  id: number;
  nombre: string;
  abreviatura: string;
  mostrar_en_filtro: boolean;
}

export interface ErrorFilaXlsx {
  hoja: string;
  fila: number;
  campo: string;
  mensaje: string;
}

export interface ResultadoImportarCuerpo {
  valido: boolean;
  errores: ErrorFilaXlsx[];
  advertencias: string[];
  cuerpo: Cuerpo | null;
  resumen: {
    companias: number;
    oficialidad: number;
    especialidades: number;
    padron_total: number;
    padron_nuevos: number;
    padron_actualizados: number;
    padron_bajas_logicas: number;
  };
  aplicado?: boolean;
  seq?: number;
}

export interface Compania {
  id: number;
  codigo?: string;
  nombre: string;
  nombre_corto: string;
  color_hex: string;
  rango_inicio: number | null;
  rango_fin: number | null;
}

export interface VoluntarioPadron {
  numero_servicio: number;
  nombre: string;
  compania_id: number | null;
  compania_nombre: string | null;
  compania_nombre_corto: string | null;
  compania_color: string | null;
  rango: string;
  codigo_oficial: string | null;
  orden_mando: number;
  ambito_mando?: 'comandancia' | 'compania';
  especialidades: string[];
}

export interface SugerenciaServicio {
  numero_servicio: number;
  nombre: string;
}

export interface Bombero extends EstadoNodo {
  tipo: 'bombero';
  orden: number; // cuadrillas en el orden del CI (D57), líder primero
  bombero_id: number;
  nombre: string;
  dispositivo_id: string | null; // D93: null para personal nominal sin wearable
  node_id: number | null;
  node_id_texto: string | null;
  asignado_desde: string;
  cuadrilla_id: number | null;
  lider: boolean;
  desplegado_desde: string | null; // SIS-CON-05 (D56, D58)
  alerta_t_zona: boolean;
  hora_llegada: string | null; // D64, SIS-CON-04
  avisos_enlace: AvisoEnlace[];
  // Rediseño operativo CBP Peñaflor
  caracterizado: boolean;
  compania_id: number | null;
  compania_nombre: string | null;
  compania_nombre_corto: string | null;
  compania_color: string | null;
  numero_servicio: number | null;
  rango: string | null;
  codigo_oficial: string | null;
  orden_mando: number;
  ambito_mando?: 'comandancia' | 'compania';
  especialidades: string[];
  origen_caracterizacion: 'telemetria' | 'manual' | null;
  reinicio_sugerencia: SugerenciaServicio | null;
  conflicto_servicio: SugerenciaServicio | null;
}

export interface Cuadrilla {
  tipo: 'cuadrilla';
  id: number;
  nombre: string;
  orden: number;
  unidad_sci: string | null;
  tarea: string | null;
  lider_bombero_id: number | null;
  miembros: number[];
  desplegada_desde: string | null;
  alerta_t_zona: boolean; // "Rotar"
  // D93: coexistencia wearable individual, por cuadrilla y sin wearable
  sin_nominar?: number;
  con_wearable?: number;
  sin_wearable?: number;
  dotacion_total?: number;
  sin_tracking_rf?: boolean;
}

export interface Alarma {
  tipo: 'alarma';
  id: number;
  estado: EstadoAlarma;
  incidente_id: number | null; // null: llegó sin incidente abierto (D48)
  node_id: number;
  node_id_texto: string;
  mayday_id: number;
  dispositivo_id: string | null; // null: nodo no identificado (D47)
  bombero_id: number | null;
  nombre: string | null;
  cuadrilla: string | null;
  ultimo_usuario: string | null; // D63
  desenlazado: string | null;
  posicion: Posicion | null;
  ts_inicio: string;
  ts_ack: string | null;
  ack_por: Perfil | null;
  ts_cancelacion: string | null;
  cancelado_por: string | null;
  cuadrilla_dotacion?: number | null;
  cuadrilla_sin_wearable?: number;
  posible_reinicio_nodo?: boolean;
}

/** Pista automática de un nodo no identificado (D77): sugiere un cambio de node_id, no lo decide. */
export interface Pista {
  dispositivo_id: string;
  nombre: string | null; // bombero enlazado al equipo, si lo hay
  segundos_antes: number; // dejó de reportar esto antes del primer paquete del desconocido
  distancia_m: number | null;
}

export interface Nodo extends EstadoNodo {
  tipo: 'sin_enlazar' | 'no_identificado' | 'infra';
  dispositivo_id: string | null;
  tipo_dispositivo: 'wearable' | 'rit' | 'repetidor' | 'gateway' | null;
  node_id: number | null;
  node_id_texto: string | null;
  ajeno: boolean; // D77, solo no identificados: sección plegada; sus maydays nunca se ocultan
  pistas: Pista[]; // D77, solo no identificados
  posicion_fuente?: 'manual' | 'gnss' | null;
  posicion_gnss?: Posicion | null;
}

export interface Clima {
  tipo: 'clima';
  id: number;
  incidente_id: number | null;
  temp_c: number | null;
  humedad_pct: number | null;
  viento_kmh: number | null;
  viento_dir: string | null;
  observacion: string | null;
  fuente: string;
  ts_lectura: string;
  ts_registro: string;
  perfil: Perfil;
}

export interface Pm {
  tipo: 'pm';
  fuente: 'manual' | 'gateway_gnss';
  posicion: Posicion;
  posicion_gateway: Posicion | null;
  dispositivo_gateway: string | null;
  ts: string | null;
  perfil: Perfil | null;
}

export interface Incidente {
  tipo: 'incidente';
  id: number;
  nombre: string;
  tipo_incidente: string;
  inicio: string;
  modo_sombra: boolean; // SIS-SEG-01
  t_zona_min: number;
  t_rastro: string;
}

export interface Salud {
  tipo: 'salud';
  fuente: string | null;
  conectado: boolean; // enlace gateway–servidor (SIS-INT-03)
  desde: string | null;
}

// D112: un mayday que llegó dañado (truncado o sin id). Es una notificación, no una alarma.
export interface MaydayDanado {
  tipo: 'mayday_danado';
  node_id: number;
  node_id_texto: string;
  dispositivo_id: string | null;
  nombre: string | null;
  ts: string;
}

export type Entidad = Bombero | Cuadrilla | Alarma | Nodo | Incidente | Salud | Clima | Pm | MaydayDanado;

export interface HitoReproduccion {
  ts: string;
  tipo: string;
  etiqueta: string;
}

export interface BomberoReproduccion {
  bombero_id: number;
  nombre: string;
  dispositivo_id: string;
  cuadrilla: string | null;
  lider: boolean;
  estado: EstadoBombero;
  posicion: Posicion | null;
}

export interface InfraReproduccion {
  dispositivo_id: string;
  tipo_dispositivo: 'repetidor' | 'gateway';
  estado: EstadoBombero;
  bat_pct: number | null;
  alimentacion_externa: boolean;
  posicion: Posicion | null;
}

export interface AlarmaReproduccion {
  id: number;
  estado: EstadoAlarma;
  nombre: string;
  posicion: Posicion | null;
}

export interface CuadroReproduccion {
  ts: string;
  bomberos: BomberoReproduccion[];
  infraestructura: InfraReproduccion[];
  alarmas: AlarmaReproduccion[];
}

export interface RespuestaReproduccion {
  incidente: {
    id: number;
    nombre: string;
    tipo: string;
    inicio: string;
    fin: string;
    cerrado: boolean;
    modo_sombra: boolean;
    t_zona_min: number;
    t_rastro: string;
  };
  duracion_s: number;
  hitos: HitoReproduccion[];
  cuadros: CuadroReproduccion[];
  rastros: Record<string, [string, number, number][]>;
}

export interface ResumenIncidente {
  incidente: {
    id: number;
    nombre: string;
    tipo: string;
    inicio: string;
    fin: string | null;
    modo_sombra: boolean;
  };
  sci211: {
    bombero_id: number;
    nombre: string;
    rol: string;
    equipos: string;
    cuadrilla: string;
    hora_enlace: string;
    hora_llegada: string;
    hora_salida: string;
    ultima_posicion_utm: string;
    estado: string;
  }[];
  sci204: {
    cuadrilla_id: number;
    nombre: string;
    unidad_sci: string;
    lider: string;
    tarea: string;
    integrantes: string;
    cantidad_integrantes: number;
    despliegues: number;
    tiempo_desplegado: string;
    estado: string;
  }[];
}

export interface Parametros {
  t_latido_s: number;
  umbral_sin_reporte_s: number;
  b_baja_pct: number;
  u_term_c: number;
  u_canal_pct: number;
  n_bomberos: number;
  t_rastro_defecto: string;
  t_rastro_opciones: string[];
  t_zona_opciones_min: number[];
  n_min_cuadrilla: number; // D74; bajo el mínimo, aviso sin bloqueo (D80)
  zona_utm: number;
  hemisferio: string;
  pulso_sse_s: number;
  rssi_alerta_dbm?: number;
  modo_sombra_defecto?: boolean;
}

export interface Foto {
  seq: number;
  instancia: string;
  ahora: string | null;
  entidades: Record<string, Entidad>;
}

export interface RespuestaEstado extends Foto {
  demo: boolean;
  datos_simulados?: boolean;
  parametros: Parametros;
  pantallas_secundarias?: number;
  cuerpo?: Cuerpo | null;
  companias?: Compania[];
  oficialidad?: Oficialidad[];
  especialidades?: Especialidad[];
}

export interface Cambios {
  seq: number;
  instancia: string;
  ahora: string;
  upsert: Record<string, Entidad>;
  quitar: string[];
}

// D104: estado del procesador de paquetes del servidor (si no está activo: "contabilidad detenida").
export interface SaludProcesador {
  activo: boolean;
  pendientes: number;
  errores: number;
  reinicios: number;
  descartados_bd: number;
  ultimo_error: string | null;
}

export interface SaludServidor {
  ahora: string;
  procesador?: SaludProcesador;
  paquetes_descartados?: number; // D112: paquetes del puerto 300 que no se pudieron decodificar
}

export interface Pulso {
  seq: number;
  instancia: string;
  salud: SaludServidor;
  pantallas_secundarias?: number;
}

export interface EventoPantallas {
  pantallas_secundarias: number;
  clientes_sse: number;
}

/** Respuesta de GET /api/version (D40): valida compatibilidad del contrato B4 y expone URLs LAN. */
export interface RespuestaVersion {
  servicio: string;
  servidor: string;
  contrato_b4: number;
  urls_lan: string[];
  requiere_token_pm?: boolean;
  token_pm?: string;
}
