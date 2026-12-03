# Rover 5 serial setup checklist

Manual-derived interface settings:

- Interface: RS-232.
- Baud rates documented: 1200, 2400, 4800, 9600 bit/s.
- Data format: 8N1.
- Modes: DIS, CONT, rEq.
- Initial test mode: CONT.

## DB9 safety

Do not infer signal assignment from connector gender. The common DTE DB9 assignment is pin 2 RXD, pin 3 TXD and pin 5 signal ground, but the Rover 5's role and actual pinout must be confirmed independently.

Before connecting:
1. Identify the exact adapter model and confirm it is USB-to-RS-232, not USB-to-TTL.
2. Obtain the Rover 5 pinout from the manual or manufacturer/qualified technician.
3. Verify cable continuity with the equipment disconnected.
4. Confirm signal ground and TX/RX direction.
5. Do not short unknown pins or apply external voltage.
6. Do not alter calibration or capacity settings.

## Baud-rate test sequence

Test only supported rates and document the result: 9600, 4800, 2400, 1200. Keep 8N1 constant. Confirm the indicator's configured value rather than assuming the first rate is correct.
