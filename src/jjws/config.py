"""Central application configuration.

Environment variables may override these development defaults.
Never put passwords or production secrets in this file.
"""
import os

APP_NAME = "JJWS"
ENVIRONMENT = os.getenv("JJWS_ENV", "development")
DATABASE_URL = os.getenv("JJWS_DATABASE_URL", "sqlite:///data/database/jjws.db")
SERIAL_PORT = os.getenv("JJWS_SERIAL_PORT", "/dev/ttyUSB0")
SERIAL_BAUDRATE = int(os.getenv("JJWS_SERIAL_BAUDRATE", "9600"))
SERIAL_BYTESIZE = 8
SERIAL_PARITY = "N"
SERIAL_STOPBITS = 1
SERIAL_TIMEOUT = 0.5
