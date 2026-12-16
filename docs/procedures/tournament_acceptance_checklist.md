# Tournament acceptance checklist

- [ ] Indicator and scale identification recorded.
- [ ] Scale capacity and calibration status checked by authorized personnel.
- [ ] USB-to-RS-232 adapter model verified.
- [ ] Rover 5 internal terminals (`TXD`, `RXD`, `GND`) identified by a technician and cable continuity verified.
- [ ] Serial mode (`ot`), baud rate (`b`), output data (`dA`) and 8N1 verified and recorded.
- [ ] Operators trained not to hold the zero key (unit change) and not to tare during weigh-in.
- [ ] Federation's ONAC-backed calibration and seal done **after** the serial wiring; certificate filed.
- [ ] Federation confirmed in writing that the manual's commercial-use warning does not affect a sports weigh-in.
- [ ] Real raw frames captured and reviewed.
- [ ] Stable, motion, overload and underload states tested where safely applicable.
- [ ] Unit policy approved for the event.
- [ ] Ruleset source, version and effective date approved.
- [ ] Competitor lookup and duplicate prevention tested.
- [ ] Weigh-in confirmation and audit trail tested.
- [ ] Ruleset of the competition's association loaded, validated and approved; its `content_hash` and source recorded.
- [ ] Boundary test done on the approved ruleset (weights at, just below and just above each limit).
- [ ] Weigh-in window configured (opening and closing, UTC) and the head referee knows who may extend it.
- [ ] Station clocks compared and corrected before the weigh-in.
- [ ] Search tested with real registrations: document number, name with a typing mistake, name without accents, a homonym.
- [ ] `JJWS_MOVE_UP_THRESHOLD` confirmed with the head referee.
- [ ] Guardian authorisations of this tournament received for every minor before weighing.
- [ ] Public display privacy reviewed.
- [ ] The same version was installed and tested on a Windows computer (COM port, drivers, permissions).
- [ ] `ruff check .`, `mypy` and `pytest` pass on the exact version being deployed.
- [ ] LAN offline/retry/idempotency tests passed.
- [ ] USB import/export integrity tests passed.
- [ ] Backup and restore successfully tested.
- [ ] Manual fallback procedure available.

Do not use JJWS for official tournament weighing until all applicable checks are complete and the organizer has accepted the system.
