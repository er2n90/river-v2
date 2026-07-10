import gi
import time
import subprocess
import os

gi.require_version('Gtk', '3.0')
gi.require_version('GtkLayerShell', '0.1')
from gi.repository import Gtk, Gdk, GLib, GtkLayerShell

class TransparentWaybar(Gtk.Window):
    def __init__(self, monitor):
        super().__init__()

        # 1. Wayland Layer Shell Initialization
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.TOP)
        GtkLayerShell.auto_exclusive_zone_enable(self)

        # Explicitly assign this window to a specific monitor
        GtkLayerShell.set_monitor(self, monitor)

        # Snap layout to the top of the display
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)

        # Enable Alpha Channel for absolute transparency
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual and screen.is_composited():
            self.set_visual(visual)

        # 2. Layout Distribution
        main_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.add(main_box)

        left_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        center_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        right_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)

        main_box.pack_start(left_box, False, False, 0)
        main_box.pack_start(center_box, True, False, 0) 
        main_box.pack_end(right_box, False, False, 0)

        # 3. Widgets Creation
        self.river_label = Gtk.Label(label="🌀 River")
        self.river_label.set_name("river-module")
        left_box.pack_start(self.river_label, False, False, 0)

        self.clock_label = Gtk.Label()
        self.clock_label.set_name("clock-module")
        center_box.pack_start(self.clock_label, True, True, 0)

        self.wifi_label = Gtk.Label()
        self.wifi_label.set_name("wifi-module")
        
        self.sound_label = Gtk.Label()
        self.sound_label.set_name("sound-module")

        self.battery_label = Gtk.Label()
        self.battery_label.set_name("battery-module")

        right_box.pack_start(self.wifi_label, False, False, 0)
        right_box.pack_start(self.sound_label, False, False, 0)
        right_box.pack_start(self.battery_label, False, False, 0)

        # 4. Start Loops to Update Modules
        GLib.timeout_add_seconds(1, self.update_clock)
        GLib.timeout_add_seconds(3, self.update_system_stats)
        
        self.update_clock()
        self.update_system_stats()

        # 5. Styling
        self.apply_css()
        self.show_all()

    # --- DATA POLLERS ---
    def update_clock(self):
        os.environ['LC_TIME'] = 'tr_TR.UTF-8'
        time_str = time.strftime("%H:%M:%S - %A")
        self.clock_label.set_text(f"🕒 {time_str}")
        return True

    def update_system_stats(self):
        # Battery Status (Auto-detects BATx and forces 100% when full)
        try:
            power_supplies = os.listdir("/sys/class/power_supply")
            bat_dir = [d for d in power_supplies if d.startswith("BAT")][0]
            
            with open(f"/sys/class/power_supply/{bat_dir}/capacity", "r") as f:
                cap = f.read().strip()
            with open(f"/sys/class/power_supply/{bat_dir}/status", "r") as f:
                status = f.read().strip()
            
            # If the system says it's Full or Charged, override the 99% quirk
            if status in ["Full", "Charged"] or int(cap) >= 99:
                # Optional: If it's plugged in and practically full, just show 100%
                if status in ["Full", "Charged", "Not charging"]:
                    cap = "100"

            icon = "⚡" if status == "Charging" else "🔋"
            self.battery_label.set_text(f"{icon} {cap}%")
        except (FileNotFoundError, IndexError, ValueError):
            self.battery_label.set_text("🔋 No Batt")
        # Wi-Fi Status
        try:
            interface = os.listdir('/sys/class/net')
            wlan = [i for i in interface if i.startswith('w')][0]
            ssid_output = subprocess.check_output(["iwgetid", wlan, "-r"], text=True, stderr=subprocess.DEVNULL).strip()
            self.wifi_label.set_text(f"  {ssid_output if ssid_output else 'Disconnected'}")
        except Exception:
            self.wifi_label.set_text("  Off")

        return True
    def apply_css(self):
        screen = Gdk.Screen.get_default()
        provider = Gtk.CssProvider()
        css = b"""
        window {
            background-color: rgba(0, 0, 0, 0); 
            margin: 0;
            padding: 0;
        }
        
        label {
            background-color: rgba(0, 0, 0, 0); 
            color: #ffffff;                     
            font-family: "JetBrainsMono Nerd Font", sans-serif;
            font-size: 14px;
            font-weight: bold;
            padding: 6px 12px;
            margin: 2px 4px;
            text-shadow: 0px 1px 2px rgba(255, 255, 255, 0.4); 
        }
        """
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

if __name__ == "__main__":
    # Get the default display manager
    display = Gdk.Display.get_default()
    n_monitors = display.get_n_monitors()

    # Track window references so garbage collection doesn't close them
    bars = []

    # Spawn a bar on every connected monitor detected by Wayland
    for i in range(n_monitors):
        monitor = display.get_monitor(i)
        win = TransparentWaybar(monitor)
        win.connect("destroy", Gtk.main_quit)
        bars.append(win)

    Gtk.main()
