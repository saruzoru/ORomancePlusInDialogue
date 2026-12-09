; Compile-only declaration of the ORomance / ORomance Plus script interface (names and signatures, no code).
; Not shipped: the game uses the script from that mod.

ScriptName ORomanceScript Extends Quest

OUIScript property OUI auto
ORomanceOStimScript property bridge auto
MiscObject property Gold auto
Topic property hello auto
Topic property goodbye auto
Topic property howmuch auto
Topic property accept auto
Topic property CoinWheels auto
Topic property Convinced auto
Topic property nah auto
Topic property price auto
Topic property whatThe auto
Topic property MarriageMara auto
Topic property MarriageCourt auto

bool Function MenuOpen() global
    return false
EndFunction

bool Function isSeeded(actor npc)
    return false
EndFunction

Function SeedIfNeeded(actor npc)
EndFunction

bool Function isPlayerPartner(actor npc)
    return false
EndFunction

bool Function setPlayerPartner(actor npc, bool partner)
    return false
EndFunction

bool Function IsPlayerSpouse(actor npc)
    return false
EndFunction

bool Function isPlayerVanillaSpouse(actor npc)
    return false
EndFunction

bool Function IsMarried(actor npc)
    return false
EndFunction

bool Function IsSpouseNearby(actor npc)
    return false
EndFunction

bool Function IsProstitute(actor npc)
    return false
EndFunction

bool Function IsVirgin(actor npc)
    return false
EndFunction

bool Function getGender(actor npc)
    return false
EndFunction

bool Function isORMarriageLocked()
    return false
EndFunction

bool Function isVanillaMarriageLocked()
    return false
EndFunction

bool Function PlayerHasPsychicPerk(actor npc)
    return false
EndFunction

int Function GetPlayerGold()
    return 0
EndFunction

int Function GetPlayerSV()
    return 0
EndFunction

int Function GetSpeechStat(actor act)
    return 0
EndFunction

int Function GetSeductionSV(actor npc)
    return 0
EndFunction

int Function GetKissSV(actor npc)
    return 0
EndFunction

int Function GetAskOutSV(actor npc)
    return 0
EndFunction

int Function GetMarrySV(actor npc)
    return 0
EndFunction

int Function getPrositutionCost(actor npc)
    return 0
EndFunction

int Function getSexDesireStat(actor npc)
    return 0
EndFunction

int Function getMonogamyDesireStat(actor npc)
    return 0
EndFunction

float Function getlikeStat(actor npc)
    return 0.0
EndFunction

float Function getdislikeStat(actor npc)
    return 0.0
EndFunction

float Function gethateStat(actor npc)
    return 0.0
EndFunction

Function increaselikestat(actor npc, float val)
EndFunction

Function increasedislikestat(actor npc, float val)
EndFunction

Function increasehatestat(actor npc, float val)
EndFunction

Function setLastSeduceTime(actor npc)
EndFunction

bool Function TrySeduce(actor npc)
    return false
EndFunction

bool Function TryKiss(actor npc)
    return false
EndFunction

bool Function TryAskOut(actor npc)
    return false
EndFunction

bool Function TryPropose(actor npc)
    return false
EndFunction

bool Function TryInquire(actor npc)
    return false
EndFunction

Function InquireSexualExperience(actor npc)
EndFunction

Function InquireRelationshipStatus(actor npc)
EndFunction

Function InquireSexuality(actor npc)
EndFunction

Function kiss(actor npc)
EndFunction

Function Marry(actor npc)
EndFunction

Function BreakUpOrDivorce(actor npc, bool caughtCheating = false)
EndFunction

bool Function Givemeal(actor npc)
    return false
EndFunction

float Function getStoreMoneyDiff(actor npc)
    return 0.0
EndFunction

Function giveStoreMoney(actor npc)
EndFunction

int Function gift(actor npc)
    return 0
EndFunction

Function ProcessGift(actor npc, int value, bool apology = false)
EndFunction

bool Function canCompliment(actor npc)
    return false
EndFunction

bool Function canApologize(actor npc)
    return false
EndFunction

Function SayTopic(actor npc, topic ztopic)
EndFunction
