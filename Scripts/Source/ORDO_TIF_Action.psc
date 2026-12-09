; SPDX-License-Identifier: GPL-3.0-or-later
; Copyright (C) 2026 Saruzoru

Scriptname ORDO_TIF_Action extends TopicInfo Hidden

Int Property ActionID Auto

Function Fragment_0(ObjectReference akSpeakerRef)
    Actor akSpeaker = akSpeakerRef as Actor
    if akSpeaker == None
        return
    endif
    ORDO_TreeScript tree = GetOwningQuest() as ORDO_TreeScript
    if tree != None
        tree.HandleTopicAction(akSpeaker, ActionID)
    endif
EndFunction
