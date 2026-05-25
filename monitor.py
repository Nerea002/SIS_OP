# =========================================================
# Instalar:
# pip install pyqt5 psutil matplotlib pandas openpyxl
# =========================================================

import sys
import time
import psutil
import pandas as pd

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


# =========================================================
# CONFIGURACIÓN DE ALERTAS
# =========================================================

CPU_ALERT_LIMIT = 50.0
RAM_ALERT_LIMIT = 80.0
ALERT_COOLDOWN_SECONDS = 10.0


# =========================================================
# GRAFICA EN VIVO
# =========================================================

class LiveGraph(FigureCanvas):

    def __init__(self, title, color):
        self.fig = Figure(figsize=(5, 3), facecolor="#111827")
        self.ax = self.fig.add_subplot(111)

        super().__init__(self.fig)

        self.title = title
        self.color = color
        self.data = []

        self.ax.set_facecolor("#111827")
        self.ax.tick_params(colors="white")

        for spine in self.ax.spines.values():
            spine.set_color("#374151")

    def update_chart(self, value):
        self.data.append(value)

        if len(self.data) > 20:
            self.data.pop(0)

        self.ax.clear()

        self.ax.plot(
            self.data,
            color=self.color,
            linewidth=3
        )

        self.ax.fill_between(
            range(len(self.data)),
            self.data,
            color=self.color,
            alpha=0.2
        )

        self.ax.set_title(
            self.title,
            color="white",
            fontsize=12
        )

        self.ax.set_facecolor("#111827")
        self.ax.tick_params(colors="white")

        for spine in self.ax.spines.values():
            spine.set_color("#374151")

        self.draw_idle()


# =========================================================
# TARJETA DE ESTADISTICA
# =========================================================

class StatCard(QFrame):

    def __init__(self, title, color):
        super().__init__()

        self.setStyleSheet("""
            QFrame {
                background-color: #111827;
                border-radius: 20px;
                border: 1px solid #1F2937;
            }
        """)

        layout = QVBoxLayout()

        self.title = QLabel(title)
        self.title.setStyleSheet("""
            color: #9CA3AF;
            font-size: 14px;
        """)

        self.value = QLabel("0")
        self.value.setStyleSheet(f"""
            color: {color};
            font-size: 32px;
            font-weight: bold;
        """)

        layout.addWidget(self.title)
        layout.addWidget(self.value)

        self.setLayout(layout)


# =========================================================
# VENTANA PRINCIPAL
# =========================================================

class Dashboard(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Monitor de Procesos")
        self.resize(1600, 900)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #0B1120;
            }

            QLabel {
                color: white;
                font-family: Segoe UI;
            }

            QPushButton {
                background-color: #7C3AED;
                color: white;
                border-radius: 12px;
                padding: 10px;
                font-size: 14px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #8B5CF6;
            }

            QLineEdit {
                background-color: #111827;
                border: 1px solid #374151;
                border-radius: 10px;
                padding: 10px;
                color: white;
                font-size: 14px;
            }

            QTableWidget {
                background-color: #111827;
                border-radius: 15px;
                color: white;
                gridline-color: #1F2937;
                font-size: 13px;
            }

            QHeaderView::section {
                background-color: #1E293B;
                color: white;
                padding: 10px;
                border: none;
                font-weight: bold;
            }
        """)

        # =========================================================
        # VARIABLES DE ALERTAS
        # =========================================================

        self.alert_history = {}
        self.alert_is_open = False

        # =========================================================
        # LAYOUT PRINCIPAL
        # =========================================================

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout()

        title = QLabel("Dashboard")
        title.setStyleSheet("""
            font-size: 34px;
            font-weight: bold;
            color: white;
        """)

        main_layout.addWidget(title)

        # =========================================================
        # TARJETAS
        # =========================================================

        cards_layout = QHBoxLayout()

        self.cpu_card = StatCard("CPU", "#8B5CF6")
        self.ram_card = StatCard("RAM", "#3B82F6")
        self.download_card = StatCard("Download", "#06B6D4")
        self.upload_card = StatCard("Upload", "#A855F7")

        cards_layout.addWidget(self.cpu_card)
        cards_layout.addWidget(self.ram_card)
        cards_layout.addWidget(self.download_card)
        cards_layout.addWidget(self.upload_card)

        main_layout.addLayout(cards_layout)

        # =========================================================
        # GRAFICAS
        # =========================================================

        graph_layout = QHBoxLayout()

        self.cpu_graph = LiveGraph("Uso CPU", "#8B5CF6")
        self.ram_graph = LiveGraph("Uso RAM", "#3B82F6")
        self.net_graph = LiveGraph("Red KB/s", "#06B6D4")

        graph_layout.addWidget(self.cpu_graph)
        graph_layout.addWidget(self.ram_graph)
        graph_layout.addWidget(self.net_graph)

        main_layout.addLayout(graph_layout)

        # =========================================================
        # BUSCADOR
        # =========================================================

        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar proceso...")

        main_layout.addWidget(self.search)

        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.update_processes)

        self.search.textChanged.connect(
            lambda: self.search_timer.start(400)
        )

        # =========================================================
        # TABLA
        # =========================================================

        self.table = QTableWidget()
        self.table.setColumnCount(5)

        self.table.setHorizontalHeaderLabels([
            "PID",
            "Proceso",
            "CPU %",
            "RAM %",
            "Estado"
        ])

        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)

        main_layout.addWidget(self.table)

        # =========================================================
        # BOTONES
        # =========================================================

        button_layout = QHBoxLayout()

        self.kill_btn = QPushButton("Finalizar Proceso")
        self.export_btn = QPushButton("Exportar CSV")

        self.kill_btn.clicked.connect(self.kill_process)
        self.export_btn.clicked.connect(self.export_csv)

        button_layout.addWidget(self.kill_btn)
        button_layout.addWidget(self.export_btn)

        main_layout.addLayout(button_layout)

        central.setLayout(main_layout)

        # =========================================================
        # VARIABLES PARA RED
        # =========================================================

        self.last_net = psutil.net_io_counters()
        self.last_time = time.time()

        self.current_download_speed = 0
        self.current_upload_speed = 0

        # =========================================================
        # TIMERS OPTIMIZADOS
        # =========================================================

        self.dashboard_timer = QTimer()
        self.dashboard_timer.timeout.connect(self.refresh_dashboard)
        self.dashboard_timer.start(2000)

        self.process_timer = QTimer()
        self.process_timer.timeout.connect(self.update_processes)
        self.process_timer.start(5000)

        self.refresh_dashboard()
        self.update_processes()

    # =========================================================
    # REFRESH GENERAL
    # =========================================================

    def refresh_dashboard(self):
        self.update_cards()
        self.update_graphs()

    # =========================================================
    # TARJETAS
    # =========================================================

    def update_cards(self):
        cpu = psutil.cpu_percent(interval=None)
        ram = psutil.virtual_memory().percent

        self.cpu_card.value.setText(f"{cpu:.1f}%")
        self.ram_card.value.setText(f"{ram:.1f}%")

        current_net = psutil.net_io_counters()
        current_time = time.time()

        elapsed = current_time - self.last_time

        if elapsed <= 0:
            elapsed = 1

        down = (
            current_net.bytes_recv -
            self.last_net.bytes_recv
        ) / elapsed / 1024

        up = (
            current_net.bytes_sent -
            self.last_net.bytes_sent
        ) / elapsed / 1024

        self.current_download_speed = down
        self.current_upload_speed = up

        self.download_card.value.setText(f"{down:.1f} KB/s")
        self.upload_card.value.setText(f"{up:.1f} KB/s")

        self.last_net = current_net
        self.last_time = current_time

    # =========================================================
    # PROCESOS
    # =========================================================

    def update_processes(self):
        search_text = self.search.text().lower().strip()

        processes = []

        for proc in psutil.process_iter([
            "pid",
            "name",
            "cpu_percent",
            "memory_percent",
            "status"
        ]):

            try:
                pid = proc.info.get("pid")
                name = proc.info.get("name") or ""
                cpu_percent = float(proc.info.get("cpu_percent") or 0)
                ram_percent = float(proc.info.get("memory_percent") or 0)
                status = proc.info.get("status") or ""

                if search_text in name.lower():
                    processes.append([
                        pid,
                        name,
                        cpu_percent,
                        ram_percent,
                        status
                    ])

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess
            ):
                continue

            except Exception:
                continue

        processes.sort(
            key=lambda x: float(x[2] or 0),
            reverse=True
        )

        self.check_process_alerts(processes)

        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(len(processes))

        for row, process in enumerate(processes):

            for col, value in enumerate(process):

                if col == 2:
                    display_value = f"{float(value):.1f}%"
                elif col == 3:
                    display_value = f"{float(value):.2f}%"
                else:
                    display_value = str(value)

                item = QTableWidgetItem(display_value)

                if col == 2:
                    cpu = float(value or 0)

                    if cpu >= CPU_ALERT_LIMIT:
                        item.setForeground(QColor("#EF4444"))
                    else:
                        item.setForeground(QColor("#8B5CF6"))

                elif col == 3:
                    ram = float(value or 0)

                    if ram >= RAM_ALERT_LIMIT:
                        item.setForeground(QColor("#EF4444"))
                    else:
                        item.setForeground(QColor("#3B82F6"))

                else:
                    item.setForeground(QColor("white"))

                self.table.setItem(row, col, item)

        self.table.setUpdatesEnabled(True)

    # =========================================================
    # ALERTAS DE PROCESOS
    # =========================================================

    def check_process_alerts(self, processes):
        current_time = time.time()
        alert_messages = []

        for process in processes:
            pid = process[0]
            name = process[1]
            cpu = float(process[2] or 0)
            ram = float(process[3] or 0)

            cpu_alert_key = f"cpu_{pid}"
            ram_alert_key = f"ram_{pid}"

            last_cpu_alert = self.alert_history.get(cpu_alert_key, 0)
            last_ram_alert = self.alert_history.get(ram_alert_key, 0)

            if cpu >= CPU_ALERT_LIMIT:
                if current_time - last_cpu_alert >= ALERT_COOLDOWN_SECONDS:
                    alert_messages.append(
                        f"CPU alto: {name} | PID {pid} | {cpu:.1f}%"
                    )
                    self.alert_history[cpu_alert_key] = current_time

            if ram >= RAM_ALERT_LIMIT:
                if current_time - last_ram_alert >= ALERT_COOLDOWN_SECONDS:
                    alert_messages.append(
                        f"RAM alta: {name} | PID {pid} | {ram:.2f}%"
                    )
                    self.alert_history[ram_alert_key] = current_time

        if alert_messages:
            self.show_resource_alert(alert_messages)

    def show_resource_alert(self, alert_messages):
        if self.alert_is_open:
            return

        self.alert_is_open = True

        message = "\n".join(alert_messages[:10])

        if len(alert_messages) > 10:
            message += f"\n\nY {len(alert_messages) - 10} alertas más..."

        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Warning)
        msg_box.setWindowTitle("Alerta de consumo alto")
        msg_box.setText(message)
        msg_box.setStandardButtons(QMessageBox.Ok)

        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #F9FAFB;
            }

            QMessageBox QLabel {
                color: #111827;
                font-size: 13px;
                font-family: Segoe UI;
            }

            QMessageBox QPushButton {
                background-color: #7C3AED;
                color: white;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: bold;
                min-width: 70px;
            }

            QMessageBox QPushButton:hover {
                background-color: #8B5CF6;
            }
        """)

        msg_box.exec_()

        self.alert_is_open = False

    # =========================================================
    # GRAFICAS
    # =========================================================

    def update_graphs(self):
        cpu = psutil.cpu_percent(interval=None)
        ram = psutil.virtual_memory().percent

        total_net_speed = self.current_download_speed + self.current_upload_speed

        self.cpu_graph.update_chart(cpu)
        self.ram_graph.update_chart(ram)
        self.net_graph.update_chart(total_net_speed)

    # =========================================================
    # FINALIZAR PROCESO
    # =========================================================

    def kill_process(self):
        selected_row = self.table.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self,
                "Error",
                "Selecciona un proceso"
            )
            return

        pid_item = self.table.item(selected_row, 0)

        if not pid_item:
            QMessageBox.warning(
                self,
                "Error",
                "No se pudo obtener el PID"
            )
            return

        pid = int(pid_item.text())

        try:
            process = psutil.Process(pid)
            process.terminate()

            QMessageBox.information(
                self,
                "Éxito",
                f"Proceso {pid} finalizado"
            )

            self.update_processes()

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                str(e)
            )

    # =========================================================
    # EXPORTAR CSV
    # =========================================================

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar CSV",
            "",
            "CSV Files (*.csv)"
        )

        if not path:
            return

        data = []

        for row in range(self.table.rowCount()):
            row_data = []

            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)

                if item:
                    row_data.append(item.text())
                else:
                    row_data.append("")

            data.append(row_data)

        df = pd.DataFrame(data, columns=[
            "PID",
            "Proceso",
            "CPU %",
            "RAM %",
            "Estado"
        ])

        df.to_csv(path, index=False, encoding="utf-8-sig")

        QMessageBox.information(
            self,
            "Exportado",
            "CSV exportado correctamente"
        )


# =========================================================
# EJECUTAR APP
# =========================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = Dashboard()
    window.show()

    sys.exit(app.exec_())