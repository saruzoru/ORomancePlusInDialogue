; SPDX-License-Identifier: GPL-3.0-only
; Copyright (C) 2026 Saruzoru
; Parts adapted from ORomance Plus by Sranger (GPL-3.0), based on ORomance by Sairion.

Scriptname ORDO_TreeScript extends Quest

GlobalVariable Property G_DialogueMode Auto
GlobalVariable Property G_ShowChances Auto
GlobalVariable Property G_PlayVoices Auto
GlobalVariable Property G_MinRelRank Auto

GlobalVariable Property G_RootPage Auto
GlobalVariable Property G_RandomKiss Auto
GlobalVariable Property G_IsFollowed Auto
GlobalVariable Property G_IsProstitute Auto
GlobalVariable Property G_IsPartner Auto
GlobalVariable Property G_IsPlayerSpouse Auto
GlobalVariable Property G_ShowMarry Auto
GlobalVariable Property G_ShowMeal Auto
GlobalVariable Property G_ShowShopMoney Auto
GlobalVariable Property G_CanCompliment Auto

GlobalVariable Property G_CostMin Auto
GlobalVariable Property G_CostVaginal Auto
GlobalVariable Property G_CostHandjob Auto
GlobalVariable Property G_CostBlowjob Auto

GlobalVariable Property G_ChanceSeduce Auto
GlobalVariable Property G_ChanceKiss Auto
GlobalVariable Property G_ChanceAskOut Auto
GlobalVariable Property G_ChancePropose Auto
GlobalVariable Property G_ChanceInquire Auto

Actor PendingTarget = None
Int PendingAction = 0
Int RetryCount = 0

Actor ProstitutionActor = None
Int ProstitutionType = -1
Int ProstitutionCost = -1

Event OnInit()
    OnGameLoaded()
EndEvent

Function OnGameLoaded()
    RegisterForMenu("Dialogue Menu")
    RegisterForModEvent("ORDO_DelayedVoice", "OnDelayedVoice")
EndFunction

Event OnMenuOpen(String asMenuName)
    if asMenuName != "Dialogue Menu"
        return
    endif
    if G_DialogueMode == None || G_DialogueMode.GetValueInt() == 0
        return
    endif

    Actor target = Game.GetDialogueTarget() as Actor
    if target == None
        Utility.WaitMenuMode(0.05)
        target = Game.GetDialogueTarget() as Actor
    endif
    if target == None
        target = Game.GetCurrentCrosshairRef() as Actor
    endif
    if !IsEligibleNPC(target)
        return
    endif
    if !MeetsMinRelRank(target)
        return
    endif

    RefreshStateFor(target, true)
EndEvent

Event OnMenuClose(String asMenuName)
    if asMenuName != "Dialogue Menu"
        return
    endif
    if PendingTarget != None && PendingAction > 0
        TryRunPending()
    endif
EndEvent

Event OnUpdate()
    if PendingTarget == None || PendingAction <= 0
        return
    endif

    if UI.IsMenuOpen("Dialogue Menu")
        RetryCount += 1
        if RetryCount < 50
            RegisterForSingleUpdate(0.1)
        else
            PendingTarget = None
            PendingAction = 0
        endif
        return
    endif

    TryRunPending()
EndEvent

Function TryRunPending()
    Actor target = PendingTarget
    Int actionID = PendingAction
    if target == None || actionID <= 0
        PendingTarget = None
        PendingAction = 0
        return
    endif

    PendingTarget = None
    PendingAction = 0
    UnregisterForUpdate()

    Utility.Wait(0.1)

    Int menuWait = 0
    while UI.IsMenuOpen("Dialogue Menu") && menuWait < 20
        Utility.WaitMenuMode(0.05)
        menuWait += 1
    endwhile

    ExecutePostDialogueAction(target, actionID)
EndFunction

Event OnDelayedVoice(Form akTargetForm, Form akTopicForm, Bool abSayNo)
    Actor target = akTargetForm as Actor
    if target == None || target.IsDead()
        return
    endif

    ORomanceScript main = GetORomance()
    if main == None
        return
    endif
    OUIScript oui = GetOUI(main)
    if oui == None
        return
    endif

    ; Allow the silent "..." response to finish cleanly before playing reaction audio
    Utility.Wait(0.35)
    if target.IsDead()
        return
    endif

    oui.npc = target
    if abSayNo
        oui.SayNo()
    else
        Topic akTopic = akTopicForm as Topic
        if akTopic != None
            main.SayTopic(target, akTopic)
        endif
    endif
EndEvent

ORomanceScript Function GetORomance()
    Quest orQuest = Game.GetFormFromFile(0x000800, "ORomance.esp") as Quest
    if orQuest == None
        return None
    endif
    return orQuest as ORomanceScript
EndFunction

OUIScript Function GetOUI(ORomanceScript main)
    if main == None
        return None
    endif
    OUIScript oui = main.OUI
    if oui == None
        oui = (main as Quest) as OUIScript
    endif
    return oui
EndFunction

Bool Function IsEligibleNPC(Actor target)
    if target == None || target == Game.GetPlayer()
        return false
    endif
    if target.IsInCombat() || target.IsChild() || target.IsDead()
        return false
    endif
    Keyword npcKeyword = Game.GetFormFromFile(0x00013794, "Skyrim.esm") as Keyword
    if npcKeyword != None && !target.GetRace().HasKeyword(npcKeyword)
        return false
    endif
    return true
EndFunction

Int Function GetMinRelRank()
    GlobalVariable gv = G_MinRelRank
    if gv == None
        gv = Game.GetFormFromFile(0x000813, "ORomanceDialogueOpener.esp") as GlobalVariable
    endif
    if gv == None
        return 0
    endif
    return gv.GetValueInt()
EndFunction

Bool Function MeetsMinRelRank(Actor target)
    if target == None
        return false
    endif
    Int minRank = GetMinRelRank()
    if minRank <= 0
        return true
    endif
    return target.GetRelationshipRank(Game.GetPlayer()) >= minRank
EndFunction

Bool Function IsActorActiveFollower(Actor act)
    return act != None && !act.IsDead() && !act.IsDisabled()
EndFunction

Bool Function IsTargetSeductionFollower(OUIScript oui, Actor target)
    if oui == None || target == None
        return false
    endif
    return (target == oui.follower1 || target == oui.follower2 || target == oui.follower3 || target == oui.follower4)
EndFunction

Bool Function IsAnySeductionFollowerActive(OUIScript oui)
    if oui == None
        return false
    endif
    return IsActorActiveFollower(oui.follower1) || IsActorActiveFollower(oui.follower2) || IsActorActiveFollower(oui.follower3) || IsActorActiveFollower(oui.follower4)
EndFunction

Int Function FindFreeFollowerSlot(OUIScript oui, Actor target)
    if oui == None
        return 0
    endif
    if oui.follower1 == target
        return 1
    elseif oui.follower2 == target
        return 2
    elseif oui.follower3 == target
        return 3
    elseif oui.follower4 == target
        return 4
    endif

    if !IsActorActiveFollower(oui.follower1)
        return 1
    elseif !IsActorActiveFollower(oui.follower2)
        return 2
    elseif !IsActorActiveFollower(oui.follower3)
        return 3
    elseif !IsActorActiveFollower(oui.follower4)
        return 4
    endif
    return 0
EndFunction

Actor Function GetPrimaryActiveFollower(OUIScript oui)
    if oui == None
        return None
    endif
    if IsActorActiveFollower(oui.follower1)
        return oui.follower1
    elseif IsActorActiveFollower(oui.follower2)
        return oui.follower2
    elseif IsActorActiveFollower(oui.follower3)
        return oui.follower3
    elseif IsActorActiveFollower(oui.follower4)
        return oui.follower4
    endif
    return None
EndFunction

Bool Function IsAmuletEquipped(Actor target, OUIScript oui)
    Form amulet = None
    if oui != None
        amulet = oui.AmuletOfMara
    endif
    if amulet == None
        amulet = Game.GetFormFromFile(0x0C891B, "Skyrim.esm")
    endif
    if amulet == None
        return false
    endif

    Actor playerRef = Game.GetPlayer()
    Bool equipped = playerRef.IsEquipped(amulet)
    if !equipped && target != None && Game.IsPluginInstalled("NPCs_Wear_Amulets_Of_Mara.esp")
        equipped = target.IsEquipped(amulet)
    endif
    return equipped
EndFunction

Int Function CalcChanceCode(Int aiNpcSV, Int aiPlayerSV)
    Int diff = aiNpcSV - aiPlayerSV
    if diff > 60
        return 1
    elseif diff < -60
        return 3
    endif
    return 2
EndFunction

Function SetGlobalSafe(GlobalVariable akGlobal, Int aiValue)
    if akGlobal != None
        akGlobal.SetValueInt(aiValue)
    endif
EndFunction

Function QueueDelayedVoice(Actor target, Topic akTopic, Bool abSayNo = false)
    if target == None
        return
    endif
    if G_PlayVoices == None || G_PlayVoices.GetValueInt() == 0
        return
    endif
    if !abSayNo && akTopic == None
        return
    endif

    Int handle = ModEvent.Create("ORDO_DelayedVoice")
    if handle
        ModEvent.PushForm(handle, target as Form)
        ModEvent.PushForm(handle, akTopic as Form)
        ModEvent.PushBool(handle, abSayNo)
        ModEvent.Send(handle)
    endif
EndFunction

Function PlayDelayedNo(Actor target)
    QueueDelayedVoice(target, None, true)
EndFunction

Function SafeSayNo(Actor target, OUIScript oui)
    if G_PlayVoices != None && G_PlayVoices.GetValueInt() == 0
        return
    endif
    if oui != None && target != None
        oui.npc = target
        oui.SayNo()
    endif
EndFunction

Function SafeSayTopic(ORomanceScript main, Actor target, Topic akTopic)
    if G_PlayVoices != None && G_PlayVoices.GetValueInt() == 0
        return
    endif
    if main != None && target != None && akTopic != None
        main.SayTopic(target, akTopic)
    endif
EndFunction

Function ResetProstitutionState()
    ProstitutionActor = None
    ProstitutionType = -1
    ProstitutionCost = -1
EndFunction

Function ClearFollowerSlot(OUIScript oui, Actor act, Int slot)
    if oui == None || act == None
        return
    endif
    oui.npc = act
    oui.SetAsLongTermFollower(act, false, slot)
    oui.SetAsWaiting(act, false)
    act.EvaluatePackage()
EndFunction

Function ClearTargetFromFollowerSlots(OUIScript oui, Actor target)
    if oui == None || target == None
        return
    endif
    if oui.follower1 == target
        ClearFollowerSlot(oui, target, 1)
    endif
    if oui.follower2 == target
        ClearFollowerSlot(oui, target, 2)
    endif
    if oui.follower3 == target
        ClearFollowerSlot(oui, target, 3)
    endif
    if oui.follower4 == target
        ClearFollowerSlot(oui, target, 4)
    endif
EndFunction

Function RefreshStateFor(Actor target, Bool abRollRandomKiss)
    if target == None
        return
    endif

    ORomanceScript main = GetORomance()
    OUIScript oui = GetOUI(main)
    if main == None || oui == None
        return
    endif

    if !main.isSeeded(target)
        main.SeedIfNeeded(target)
    endif

    if abRollRandomKiss
        Int randomKissVal = 0
        GlobalVariable disableRandomKissGV = Game.GetFormFromFile(0x000BA8, "ORomancePlus.esp") as GlobalVariable
        if main.isPlayerPartner(target) && (main.getlikeStat(target) < 1.0) && disableRandomKissGV != None && disableRandomKissGV.GetValueInt() == 0
            if Utility.RandomInt(0, 100) <= 25
                randomKissVal = 1
            endif
        endif
        SetGlobalSafe(G_RandomKiss, randomKissVal)
    endif

    if IsTargetSeductionFollower(oui, target)
        SetGlobalSafe(G_RootPage, 1)
    elseif main.getdislikeStat(target) > 19.0
        SetGlobalSafe(G_RootPage, 2)
    else
        SetGlobalSafe(G_RootPage, 0)
    endif

    if IsAnySeductionFollowerActive(oui)
        SetGlobalSafe(G_IsFollowed, 1)
    else
        SetGlobalSafe(G_IsFollowed, 0)
    endif

    Bool isProstitute = main.IsProstitute(target)
    if isProstitute
        SetGlobalSafe(G_IsProstitute, 1)
        Int baseCost = main.getPrositutionCost(target)
        Int vaginalCost = baseCost
        if main.IsVirgin(target)
            vaginalCost *= 3
        endif
        Int handCost = (baseCost * 0.25) as Int
        Int blowCost = (baseCost * 0.5) as Int

        SetGlobalSafe(G_CostMin, handCost)
        SetGlobalSafe(G_CostVaginal, vaginalCost)
        SetGlobalSafe(G_CostHandjob, handCost)
        SetGlobalSafe(G_CostBlowjob, blowCost)

        if G_CostMin != None
            UpdateCurrentInstanceGlobal(G_CostMin)
        endif
        if G_CostVaginal != None
            UpdateCurrentInstanceGlobal(G_CostVaginal)
        endif
        if G_CostHandjob != None
            UpdateCurrentInstanceGlobal(G_CostHandjob)
        endif
        if G_CostBlowjob != None
            UpdateCurrentInstanceGlobal(G_CostBlowjob)
        endif
    else
        SetGlobalSafe(G_IsProstitute, 0)
    endif

    if main.isPlayerPartner(target)
        SetGlobalSafe(G_IsPartner, 1)
    else
        SetGlobalSafe(G_IsPartner, 0)
    endif

    Bool isPlayerSpouse = main.IsPlayerSpouse(target)
    if isPlayerSpouse
        SetGlobalSafe(G_IsPlayerSpouse, 1)
    else
        SetGlobalSafe(G_IsPlayerSpouse, 0)
    endif

    Bool sdaSerana = Game.IsPluginInstalled("SeranaDialogAddon.esp") && target.GetBaseObject().GetName() == "Serana"
    Bool sofiaFollower = Game.IsPluginInstalled("SofiaFollower.esp") && target.GetBaseObject().GetName() == "Sofia"
    Bool showMarry = !main.IsMarried(target) && IsAmuletEquipped(target, oui) && !main.isORMarriageLocked() && !main.isVanillaMarriageLocked() && !sdaSerana && !sofiaFollower
    if showMarry
        SetGlobalSafe(G_ShowMarry, 1)
    else
        SetGlobalSafe(G_ShowMarry, 0)
    endif

    Bool showMeal = isPlayerSpouse && !main.isPlayerVanillaSpouse(target)
    if showMeal
        SetGlobalSafe(G_ShowMeal, 1)
    else
        SetGlobalSafe(G_ShowMeal, 0)
    endif

    Faction merchantFaction = Game.GetFormFromFile(0x051596, "Skyrim.esm") as Faction
    Bool showShopMoney = showMeal && merchantFaction != None && target.IsInFaction(merchantFaction) && (main.getStoreMoneyDiff(target) >= 1.0)
    if showShopMoney
        SetGlobalSafe(G_ShowShopMoney, 1)
    else
        SetGlobalSafe(G_ShowShopMoney, 0)
    endif

    if main.canCompliment(target)
        SetGlobalSafe(G_CanCompliment, 1)
    else
        SetGlobalSafe(G_CanCompliment, 0)
    endif

    if G_ShowChances != None && G_ShowChances.GetValueInt() != 0 && main.PlayerHasPsychicPerk(target)
        Int playerSV = main.GetPlayerSV()

        ; Guard monog > 94 before GetSeductionSV so opening dialogue doesn't emit a side-effect notification
        if !main.IsMarried(target) && main.getMonogamyDesireStat(target) > 94
            SetGlobalSafe(G_ChanceSeduce, 1)
        else
            SetGlobalSafe(G_ChanceSeduce, CalcChanceCode(main.GetSeductionSV(target), playerSV))
        endif

        SetGlobalSafe(G_ChanceKiss, CalcChanceCode(main.GetKissSV(target), playerSV))
        SetGlobalSafe(G_ChanceAskOut, CalcChanceCode(main.GetAskOutSV(target), playerSV))
        SetGlobalSafe(G_ChancePropose, CalcChanceCode(main.GetMarrySV(target), playerSV))

        if main.TryInquire(target)
            SetGlobalSafe(G_ChanceInquire, 3)
        else
            SetGlobalSafe(G_ChanceInquire, 1)
        endif
    else
        SetGlobalSafe(G_ChanceSeduce, 0)
        SetGlobalSafe(G_ChanceKiss, 0)
        SetGlobalSafe(G_ChanceAskOut, 0)
        SetGlobalSafe(G_ChancePropose, 0)
        SetGlobalSafe(G_ChanceInquire, 0)
    endif
EndFunction

Function HandleTopicAction(Actor akSpeaker, Int aiActionID)
    if akSpeaker == None || aiActionID <= 0
        return
    endif

    ORomanceScript main = GetORomance()
    OUIScript oui = GetOUI(main)
    if main == None || oui == None
        return
    endif

    if aiActionID == 100 || aiActionID == 106
        GlobalVariable importRelGV = Game.GetFormFromFile(0x000B4D, "ORomancePlus.esp") as GlobalVariable
        if importRelGV != None && importRelGV.GetValueInt() != 0
            if !main.isPlayerPartner(akSpeaker) && akSpeaker.GetRelationshipRank(Game.GetPlayer()) == 4
                main.setPlayerPartner(akSpeaker, true)
                Debug.Notification("importing NPC as a boyfriend/girlfriend")
            endif
        endif
        SetGlobalSafe(G_RandomKiss, 0)
        RefreshStateFor(akSpeaker, false)
        if aiActionID == 100 && Utility.RandomInt(0, 100) <= 75
            QueueDelayedVoice(akSpeaker, main.hello)
        endif
        return
    elseif aiActionID == 101 || aiActionID == 102
        RefreshStateFor(akSpeaker, false)
        return
    elseif aiActionID == 103
        RefreshStateFor(akSpeaker, false)
        Debug.Notification("You have " + main.GetPlayerGold() + " gold")
        return
    elseif aiActionID == 104
        if Utility.RandomInt(0, 100) <= 60
            QueueDelayedVoice(akSpeaker, main.howmuch)
        endif
        return
    elseif aiActionID == 105
        RefreshStateFor(akSpeaker, false)
        if !main.IsMarried(akSpeaker) && IsAmuletEquipped(akSpeaker, oui) && main.TryPropose(akSpeaker)
            QueueDelayedVoice(akSpeaker, main.MarriageMara)
        endif
        return
    elseif aiActionID == 4
        DoApologizeInDialogue(akSpeaker, main, oui)
        RefreshStateFor(akSpeaker, false)
        return
    elseif aiActionID == 12
        if main.TryInquire(akSpeaker)
            oui.FireSuccessIncidcator(0)
            main.InquireSexualExperience(akSpeaker)
        else
            PlayDelayedNo(akSpeaker)
            oui.FireSuccessIncidcator(1)
            main.increasedislikestat(akSpeaker, 2.0)
        endif
        RefreshStateFor(akSpeaker, false)
        return
    elseif aiActionID == 13
        oui.FireSuccessIncidcator(0)
        main.InquireRelationshipStatus(akSpeaker)
        RefreshStateFor(akSpeaker, false)
        return
    elseif aiActionID == 14
        if main.TryInquire(akSpeaker)
            oui.FireSuccessIncidcator(0)
            main.InquireSexuality(akSpeaker)
        else
            PlayDelayedNo(akSpeaker)
            oui.FireSuccessIncidcator(1)
            main.increasedislikestat(akSpeaker, 2.0)
        endif
        RefreshStateFor(akSpeaker, false)
        return
    elseif aiActionID == 17
        if main.TryPropose(akSpeaker)
            oui.FireSuccessIncidcator(0)
            QueueDelayedVoice(akSpeaker, main.MarriageCourt)
        else
            PlayDelayedNo(akSpeaker)
            oui.FireSuccessIncidcator(1)
        endif
        return
    elseif aiActionID == 21
        DoComplimentInDialogue(akSpeaker, main, oui)
        RefreshStateFor(akSpeaker, false)
        return
    elseif aiActionID == 22
        DoInsultInDialogue(akSpeaker, main, oui)
        RefreshStateFor(akSpeaker, false)
        return
    endif

    ; Post-dialogue actions run cleanly once Dialogue Menu closes
    PendingTarget = akSpeaker
    PendingAction = aiActionID
    RetryCount = 0
    RegisterForSingleUpdate(0.1)
EndFunction

Function DoApologizeInDialogue(Actor target, ORomanceScript main, OUIScript oui)
    if !main.canApologize(target)
        Debug.Notification(target.GetDisplayName() + " has heard enough.  Better luck tomorrow!")
        oui.FireSuccessIncidcator(1)
        return
    endif

    Int criticalFailChance = 100
    if main.getHateStat(target) < 10.0
        criticalFailChance = 10
    endif

    StorageUtil.SetFloatValue(target as Form, "or_k_last_apology", Utility.GetCurrentGameTime())
    if Utility.RandomInt(0, 100) <= 50
        oui.FireSuccessIncidcator(0)
        main.increasedislikestat(target, -3.0)
        if main.getdislikeStat(target) < 20.0
            Topic acceptTopic = Game.GetFormFromFile(0x000F4B, "ORomancePlus.esp") as Topic
            QueueDelayedVoice(target, acceptTopic)
            Debug.Notification(target.GetDisplayName() + " has accepted your apology and decided to let bygones be bygones!")
        endif
    else
        if Utility.RandomInt(0, 100) <= criticalFailChance
            oui.FireSuccessIncidcator(2)
            main.increasedislikestat(target, 1.0)
            Topic pissedTopic = Game.GetFormFromFile(0x000F4E, "ORomancePlus.esp") as Topic
            QueueDelayedVoice(target, pissedTopic)
            Debug.Notification(target.GetDisplayName() + " is pissed!")
        else
            oui.FireSuccessIncidcator(1)
            Topic rejectTopic = Game.GetFormFromFile(0x000F51, "ORomancePlus.esp") as Topic
            QueueDelayedVoice(target, rejectTopic)
            Debug.Notification(target.GetDisplayName() + " rejects your apology.")
        endif
    endif
EndFunction

Function DoComplimentInDialogue(Actor target, ORomanceScript main, OUIScript oui)
    Int playerSpeech = main.GetSpeechStat(Game.GetPlayer())
    if playerSpeech < main.GetSpeechStat(target)
        main.increasedislikestat(target, Utility.RandomInt(1, 3) as Float)
        StorageUtil.SetFloatValue(target as Form, "or_k_last_compliment", Utility.GetCurrentGameTime())
        oui.FireSuccessIncidcator(1)
        QueueDelayedVoice(target, main.nah)
        return
    endif

    Int likeGain = ((playerSpeech as Float) / 3.33) as Int
    StorageUtil.SetFloatValue(target as Form, "or_k_last_compliment", Utility.GetCurrentGameTime())
    oui.FireSuccessIncidcator(0)
    main.increaselikestat(target, likeGain as Float)
    Topic thankyou = Game.GetFormFromFile(0x006E6C, "ORomance.esp") as Topic
    QueueDelayedVoice(target, thankyou)
EndFunction

Function DoInsultInDialogue(Actor target, ORomanceScript main, OUIScript oui)
    Int currDis = main.getdislikeStat(target) as Int
    if currDis > 5
        main.increasehatestat(target, Utility.RandomInt(1, 2) as Float)
    endif
    if Utility.RandomInt(0, 100) <= 25
        QueueDelayedVoice(target, main.whatThe)
    endif
    main.increasedislikestat(target, Utility.RandomInt(1, 3) as Float)
    oui.FireSuccessIncidcator(1)
EndFunction

Function ExecutePostDialogueAction(Actor target, Int aiActionID)
    if !IsEligibleNPC(target)
        return
    endif

    ORomanceScript main = GetORomance()
    OUIScript oui = GetOUI(main)
    if main == None || oui == None
        return
    endif

    ORomanceOStimScript bridge = main.bridge
    if bridge != None
        if ORomanceScript.MenuOpen() || oui.UIOpen || (bridge.AnimationRunning() && bridge.isPlayerInvolved())
            return
        endif
    else
        if ORomanceScript.MenuOpen() || oui.UIOpen
            return
        endif
    endif

    oui.npc = target

    if aiActionID == 1
        SetGlobalSafe(G_RandomKiss, 0)
        Debug.Notification(target.GetDisplayName() + " wants a kiss!")
        main.kiss(target)
    elseif aiActionID == 2
        DoStartSex(target, main, oui)
    elseif aiActionID == 3
        if ProstitutionActor == target
            ResetProstitutionState()
        endif
        ClearTargetFromFollowerSlots(oui, target)
    elseif aiActionID == 5
        Int apolGiftVal = main.gift(target)
        if apolGiftVal > 0
            Debug.SendAnimationEvent(target, "idletake")
            StorageUtil.SetFloatValue(target as Form, "or_k_last_gift", Utility.GetCurrentGameTime())
            Int dislikeDelta = (apolGiftVal / 100) * -1
            main.increasedislikestat(target, dislikeDelta as Float)
            oui.FireSuccessIncidcator(0)
            if main.getdislikeStat(target) < 20.0
                Debug.Notification(target.GetDisplayName() + " has accepted your gift and forgiven you!")
            endif
        endif
    elseif aiActionID == 6
        DoSeduce(target, main, oui)
    elseif aiActionID == 7
        DoKiss(target, main, oui)
    elseif aiActionID == 8 || aiActionID == 9 || aiActionID == 10
        DoSolicit(target, aiActionID - 7, main, oui)
    elseif aiActionID == 11
        Int giftVal = main.gift(target)
        main.ProcessGift(target, giftVal, false)
    elseif aiActionID == 15
        DoConfessLove(target, main, oui)
    elseif aiActionID == 16
        main.BreakUpOrDivorce(target)
    elseif aiActionID == 18
        if main.TryPropose(target)
            oui.FireSuccessIncidcator(0)
            main.Marry(target)
        else
            SafeSayNo(target, oui)
            oui.FireSuccessIncidcator(1)
            main.increasedislikestat(target, 3.0)
        endif
    elseif aiActionID == 19
        if main.Givemeal(target)
            oui.FireSuccessIncidcator(0)
        else
            oui.FireSuccessIncidcator(1)
        endif
    elseif aiActionID == 20
        main.giveStoreMoney(target)
        oui.FireSuccessIncidcator(0)
    endif
EndFunction

Function DoStartSex(Actor target, ORomanceScript main, OUIScript oui)
    Actor playerRef = Game.GetPlayer()
    GlobalVariable sfwGV = Game.GetFormFromFile(0x0F54, "ORomancePlus.esp") as GlobalVariable
    Bool sfwMode = (sfwGV != None && sfwGV.GetValueInt() != 0) || main.bridge == None

    main.setLastSeduceTime(target)

    if ProstitutionActor == target && ProstitutionType != -1
        Int pType = ProstitutionType
        Int pCost = ProstitutionCost
        if main.GetPlayerGold() >= pCost
            if sfwMode && main.IsSpouseNearby(target) && !main.IsPlayerSpouse(target) && (main.getSexDesireStat(target) < 90)
                Debug.Notification(target.GetDisplayName() + " wants to, but their partner is nearby")
                oui.FireSuccessIncidcator(1)
                return
            endif

            playerRef.RemoveItem(main.Gold, pCost, false, target)
            if Utility.RandomInt(0, 100) <= 25
                SafeSayTopic(main, target, main.CoinWheels)
                Utility.Wait(2.0)
            endif

            ClearTargetFromFollowerSlots(oui, target)
            ResetProstitutionState()

            if !sfwMode
                main.bridge.StartScene(playerRef, target, sexType = pType)
            else
                oui.safeForWorkMode(target)
            endif
        else
            oui.FireSuccessIncidcator(1)
            main.increasedislikestat(target, 2.0)
            Debug.Notification("Insufficient gold")
            ClearTargetFromFollowerSlots(oui, target)
            ResetProstitutionState()
        endif
        return
    endif

    if !sfwMode
        Actor[] actors = new Actor[1]
        actors[0] = playerRef

        Actor f1 = oui.follower1
        Actor f2 = oui.follower2
        Actor f3 = oui.follower3
        Actor f4 = oui.follower4

        if IsActorActiveFollower(f1)
            actors = PapyrusUtil.PushActor(actors, f1)
            ClearFollowerSlot(oui, f1, 1)
        endif
        if IsActorActiveFollower(f2)
            actors = PapyrusUtil.PushActor(actors, f2)
            ClearFollowerSlot(oui, f2, 2)
        endif
        if IsActorActiveFollower(f3)
            actors = PapyrusUtil.PushActor(actors, f3)
            ClearFollowerSlot(oui, f3, 3)
        endif
        if IsActorActiveFollower(f4)
            actors = PapyrusUtil.PushActor(actors, f4)
            ClearFollowerSlot(oui, f4, 4)
        endif

        if actors.Length > 2
            main.bridge.StartMultipleActorsScene(actors)
        elseif actors.Length == 2
            main.bridge.StartScene(playerRef, actors[1])
        else
            oui.SetAsWaiting(target, false)
            target.EvaluatePackage()
            main.bridge.StartScene(playerRef, target)
        endif
    else
        if main.IsSpouseNearby(target) && !main.IsPlayerSpouse(target) && (main.getSexDesireStat(target) < 90)
            Debug.Notification(target.GetDisplayName() + " wants to, but their partner is nearby")
            oui.FireSuccessIncidcator(1)
            return
        endif
        ClearTargetFromFollowerSlots(oui, target)
        oui.safeForWorkMode(target)
    endif
EndFunction

Function DoSeduce(Actor target, ORomanceScript main, OUIScript oui)
    if !main.TrySeduce(target)
        SafeSayNo(target, oui)
        oui.FireSuccessIncidcator(1)
        main.increasedislikestat(target, 5.0)
        return
    endif

    ResetProstitutionState()

    if main.IsMarried(target)
        if main.IsSpouseNearby(target) && (main.getSexDesireStat(target) < 90) && !main.IsPlayerSpouse(target)
            Debug.Notification(target.GetDisplayName() + " wants to fuck but their partner is nearby")
            oui.FireSuccessIncidcator(1)
            return
        endif
    endif

    if IsAnySeductionFollowerActive(oui)
        Actor playerRef = Game.GetPlayer()
        Perk haremPerk = Game.GetFormFromFile(0x000F32, "ORomancePlus.esp") as Perk
        Bool cheatPerk = haremPerk != None && playerRef.HasPerk(haremPerk)

        Int activeFollowers = 0
        if IsActorActiveFollower(oui.follower1)
            activeFollowers += 1
        endif
        if IsActorActiveFollower(oui.follower2)
            activeFollowers += 1
        endif
        if IsActorActiveFollower(oui.follower3)
            activeFollowers += 1
        endif
        if IsActorActiveFollower(oui.follower4)
            activeFollowers += 1
        endif

        Int monogThreshold = 50 - (activeFollowers * 10)
        if main.getMonogamyDesireStat(target) > monogThreshold && !cheatPerk
            Debug.Notification(target.GetDisplayName() + " does not want to perform group sex")
            SafeSayNo(target, oui)
            oui.FireSuccessIncidcator(1)
            return
        endif

        Actor primaryFollower = GetPrimaryActiveFollower(oui)
        if primaryFollower != None && primaryFollower != target
            if main.getMonogamyDesireStat(primaryFollower) > monogThreshold && !cheatPerk
                Debug.Notification(primaryFollower.GetDisplayName() + " does not want to perform group sex")
                SafeSayNo(target, oui)
                oui.FireSuccessIncidcator(1)
                ClearTargetFromFollowerSlots(oui, primaryFollower)
                return
            endif
        endif

        if main.IsSpouseNearby(target) && !main.IsPlayerSpouse(target) && (main.getSexDesireStat(target) < 90)
            Debug.Notification(target.GetDisplayName() + " wants to, but their partner is nearby")
            oui.FireSuccessIncidcator(1)
            return
        endif

        Int freeSlot = FindFreeFollowerSlot(oui, target)
        if freeSlot == 0
            Debug.Notification("You already have the maximum number of group partners waiting")
            oui.FireSuccessIncidcator(1)
            return
        endif

        oui.npc = target
        oui.SetAsLongTermFollower(target, true, freeSlot)
        oui.FireSuccessIncidcator(0)
    else
        oui.FireSuccessIncidcator(0)
        oui.npc = target
        oui.SetAsLongTermFollower(target, true, 1)
    endif

    if !main.isPlayerPartner(target)
        SafeSayTopic(main, target, main.Convinced)
    else
        SafeSayTopic(main, target, main.accept)
    endif
EndFunction

Function DoKiss(Actor target, ORomanceScript main, OUIScript oui)
    if main.TryKiss(target)
        oui.FireSuccessIncidcator(0)
        if main.bridge != None
            main.kiss(target)
        else
            if main.IsSpouseNearby(target) && !main.IsPlayerSpouse(target)
                Debug.Notification(target.GetDisplayName() + " wants to kiss but their partner is nearby")
            else
                oui.safeForWorkMode(target, kiss = true)
            endif
        endif
    else
        SafeSayNo(target, oui)
        oui.FireSuccessIncidcator(1)
        main.increasedislikestat(target, 5.0)
    endif
EndFunction

Function DoSolicit(Actor target, Int sexType, ORomanceScript main, OUIScript oui)
    Int playerGold = main.GetPlayerGold()
    Int baseCost = main.getPrositutionCost(target)
    Int cost = baseCost

    if sexType == 1
        if main.IsVirgin(target)
            cost *= 3
        endif
    elseif sexType == 2
        cost = (baseCost * 0.25) as Int
    elseif sexType == 3
        cost = (baseCost * 0.5) as Int
    endif

    if playerGold >= cost
        Int freeSlot = FindFreeFollowerSlot(oui, target)
        if freeSlot == 0
            Debug.Notification("You already have the maximum number of partners waiting")
            oui.FireSuccessIncidcator(1)
            return
        endif

        oui.FireSuccessIncidcator(0)
        ProstitutionActor = target
        ProstitutionType = sexType
        ProstitutionCost = cost

        if sexType == 1
            if Utility.RandomInt(0, 100) <= 25
                SafeSayTopic(main, target, main.price)
            elseif Utility.RandomInt(0, 100) <= 50
                SafeSayTopic(main, target, main.accept)
            endif
        endif

        oui.npc = target
        oui.SetAsLongTermFollower(target, true, freeSlot)
    else
        oui.FireSuccessIncidcator(1)
        Debug.Notification("Insufficient gold")
    endif
EndFunction

Function DoConfessLove(Actor target, ORomanceScript main, OUIScript oui)
    if main.TryAskOut(target)
        oui.FireSuccessIncidcator(0)
        String gfbf = "boyfriend"
        if main.getGender(target)
            gfbf = "girlfriend"
        endif
        Debug.Notification(target.GetDisplayName() + " is now your " + gfbf)
        main.setPlayerPartner(target, true)
        if target.GetBaseObject().GetName() == "Serana"
            Topic seranaTopic = Game.GetFormFromFile(0x000824, "ORomancePlus.esp") as Topic
            SafeSayTopic(main, target, seranaTopic)
        else
            Utility.Wait(1.0)
            main.kiss(target)
        endif
    else
        SafeSayNo(target, oui)
        oui.FireSuccessIncidcator(1)
        main.increasedislikestat(target, 3.0)
    endif
EndFunction
