"""Constants from the user-supplied TEK Rover 5 manual.

Confirm every assumption against real captured frames before tournament use.
"""
FRAME_LENGTH = 14
START_BYTE = ord(">")
CR_BYTE = 0x0D
LF_BYTE = 0x0A

VALID_STATUSES = {"S", "M", "O", "U"}
VALID_WEIGHT_TYPES = {"G", "N"}

# Preserve the device's exact unit token. Some listed codes require confirmation.
DOCUMENTED_UNIT_CODES = {"kg", "g", "t", "oz", "lb", "kl", "UN", "% ", "N ", "kN"}
