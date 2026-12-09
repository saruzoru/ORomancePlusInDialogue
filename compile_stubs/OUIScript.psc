; Compile-only declaration of the ORomance / ORomance Plus script interface (names and signatures, no code).
; Not shipped: the game uses the script from that mod.

ScriptName OUIScript Extends Quest

bool property UIOpen auto
actor property npc auto
actor property follower1 auto
actor property follower2 auto
actor property follower3 auto
actor property follower4 auto
Form property AmuletOfMara auto

Function EnterDialogueWith(actor act)
EndFunction

Function FireSuccessIncidcator(int type)
EndFunction

Function SayNo()
EndFunction

Function SetAsLongTermFollower(actor act, bool set, int alia = 1)
EndFunction

Function SetAsWaiting(actor act, bool set)
EndFunction

Function safeForWorkMode(Actor npc, bool kiss = false)
EndFunction
