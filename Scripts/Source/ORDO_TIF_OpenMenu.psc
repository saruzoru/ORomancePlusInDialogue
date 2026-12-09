; SPDX-License-Identifier: GPL-3.0-or-later
; Copyright (C) 2026 Saruzoru

Scriptname ORDO_TIF_OpenMenu extends TopicInfo Hidden

Function Fragment_0(ObjectReference akSpeakerRef)
    Actor akSpeaker = akSpeakerRef as Actor
    if akSpeaker == None
        return
    endif
    ORDO_QuestScript questScript = GetOwningQuest() as ORDO_QuestScript
    if questScript != None
        questScript.QueueOpenFor(akSpeaker)
    endif
EndFunction
