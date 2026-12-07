import time
from jnius import autoclass, PythonJavaClass, java_method
from android.runnable import run_on_ui_thread

# Clases nativas de Android
PythonService = autoclass('org.kivy.android.PythonService')
Context = autoclass('android.content.Context')
WindowManager = autoclass('android.view.WindowManager')
LayoutParams = autoclass('android.view.WindowManager$LayoutParams')
PixelFormat = autoclass('android.graphics.PixelFormat')
Gravity = autoclass('android.view.Gravity')
Button = autoclass('android.widget.Button')
TextView = autoclass('android.widget.TextView')
LinearLayout = autoclass('android.widget.LinearLayout')
Intent = autoclass('android.content.Intent')
IntentFilter = autoclass('android.content.IntentFilter')
AudioManager = autoclass('android.media.AudioManager')
BatteryManager = autoclass('android.os.BatteryManager')
Settings = autoclass('android.provider.Settings')
BuildVersion = autoclass('android.os.Build$VERSION')

class OnClickListener(PythonJavaClass):
    __javainterfaces__ = ['android/view/View$OnClickListener']
    __javacontext__ = 'app'

    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    @java_method('(Landroid/view/View;)V')
    def onClick(self, v):
        self.callback()

class OverlayManager:
    def __init__(self):
        self.service = PythonService.mService
        self.wm = self.service.getSystemService(Context.WINDOW_SERVICE)
        self.floating_btn = None
        self.menu_layout = None
        self.menu_visible = False
        
        # Elementos de texto del panel de estado
        self.lbl_time = None
        self.lbl_bat = None
        self.lbl_temp = None
        self.lbl_vol = None
        self.lbl_brightness = None
        self.lbl_gamepad = None

    @run_on_ui_thread
    def show_floating_button(self):
        if self.floating_btn is not None:
            return

        window_type = LayoutParams.TYPE_APPLICATION_OVERLAY if BuildVersion.SDK_INT >= 26 else LayoutParams.TYPE_PHONE

        # Botón flotante principal (icono ⌂)
        self.floating_btn = Button(self.service)
        self.floating_btn.setText("⌂")
        self.floating_btn.setBackgroundColor(0xCC0AB9E6) # Cyan translúcido
        self.floating_btn.setTextColor(0xFFFFFFFF)

        btn_params = LayoutParams(
            110, 110,
            window_type,
            LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        )
        btn_params.gravity = Gravity.TOP | Gravity.LEFT
        btn_params.x = 20
        btn_params.y = 100

        self.floating_btn.setOnClickListener(OnClickListener(self.toggle_menu))
        self.wm.addView(self.floating_btn, btn_params)

    def toggle_menu(self):
        if self.menu_visible:
            self.hide_menu()
        else:
            self.show_menu()

    @run_on_ui_thread
    def show_menu(self):
        if self.menu_layout is not None:
            return

        window_type = LayoutParams.TYPE_APPLICATION_OVERLAY if BuildVersion.SDK_INT >= 26 else LayoutParams.TYPE_PHONE

        # Contenedor principal del Panel de Control
        self.menu_layout = LinearLayout(self.service)
        self.menu_layout.setOrientation(LinearLayout.VERTICAL)
        self.menu_layout.setBackgroundColor(0xEE1A1A24) # Fondo oscuro elegante

        # 1. Título y Estado del Sistema (Hora, Batería, Temperatura)
        self.lbl_time = self._add_label("🕒 Hora: --:--")
        self.lbl_bat = self._add_label("🔋 Batería: --%")
        self.lbl_temp = self._add_label("🌡️ Temperatura: --°C")
        self.lbl_vol = self._add_label("🔊 Volumen: --%")
        self.lbl_brightness = self._add_label("☀️ Brillo: --%")
        self.lbl_gamepad = self._add_label("🎮 Mando BT: No conectado")

        # Actualizar datos al abrir
        self.update_system_stats()

        # Separador / Botones de acción
        btn_home = Button(self.service)
        btn_home.setText("Volver al Launcher")
        btn_home.setTextColor(0xFFFFFFFF)
        btn_home.setBackgroundColor(0x00000000)
        btn_home.setOnClickListener(OnClickListener(self.return_to_launcher))
        self.menu_layout.addView(btn_home)

        btn_close = Button(self.service)
        btn_close.setText("Cerrar Overlay")
        btn_close.setTextColor(0xFFFF5555)
        btn_close.setBackgroundColor(0x00000000)
        btn_close.setOnClickListener(OnClickListener(self.stop_service))
        self.menu_layout.addView(btn_close)

        menu_params = LayoutParams(
            420, 380, # Ancho y alto ajustados para los datos
            window_type,
            LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        )
        menu_params.gravity = Gravity.TOP | Gravity.LEFT
        menu_params.x = 140
        menu_params.y = 100

        self.wm.addView(self.menu_layout, menu_params)
        self.menu_visible = True

    def _add_label(self, text):
        lbl = TextView(self.service)
        lbl.setText(text)
        lbl.setTextColor(0xFFFFFFFF)
        lbl.setTextSize(14)
        self.menu_layout.addView(lbl)
        return lbl

    def update_system_stats(self):
        try:
            import datetime
            # Hora actual
            now = datetime.datetime.now().strftime("%H:%M")
            if self.lbl_time:
                self.lbl_time.setText(f"🕒 Hora: {now}")

            # Batería del celular
            ifilter = IntentFilter(Intent.ACTION_BATTERY_CHANGED)
            bat_intent = self.service.registerReceiver(None, ifilter)
            if bat_intent:
                level = bat_intent.getIntExtra("level", -1)
                scale = bat_intent.getIntExtra("scale", -1)
                if level >= 0 and scale > 0:
                    pct = int((level / float(scale)) * 100)
                    self.lbl_bat.setText(f"🔋 Batería Celular: {pct}%")

                # Temperatura de la batería (Android la reporta en décimas de grado, ej: 325 = 32.5 °C)
                temp_raw = bat_intent.getIntExtra("temperature", 0)
                if temp_raw > 0:
                    temp_c = temp_raw / 10.0
                    self.lbl_temp.setText(f"🌡️ Temperatura: {temp_c}°C")

            # Volumen multimedia actual
            audio_mgr = self.service.getSystemService(Context.AUDIO_SERVICE)
            if audio_mgr:
                current_vol = audio_mgr.getStreamVolume(AudioManager.STREAM_MUSIC)
                max_vol = audio_mgr.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
                vol_pct = int((current_vol / max(1, max_vol)) * 100)
                self.lbl_vol.setText(f"🔊 Volumen: {vol_pct}%")

            # Brillo de pantalla (0 a 255)
            resolver = self.service.getContentResolver()
            brightness = Settings.System.getInt(resolver, Settings.System.SCREEN_BRIGHTNESS, 128)
            bright_pct = int((brightness / 255.0) * 100)
            if self.lbl_brightness:
                self.lbl_brightness.setText(f"☀️ Brillo: {bright_pct}%")

            # Estado básico de mandos Bluetooth conectados
            from jnius import autoclass
            BluetoothAdapter = autoclass('android.bluetooth.BluetoothAdapter')
            adapter = BluetoothAdapter.getDefaultAdapter()
            if adapter and adapter.isEnabled():
                paired_devices = adapter.getBondedDevices().toArray()
                gamepad_found = False
                for dev in paired_devices:
                    # Comprobación general por tipo de periférico Bluetooth
                    if dev.getBluetoothClass().getDeviceClass() in [1024, 1032, 1280]: # Clases de joystick/gamepad
                        gamepad_found = True
                        break
                if gamepad_found:
                    self.lbl_gamepad.setText("🎮 Mando BT: Conectado")
                else:
                    self.lbl_gamepad.setText("🎮 Mando BT: Sin info de batería")
        except Exception as e:
            print(f"Error actualizando estadísticas: {e}")

    @run_on_ui_thread
    def hide_menu(self):
        if self.menu_layout is not None:
            self.wm.removeView(self.menu_layout)
            self.menu_layout = None
        self.menu_visible = False

    def return_to_launcher(self):
        self.hide_menu()
        pm = self.service.getPackageManager()
        intent = pm.getLaunchIntentForPackage(self.service.getPackageName())
        if intent:
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT)
            self.service.startActivity(intent)

    def stop_service(self):
        self.hide_menu()
        if self.floating_btn is not None:
            self.wm.removeView(self.floating_btn)
            self.floating_btn = None
        self.service.stopSelf()

if __name__ == '__main__':
    overlay = OverlayManager()
    overlay.show_floating_button()
    while True:
        time.sleep(1)