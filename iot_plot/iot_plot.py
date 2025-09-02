import sys
import paho.mqtt.client as mqtt
import ssl
import matplotlib.pyplot as plt
from threading import Timer
from datetime import datetime
import json
from matplotlib.widgets import Button

class iot_example:
    def __init__(self):
        self.client = mqtt.Client()
        self.client.on_connect = self._on_connect
        self.client.on_log = self._on_log
        self.client.on_message = self._on_message

        # TLS (port 8883)
        self.client.tls_set_context(ssl.SSLContext(ssl.PROTOCOL_TLSv1_2))
        self.client.username_pw_set('iotlesson', 'iotlesson123456!')

        self._prepare_graph_window()
        print('Class is Created')

    def start(self):
        self.client.connect('kube.cs.uowm.gr', 8883)
        self.client.loop_start()
        print('Starting')
        plt.show()  # blocks until window closes
        # όταν κλείσει το παράθυρο, φρόντισε να σταματήσουν όλα
        self.finishing = True
        self.client.loop_stop()
        self.client.disconnect()

    def _on_connect(self, client, userdata, flags, rc):
        print("Client connected (rc=", rc, ")")
        client.subscribe(
            'iotlesson_eventbus/grafeio113/out/'
            'ZWave_8_Metered_Wall_Plug_Switch_on_desk_Electric_meter_kWh/state'
        )

    def _on_log(self, client, userdata, buf):
        print('log:', buf)

    def _on_message(self, client, userdata, msg):
        payload = msg.payload.decode('utf-8', errors='ignore')
        print(f"Received on {msg.topic}: {payload}")
        try:
            self._add_value_to_plot(payload)
        except Exception as e:
            print(f"Error processing message: {e}")

    def _prepare_graph_window(self):
        plt.rcParams['toolbar'] = 'None'
        self.ax = plt.subplot(111)
        self.dataX, self.dataY = [], []
        self.lineplot, = self.ax.plot(self.dataX, self.dataY, linestyle='--', marker='o')
        self.ax.set_title("Live Power (W)")
        self.ax.set_xlabel("Time")
        self.ax.set_ylabel("Watt")

        # on close: κάλεσε disconnect συμβατό με event arg
        self.ax.figure.canvas.mpl_connect('close_event', self.disconnect)

        self.finishing = False
        self._setup_buttons()
        self._my_timer()

    def _setup_buttons(self):
        ax_on = plt.axes([0.05, 0.05, 0.1, 0.06])
        self.b_on = Button(ax_on, 'ON')
        ax_off = plt.axes([0.20, 0.05, 0.1, 0.06])
        self.b_off = Button(ax_off, 'OFF')

        self.state_field = self.ax.text(0.5, 0.9, 'STATE: ON', transform=self.ax.transAxes)

        self.b_on.on_clicked(self._button_on_clicked)
        self.b_off.on_clicked(self._button_off_clicked)

    def _button_on_clicked(self, event):
        topic = ('iotlesson_eventbus/grafeio113/in/'
                 'ZWave_8_Metered_Wall_Plug_Switch_on_desk_Switch/command')
        self.client.publish(topic, 'ON')
        self.state_field.set_text('STATE: ON')
        plt.draw()

    def _button_off_clicked(self, event):
        topic = ('iotlesson_eventbus/grafeio113/in/'
                 'ZWave_8_Metered_Wall_Plug_Switch_on_desk_Switch/command')
        self.client.publish(topic, 'OFF')
        self.state_field.set_text('STATE: OFF')
        plt.draw()

    def _refresh_plot(self):
        if self.dataX and self.dataY:
            self.ax.set_xlim(self.dataX[0], self.dataX[-1])
            ymin, ymax = min(self.dataY), max(self.dataY)
            if ymin == ymax:
                ymin -= 1
                ymax += 1
            self.ax.set_ylim(ymin * 0.95, ymax * 1.05)
            self.lineplot.set_data(self.dataX, self.dataY)
        plt.draw()

    def _my_timer(self):
        if self.finishing:
            return
        Timer(1.0, self._my_timer).start()
        self._refresh_plot()

    def disconnect(self, *args):
        # κλήση από matplotlib close event ή manual
        self.finishing = True
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception:
            pass

    def _add_value_to_plot(self, value):
        try:
            if value.startswith("{") and value.endswith("}"):
                value_json = json.loads(value)
                timestamp = value_json.get("timestamp")
                watt = value_json.get("watt")
                if timestamp is not None and watt is not None:
                    self.dataX.append(datetime.fromisoformat(timestamp))
                    self.dataY.append(float(watt))
            else:
                self.dataX.append(datetime.now())
                self.dataY.append(float(value))
        except Exception as e:
            print(f"Error handling value: {e}")

if __name__ == "__main__":
    try:
        iot = iot_example()
        iot.start()
    except KeyboardInterrupt:
        print("Interrupted")
        try:
            iot.disconnect()
        except Exception:
            pass
        plt.close('all')
        sys.exit(0)
