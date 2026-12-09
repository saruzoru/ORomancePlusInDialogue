; Compile-only declaration of the ORomance / ORomance Plus script interface (names and signatures, no code).
; Not shipped: the game uses the script from that mod.

ScriptName ORomanceOStimScript Extends Quest

bool Function AnimationRunning()
    return false
EndFunction

bool Function isPlayerInvolved()
    return false
EndFunction

Function StartScene(Actor dom, Actor sub, Bool kiss = false, Int sexType = 1, Actor third = None)
EndFunction

Function StartMultipleActorsScene(Actor[] actors)
EndFunction
