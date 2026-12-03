from serial.tools import list_ports

for item in list_ports.comports():
    print(f"{item.device}: {item.description}")
