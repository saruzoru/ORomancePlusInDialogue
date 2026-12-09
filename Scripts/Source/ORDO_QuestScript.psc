; SPDX-License-Identifier: GPL-3.0-only
; Copyright (C) 2026 Saruzoru
; Parts adapted from ORomance Plus by Sranger (GPL-3.0), based on ORomance by Sairion.

Scriptname ORDO_QuestScript extends Quest

Actor PendingTarget = None
Int RetryCount = 0

Function QueueOpenFor(Actor akTarget)
    if akTarget == None
        return
    endif

    PendingTarget = akTarget
    RetryCount = 0
    RegisterForMenu("Dialogue Menu")
    RegisterForSingleUpdate(0.1)
EndFunction

Event OnMenuClose(String asMenuName)
    if asMenuName != "Dialogue Menu"
        return
    endif
    TryOpenPending()
EndEvent

Event OnUpdate()
    if PendingTarget == None
        return
    endif

    if UI.IsMenuOpen("Dialogue Menu")
        RetryCount += 1
        if RetryCount < 50
            RegisterForSingleUpdate(0.1)
        else
            PendingTarget = None
            UnregisterForMenu("Dialogue Menu")
        endif
        return
    endif

    TryOpenPending()
EndEvent

Function TryOpenPending()
    Actor target = PendingTarget
    if target == None
        return
    endif
    PendingTarget = None
    UnregisterForMenu("Dialogue Menu")
    UnregisterForUpdate()

    Utility.Wait(0.1)

    Int menuWait = 0
    while UI.IsMenuOpen("Dialogue Menu") && menuWait < 20
        Utility.WaitMenuMode(0.05)
        menuWait += 1
    endwhile

    OpenORomanceFor(target)
EndFunction

Function OpenORomanceFor(Actor target)
    if target == None
        return
    endif

    Quest orQuest = Game.GetFormFromFile(0x000800, "ORomance.esp") as Quest
    if orQuest == None
        return
    endif

    ORomanceScript orScript = orQuest as ORomanceScript
    if orScript == None
        return
    endif

    OUIScript oui = orScript.OUI
    if oui == None
        oui = orQuest as OUIScript
    endif
    if oui == None
        return
    endif

    ORomanceOStimScript bridge = orScript.bridge
    if bridge != None
        if ORomanceScript.MenuOpen() || oui.UIOpen || (bridge.AnimationRunning() && bridge.isPlayerInvolved())
            return
        endif
    else
        if ORomanceScript.MenuOpen() || oui.UIOpen
            return
        endif
    endif

    Keyword npcKeyword = Game.GetFormFromFile(0x00013794, "Skyrim.esm") as Keyword
    if target.IsInCombat() || target.IsChild() || target.IsDead() || (npcKeyword != None && !target.GetRace().HasKeyword(npcKeyword))
        return
    endif

    GlobalVariable disableRandomKissGV = Game.GetFormFromFile(0x000BA8, "ORomancePlus.esp") as GlobalVariable
    if orScript.isPlayerPartner(target) && (orScript.getlikeStat(target) < 1) && disableRandomKissGV != None && disableRandomKissGV.GetValueInt() == 0
        if Utility.RandomInt(0, 100) <= 25
            Debug.Notification(target.GetDisplayName() + " wants a kiss!")
            orScript.kiss(target)
            return
        endif
    endif

    orScript.SeedIfNeeded(target)

    GlobalVariable importRelGV = Game.GetFormFromFile(0x000B4D, "ORomancePlus.esp") as GlobalVariable
    if importRelGV != None && importRelGV.GetValueInt() != 0
        if !orScript.isPlayerPartner(target)
            if target.GetRelationshipRank(Game.GetPlayer()) == 4
                orScript.setPlayerPartner(target, true)
                Debug.Notification("importing NPC as a boyfriend/girlfriend")
            endif
        endif
    endif

    oui.EnterDialogueWith(target)
EndFunction
