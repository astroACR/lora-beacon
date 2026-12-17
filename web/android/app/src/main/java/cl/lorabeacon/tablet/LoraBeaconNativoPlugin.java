package cl.lorabeacon.tablet;

import android.content.Context;
import android.net.nsd.NsdManager;
import android.net.nsd.NsdServiceInfo;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.view.WindowManager;
import androidx.appcompat.app.AppCompatActivity;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Plugin Capacitor nativo propio de LoRa Beacon (D40), sin dependencias externas ni descargas:
 * 1. Mantiene la pantalla encendida indefinidamente durante la operación (FLAG_KEEP_SCREEN_ON).
 * 2. Descubre el servidor local de la laptop por mDNS/NSD (_lorabeacon._tcp.).
 */
@CapacitorPlugin(name = "LoraBeaconNativo")
public class LoraBeaconNativoPlugin extends Plugin {

    private static final String TIPO_SERVICIO = "_lorabeacon._tcp.";
    private static final int TIMEOUT_DEFECTO_MS = 5000;
    private static final int TIMEOUT_MIN_MS = 1000;
    private static final int TIMEOUT_MAX_MS = 15000;

    @PluginMethod
    public void mantenerPantallaEncendida(PluginCall call) {
        final boolean activo = Boolean.TRUE.equals(call.getBoolean("activo", true));
        final AppCompatActivity activity = getActivity();
        if (activity == null) {
            call.reject("Actividad no disponible para ajustar la pantalla.");
            return;
        }
        activity.runOnUiThread(() -> {
            if (activo) {
                activity.getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            } else {
                activity.getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            }
            JSObject resultado = new JSObject();
            resultado.put("activo", activo);
            call.resolve(resultado);
        });
    }

    @PluginMethod
    @SuppressWarnings("deprecation")
    public void buscarServidor(PluginCall call) {
        final Context ctx = getContext();
        if (ctx == null) {
            call.reject("Contexto Android no disponible.");
            return;
        }

        final NsdManager nsdManager = (NsdManager) ctx.getSystemService(Context.NSD_SERVICE);
        if (nsdManager == null) {
            call.reject("NsdManager no disponible en esta tablet.");
            return;
        }

        int solicitado = call.getInt("timeoutMs", TIMEOUT_DEFECTO_MS);
        final int timeoutMs = Math.max(TIMEOUT_MIN_MS, Math.min(solicitado, TIMEOUT_MAX_MS));

        WifiManager.MulticastLock lockTmp = null;
        try {
            WifiManager wifi = (WifiManager) ctx.getApplicationContext().getSystemService(Context.WIFI_SERVICE);
            if (wifi != null) {
                lockTmp = wifi.createMulticastLock("lora_beacon_mdns");
                lockTmp.setReferenceCounted(false);
                lockTmp.acquire();
            }
        } catch (Exception ignored) {
            // Si el dispositivo restringe MulticastLock, se intenta NSD de todas formas.
        }
        final WifiManager.MulticastLock multicastLock = lockTmp;

        final Handler handler = new Handler(Looper.getMainLooper());
        final AtomicBoolean terminado = new AtomicBoolean(false);
        final AtomicBoolean resolviendo = new AtomicBoolean(false);
        final NsdManager.DiscoveryListener[] holder = new NsdManager.DiscoveryListener[1];
        final Object[] infoCbHolder = new Object[1];

        final Runnable liberar = () -> {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE && infoCbHolder[0] != null) {
                try {
                    nsdManager.unregisterServiceInfoCallback((NsdManager.ServiceInfoCallback) infoCbHolder[0]);
                } catch (Exception ignored) {
                    // Callback ya desregistrado.
                }
                infoCbHolder[0] = null;
            }
            if (holder[0] != null) {
                try {
                    nsdManager.stopServiceDiscovery(holder[0]);
                } catch (Exception ignored) {
                    // Ya detenido o nunca iniciado.
                }
            }
            if (multicastLock != null && multicastLock.isHeld()) {
                try {
                    multicastLock.release();
                } catch (Exception ignored) {
                    // Ignorar si ya fue liberado.
                }
            }
        };

        final Runnable porTiempo = () -> {
            if (terminado.compareAndSet(false, true)) {
                liberar.run();
                call.reject("No se encontró el servidor LoRa Beacon en la red WiFi local.");
            }
        };

        NsdManager.DiscoveryListener discoveryListener = new NsdManager.DiscoveryListener() {
            @Override
            public void onDiscoveryStarted(String regType) {
                // Esperando anuncio _lorabeacon._tcp.
            }

            @Override
            public void onServiceFound(NsdServiceInfo service) {
                if (terminado.get()) return;
                String tipo = service.getServiceType();
                if (tipo == null || !tipo.contains("_lorabeacon._tcp")) return;
                if (!resolviendo.compareAndSet(false, true)) return;

                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                    NsdManager.ServiceInfoCallback cb = new NsdManager.ServiceInfoCallback() {
                        @Override
                        public void onServiceInfoCallbackRegistrationFailed(int errorCode) {
                            resolviendo.set(false);
                        }

                        @Override
                        public void onServiceUpdated(NsdServiceInfo serviceInfo) {
                            List<InetAddress> hosts = serviceInfo.getHostAddresses();
                            int puerto = serviceInfo.getPort();
                            if (hosts == null || puerto <= 0) return;
                            String ipv4 = null;
                            for (InetAddress h : hosts) {
                                if (h instanceof Inet4Address) {
                                    String raw = h.getHostAddress();
                                    if (raw != null && !raw.isEmpty() && !raw.startsWith("127.")) {
                                        ipv4 = raw;
                                        break;
                                    }
                                }
                            }
                            if (ipv4 == null) return;
                            int pct = ipv4.indexOf('%');
                            if (pct > 0) ipv4 = ipv4.substring(0, pct);

                            if (terminado.compareAndSet(false, true)) {
                                handler.removeCallbacks(porTiempo);
                                liberar.run();
                                JSObject res = new JSObject();
                                res.put("url", "http://" + ipv4 + ":" + puerto);
                                res.put("host", ipv4);
                                res.put("puerto", puerto);
                                res.put("nombre", serviceInfo.getServiceName());
                                call.resolve(res);
                            }
                        }

                        @Override
                        public void onServiceLost() {
                            resolviendo.set(false);
                        }

                        @Override
                        public void onServiceInfoCallbackUnregistered() {
                            // Limpieza completada.
                        }
                    };
                    infoCbHolder[0] = cb;
                    nsdManager.registerServiceInfoCallback(service, ctx.getMainExecutor(), cb);
                    return;
                }

                nsdManager.resolveService(
                    service,
                    new NsdManager.ResolveListener() {
                        @Override
                        public void onResolveFailed(NsdServiceInfo serviceInfo, int errorCode) {
                            resolviendo.set(false);
                        }

                        @Override
                        public void onServiceResolved(NsdServiceInfo serviceInfo) {
                            InetAddress host = serviceInfo.getHost();
                            int puerto = serviceInfo.getPort();
                            if (host == null || puerto <= 0) {
                                resolviendo.set(false);
                                return;
                            }
                            if (!(host instanceof Inet4Address)) {
                                resolviendo.set(false);
                                return;
                            }
                            String ip = host.getHostAddress();
                            if (ip == null || ip.isEmpty() || ip.startsWith("127.")) {
                                resolviendo.set(false);
                                return;
                            }
                            int pct = ip.indexOf('%');
                            if (pct > 0) {
                                ip = ip.substring(0, pct);
                            }

                            if (terminado.compareAndSet(false, true)) {
                                handler.removeCallbacks(porTiempo);
                                liberar.run();
                                JSObject res = new JSObject();
                                res.put("url", "http://" + ip + ":" + puerto);
                                res.put("host", ip);
                                res.put("puerto", puerto);
                                res.put("nombre", serviceInfo.getServiceName());
                                call.resolve(res);
                            }
                        }
                    }
                );
            }

            @Override
            public void onServiceLost(NsdServiceInfo service) {
                // Sin acción necesaria durante búsqueda puntual.
            }

            @Override
            public void onDiscoveryStopped(String serviceType) {
                // Limpieza finalizada.
            }

            @Override
            public void onStartDiscoveryFailed(String serviceType, int errorCode) {
                if (terminado.compareAndSet(false, true)) {
                    handler.removeCallbacks(porTiempo);
                    liberar.run();
                    call.reject("No se pudo iniciar la búsqueda mDNS (código " + errorCode + ").");
                }
            }

            @Override
            public void onStopDiscoveryFailed(String serviceType, int errorCode) {
                // Sin acción.
            }
        };

        holder[0] = discoveryListener;
        handler.postDelayed(porTiempo, timeoutMs);

        try {
            nsdManager.discoverServices(TIPO_SERVICIO, NsdManager.PROTOCOL_DNS_SD, discoveryListener);
        } catch (Exception ex) {
            if (terminado.compareAndSet(false, true)) {
                handler.removeCallbacks(porTiempo);
                liberar.run();
                call.reject("Error al iniciar descubrimiento mDNS: " + ex.getMessage());
            }
        }
    }
}
