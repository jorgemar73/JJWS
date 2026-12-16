"""Server-Sent Events publisher for the public display (Module 07). NOT IMPLEMENTED YET.

SSE is one-way (server to browser), which is enough for the first release.

Constraints:
    * Payload contains only the approved display name, division/belt and stable weight.
    * Emit an explicit "stale" event when the scale disconnects so the screen never shows an
      old reading as current.
"""
