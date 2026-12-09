; SPDX-License-Identifier: GPL-3.0-or-later
; Copyright (C) 2026 Saruzoru

Scriptname ORDO_PlayerAliasScript extends ReferenceAlias

Event OnInit()
    NotifyOwner()
EndEvent

Event OnPlayerLoadGame()
    NotifyOwner()
EndEvent

Function NotifyOwner()
    ORDO_TreeScript tree = GetOwningQuest() as ORDO_TreeScript
    if tree != None
        tree.OnGameLoaded()
    endif
EndFunction
