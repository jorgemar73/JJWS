"""Weigh-in state machine (Module 06). NOT IMPLEMENTED YET.

Suggested states: IDLE, COMPETITOR_SELECTED, WAITING_FOR_STABLE_WEIGHT,
READY_FOR_OPERATOR_CONFIRMATION, ACCEPTED, NEEDS_REFEREE_DECISION, MOVED_UP, REJECTED, CANCELLED.

Constraints:
    * Transitions are an explicit table; any other transition raises.
    * ACCEPTED is reachable only from READY_FOR_OPERATOR_CONFIRMATION, which in turn requires
      an eligible reading (``jjws.weighing.weighing_service``) and an explicit operator action.
    * The verdict against the registered weight class comes from
      ``jjws.rules.weigh_in_verdict.check_declared_class``; ``OVER_NEEDS_REVIEW`` leads to
      NEEDS_REFEREE_DECISION, never to an automatic acceptance.
    * NEEDS_REFEREE_DECISION ends in ACCEPTED, MOVED_UP or a new attempt, always with a
      recorded reason and referee identity.
    * A minor without guardian authorisation for this tournament cannot leave COMPETITOR_SELECTED.
    * New attempts are accepted only while ``jjws.weighin.window.WeighInWindow`` is open.

Design notes: ``docs/weighin/near_limit_workflow.md``.
"""
