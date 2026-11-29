"""Removed on purpose.

The old hotkey capture listened to the keyboard in the background while the game
was running. Anti-cheat systems can treat that like a macro program, so it was
replaced by maple_agent.scan: take screenshots with Win + PrtScn while playing,
then read them after the game is closed.
"""
import sys

sys.exit("Use: python -m maple_agent.scan  (see README)")
