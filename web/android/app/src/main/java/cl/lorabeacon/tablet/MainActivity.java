package cl.lorabeacon.tablet;

import android.Manifest;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.view.WindowManager;
import android.webkit.PermissionRequest;
import android.webkit.WebView;
import androidx.core.content.ContextCompat;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebChromeClient;
import java.util.Arrays;

/**
 * Actividad principal de la tablet Android (D40):
 * - Registra el plugin nativo LoraBeaconNativo (keep-awake + descubrimiento mDNS/NSD).
 * - Mantiene la pantalla encendida desde el arranque (FLAG_KEEP_SCREEN_ON).
 * - Habilita reproducción de audio Web Audio sin gesto previo (A20 / D40).
 * - Concede captura de video al WebView para el lector QR offline (getUserMedia + jsqr).
 */
public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(LoraBeaconNativoPlugin.class);
        super.onCreate(savedInstanceState);

        // Mantener la pantalla encendida en todo momento mientras la app esté visible (D40).
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        if (getBridge() == null || getBridge().getWebView() == null) {
            return;
        }

        WebView webView = getBridge().getWebView();
        // A20 / D40: permite sonar el beep de mayday sin toque previo en la tablet.
        webView.getSettings().setMediaPlaybackRequiresUserGesture(false);

        // Lector QR offline (getUserMedia): otorga captura de video si la app ya tiene CAMERA,
        // o delega al BridgeWebChromeClient para solicitar el permiso de sistema.
        webView.setWebChromeClient(
            new BridgeWebChromeClient(getBridge()) {
                @Override
                public void onPermissionRequest(final PermissionRequest request) {
                    boolean pideVideo = Arrays.asList(request.getResources()).contains(PermissionRequest.RESOURCE_VIDEO_CAPTURE);
                    boolean tieneCamara =
                        ContextCompat.checkSelfPermission(MainActivity.this, Manifest.permission.CAMERA) ==
                        PackageManager.PERMISSION_GRANTED;

                    if (pideVideo && tieneCamara && request.getResources().length == 1) {
                        runOnUiThread(() -> request.grant(request.getResources()));
                        return;
                    }
                    super.onPermissionRequest(request);
                }
            }
        );
    }
}
