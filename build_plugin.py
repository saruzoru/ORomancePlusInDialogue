# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Saruzoru

"""Build ORomanceDialogueOpener.esp and SEQ/ORomanceDialogueOpener.seq.

usage: python build_plugin.py <mod folder>

The mod folder must already hold the compiled Scripts/ORDO_*.pex (the validator checks them).
"""
from __future__ import annotations

import os
import re
import struct
import sys

MOD_ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
ESP_PATH = os.path.join(MOD_ROOT, "ORomanceDialogueOpener.esp")
SEQ_DIR = os.path.join(MOD_ROOT, "SEQ")
SEQ_PATH = os.path.join(SEQ_DIR, "ORomanceDialogueOpener.seq")
SCRIPTS_DIR = os.path.join(MOD_ROOT, "Scripts")

# Skyrim.esm FormIDs
FID_PLAYER = 0x00000007
FID_PLAYERREF = 0x00000014
FID_ACTORTYPENPC = 0x00013794

# Condition function indices (Skyrim SE)
FUNC_GET_DEAD = 0x002E
FUNC_GET_IS_ID = 0x0048
FUNC_GET_GLOBAL_VALUE = 0x004A
FUNC_IS_IN_COMBAT = 0x0121
FUNC_IS_CHILD = 0x016D
FUNC_GET_RELATIONSHIP_RANK = 0x0193
FUNC_HAS_KEYWORD = 0x0230

OP_EQ = 0x00
OP_GE = 0x60

FLAG_OR = 0x01
FLAG_USE_GLOBAL = 0x04


def zstr(s: str) -> bytes:
    return s.encode("utf-8") + b"\x00"


def wstr(s: str) -> bytes:
    b = s.encode("ascii")
    return struct.pack("<H", len(b)) + b


def sub(tag: str, payload: bytes) -> bytes:
    return tag.encode("ascii") + struct.pack("<H", len(payload)) + payload


def rec(tag: str, formid: int, subrecords: list[bytes], flags: int = 0, form_ver: int = 44) -> bytes:
    body = b"".join(subrecords)
    header = tag.encode("ascii") + struct.pack("<IIIIHH", len(body), flags, formid, 0, form_ver, 0)
    return header + body


def grup(label: bytes, gtype: int, payload: bytes) -> bytes:
    return b"GRUP" + struct.pack("<I", 24 + len(payload)) + label + struct.pack("<III", gtype, 0, 0) + payload


def ctda(
    op_byte: int,
    comp_float: float,
    func_idx: int,
    p1: int = 0,
    p2: int = 0,
    run_on: int = 0,
    ref: int = 0,
    p3: int = -1,
) -> bytes:
    return struct.pack(
        "<BBBBfHHIIiIi",
        op_byte,
        0,
        0,
        0,
        comp_float,
        func_idx,
        0,
        p1,
        p2,
        run_on,
        ref,
        p3,
    )


def ctda_use_global(
    op_byte: int,
    comp_glob_id: int,
    func_idx: int,
    p1: int = 0,
    p2: int = 0,
    run_on: int = 0,
    ref: int = 0,
    p3: int = -1,
) -> bytes:
    return struct.pack(
        "<BBBBIHHIIiIi",
        op_byte | FLAG_USE_GLOBAL,
        0,
        0,
        0,
        comp_glob_id,
        func_idx,
        0,
        p1,
        p2,
        run_on,
        ref,
        p3,
    )


def ctda_min_rel_rank(min_rank_glob_id: int) -> list[bytes]:
    return [
        sub("CTDA", ctda(OP_EQ | FLAG_OR, 0.0, FUNC_GET_GLOBAL_VALUE, min_rank_glob_id, 0)),
        sub("CTDA", ctda_use_global(OP_GE, min_rank_glob_id, FUNC_GET_RELATIONSHIP_RANK, FID_PLAYERREF, 0)),
    ]


def ctda_global_eq(glob_id: int, val: float) -> bytes:
    return sub("CTDA", ctda(OP_EQ, val, FUNC_GET_GLOBAL_VALUE, glob_id, 0))


def ctda_global_ge(glob_id: int, val: float) -> bytes:
    return sub("CTDA", ctda(OP_GE, val, FUNC_GET_GLOBAL_VALUE, glob_id, 0))


def make_glob(formid: int, edid: str, value: float) -> bytes:
    return rec(
        "GLOB",
        formid,
        [
            sub("EDID", zstr(edid)),
            sub("FNAM", b"s"),
            sub("FLTV", struct.pack("<f", value)),
        ],
    )


def make_vmad_script(script_name: str, props: list[tuple[str, str, int]]) -> bytes:
    """Encode a VMAD header for a single script with Object ('obj') or Int ('int') properties."""
    out = bytearray()
    out += struct.pack("<HHH", 5, 2, 1)
    out += wstr(script_name)
    out += struct.pack("<BH", 0, len(props))
    for pname, ptype, pval in props:
        out += wstr(pname)
        if ptype == "obj":
            out += struct.pack("<BBHHI", 1, 1, 0, 0xFFFF, pval)
        elif ptype == "int":
            out += struct.pack("<BBi", 3, 1, pval)
        else:
            raise ValueError(f"Unsupported VMAD property type: {ptype}")
    return bytes(out)


def make_info_vmad(script_name: str, action_id: int | None = None) -> bytes:
    props = [("ActionID", "int", action_id)] if action_id is not None else []
    return (
        make_vmad_script(script_name, props)
        + struct.pack("<BB", 2, 1)
        + wstr(script_name)
        + struct.pack("<B", 1)
        + wstr(script_name)
        + wstr("Fragment_0")
    )


def make_qust_alias_vmad(
    quest_id: int,
    quest_script: str,
    quest_props: list[tuple[str, str, int]],
    alias_script: str,
) -> bytes:
    base = make_vmad_script(quest_script, quest_props)
    tail = (
        struct.pack("<BHHH", 2, 0, 0, 1)
        + struct.pack("<HHI", 0, 0, quest_id)
        + make_vmad_script(alias_script, [])
    )
    return base + tail


def make_player_alias_subrecords() -> list[bytes]:
    return [
        sub("ANAM", struct.pack("<I", 1)),
        sub("ALST", struct.pack("<I", 0)),
        sub("ALID", zstr("PlayerAlias")),
        sub("FNAM", struct.pack("<I", 0)),
        sub("ALFR", struct.pack("<I", FID_PLAYERREF)),
        sub("VTCK", struct.pack("<I", 0)),
        sub("ALED", b""),
    ]


def npc_eligibility_ctdas() -> list[bytes]:
    return [
        sub("CTDA", ctda(OP_EQ, 1.0, FUNC_HAS_KEYWORD, FID_ACTORTYPENPC, 0)),
        sub("CTDA", ctda(OP_EQ, 0.0, FUNC_IS_CHILD, 0, 0)),
        sub("CTDA", ctda(OP_EQ, 0.0, FUNC_IS_IN_COMBAT, 0, 0)),
        sub("CTDA", ctda(OP_EQ, 0.0, FUNC_GET_DEAD, 0, 0)),
        sub("CTDA", ctda(OP_EQ, 0.0, FUNC_GET_IS_ID, FID_PLAYER, 0)),
    ]


def make_info_rec(
    info_id: int,
    prev_info_id: int,
    *,
    goodbye: bool = False,
    action_id: int | None = None,
    tclt: list[int] | None = None,
    conditions: list[bytes] | None = None,
    prompt: str | None = None,
    response: str = " ",
    emotion: int = 0,
) -> bytes:
    subs: list[bytes] = []
    if action_id is not None:
        subs.append(sub("VMAD", make_info_vmad("ORDO_TIF_Action", action_id)))
    subs.append(sub("ENAM", struct.pack("<HH", 0x0001 if goodbye else 0x0000, 0)))
    subs.append(sub("PNAM", struct.pack("<I", prev_info_id)))
    subs.append(sub("CNAM", b"\x00"))
    for tid in tclt or []:
        subs.append(sub("TCLT", struct.pack("<I", tid)))
    subs.append(sub("TRDT", struct.pack("<IIIIII", emotion, 50, 0, 1, 0, 0)))
    subs.append(sub("NAM1", zstr(response)))
    subs.append(sub("NAM2", b"\x00"))
    subs.append(sub("NAM3", b"\x00"))
    for cond in conditions or []:
        subs.append(cond)
    if prompt:
        subs.append(sub("RNAM", zstr(prompt)))
    return rec("INFO", info_id, subs)


def make_dial_with_infos(
    dial_id: int,
    edid: str,
    full: str,
    priority: float,
    branch_id: int,
    quest_id: int,
    info_specs: list[dict],
    next_info_id_ref: list[int],
) -> tuple[bytes, int]:
    """Build a DIAL record + child INFO GRUP, chaining PNAM automatically."""
    info_bytes: list[bytes] = []
    prev_id = 0
    for spec in info_specs:
        iid = next_info_id_ref[0]
        next_info_id_ref[0] += 1
        info_bytes.append(make_info_rec(iid, prev_id, **spec))
        prev_id = iid

    dial_rec = rec(
        "DIAL",
        dial_id,
        [
            sub("EDID", zstr(edid)),
            sub("FULL", zstr(full)),
            sub("PNAM", struct.pack("<f", priority)),
            sub("BNAM", struct.pack("<I", branch_id)),
            sub("QNAM", struct.pack("<I", quest_id)),
            sub("DATA", b"\x00\x00\x00\x00"),
            sub("SNAM", b"CUST"),
            sub("TIFC", struct.pack("<I", len(info_specs))),
        ],
    )
    child_grup = grup(struct.pack("<I", dial_id), 7, b"".join(info_bytes))
    return dial_rec + child_grup, 1 + len(info_specs)


def chance_suffix(code: int) -> str:
    return {
        0: "",
        1: " (No chance)",
        2: " (Some chance)",
        3: " (High chance)",
    }[code]


def build_plugin() -> None:
    # Existing preserved FormIDs (Classic Mode)
    classic_quest_id = 0x01000800
    classic_branch_id = 0x01000801
    classic_view_id = 0x01000802
    classic_topic_id = 0x01000803
    classic_info_id = 0x01000804

    # New Quests, Branch, View (Dialogue Tree + MCM)
    mcm_quest_id = 0x01000805
    tree_quest_id = 0x01000806
    tree_view_id = 0x01000807
    tree_branch_id = 0x01000808

    # Globals (0x01000810..0x0100082A)
    G_DIALOGUE_MODE = 0x01000810
    G_SHOW_CHANCES = 0x01000811
    G_PLAY_VOICES = 0x01000812
    G_MIN_REL_RANK = 0x01000813

    G_ROOT_PAGE = 0x01000818
    G_RANDOM_KISS = 0x01000819
    G_IS_FOLLOWED = 0x0100081A
    G_IS_PROSTITUTE = 0x0100081B
    G_IS_PARTNER = 0x0100081C
    G_IS_PLAYER_SPOUSE = 0x0100081D
    G_SHOW_MARRY = 0x0100081E
    G_SHOW_MEAL = 0x0100081F
    G_SHOW_SHOP_MONEY = 0x01000820
    G_CAN_COMPLIMENT = 0x01000821
    G_COST_MIN = 0x01000822
    G_COST_VAGINAL = 0x01000823
    G_COST_HANDJOB = 0x01000824
    G_COST_BLOWJOB = 0x01000825
    G_CHANCE_SEDUCE = 0x01000826
    G_CHANCE_KISS = 0x01000827
    G_CHANCE_ASK_OUT = 0x01000828
    G_CHANCE_PROPOSE = 0x01000829
    G_CHANCE_INQUIRE = 0x0100082A

    globals_def = [
        (G_DIALOGUE_MODE, "ORDO_G_DialogueMode", 1.0),
        (G_SHOW_CHANCES, "ORDO_G_ShowChances", 1.0),
        (G_PLAY_VOICES, "ORDO_G_PlayVoices", 1.0),
        (G_MIN_REL_RANK, "ORDO_G_MinRelRank", 2.0),
        (G_ROOT_PAGE, "ORDO_G_RootPage", 0.0),
        (G_RANDOM_KISS, "ORDO_G_RandomKiss", 0.0),
        (G_IS_FOLLOWED, "ORDO_G_IsFollowed", 0.0),
        (G_IS_PROSTITUTE, "ORDO_G_IsProstitute", 0.0),
        (G_IS_PARTNER, "ORDO_G_IsPartner", 0.0),
        (G_IS_PLAYER_SPOUSE, "ORDO_G_IsPlayerSpouse", 0.0),
        (G_SHOW_MARRY, "ORDO_G_ShowMarry", 0.0),
        (G_SHOW_MEAL, "ORDO_G_ShowMeal", 0.0),
        (G_SHOW_SHOP_MONEY, "ORDO_G_ShowShopMoney", 0.0),
        (G_CAN_COMPLIMENT, "ORDO_G_CanCompliment", 0.0),
        (G_COST_MIN, "ORDO_G_CostMin", 0.0),
        (G_COST_VAGINAL, "ORDO_G_CostVaginal", 0.0),
        (G_COST_HANDJOB, "ORDO_G_CostHandjob", 0.0),
        (G_COST_BLOWJOB, "ORDO_G_CostBlowjob", 0.0),
        (G_CHANCE_SEDUCE, "ORDO_G_ChanceSeduce", 0.0),
        (G_CHANCE_KISS, "ORDO_G_ChanceKiss", 0.0),
        (G_CHANCE_ASK_OUT, "ORDO_G_ChanceAskOut", 0.0),
        (G_CHANCE_PROPOSE, "ORDO_G_ChancePropose", 0.0),
        (G_CHANCE_INQUIRE, "ORDO_G_ChanceInquire", 0.0),
    ]

    tree_prop_map = [
        ("G_DialogueMode", "obj", G_DIALOGUE_MODE),
        ("G_ShowChances", "obj", G_SHOW_CHANCES),
        ("G_PlayVoices", "obj", G_PLAY_VOICES),
        ("G_MinRelRank", "obj", G_MIN_REL_RANK),
        ("G_RootPage", "obj", G_ROOT_PAGE),
        ("G_RandomKiss", "obj", G_RANDOM_KISS),
        ("G_IsFollowed", "obj", G_IS_FOLLOWED),
        ("G_IsProstitute", "obj", G_IS_PROSTITUTE),
        ("G_IsPartner", "obj", G_IS_PARTNER),
        ("G_IsPlayerSpouse", "obj", G_IS_PLAYER_SPOUSE),
        ("G_ShowMarry", "obj", G_SHOW_MARRY),
        ("G_ShowMeal", "obj", G_SHOW_MEAL),
        ("G_ShowShopMoney", "obj", G_SHOW_SHOP_MONEY),
        ("G_CanCompliment", "obj", G_CAN_COMPLIMENT),
        ("G_CostMin", "obj", G_COST_MIN),
        ("G_CostVaginal", "obj", G_COST_VAGINAL),
        ("G_CostHandjob", "obj", G_COST_HANDJOB),
        ("G_CostBlowjob", "obj", G_COST_BLOWJOB),
        ("G_ChanceSeduce", "obj", G_CHANCE_SEDUCE),
        ("G_ChanceKiss", "obj", G_CHANCE_KISS),
        ("G_ChanceAskOut", "obj", G_CHANCE_ASK_OUT),
        ("G_ChancePropose", "obj", G_CHANCE_PROPOSE),
        ("G_ChanceInquire", "obj", G_CHANCE_INQUIRE),
    ]

    # Action IDs matching ORDO_TreeScript.psc
    ACT_RANDOM_KISS = 1
    ACT_START_SEX = 2
    ACT_CANCEL_SEX = 3
    ACT_APOLOGIZE = 4
    ACT_GIFT_APOLOGY = 5
    ACT_SEDUCE = 6
    ACT_KISS = 7
    ACT_SOLICIT_VAGINAL = 8
    ACT_SOLICIT_HANDJOB = 9
    ACT_SOLICIT_BLOWJOB = 10
    ACT_GIFT = 11
    ACT_INQ_EXP = 12
    ACT_INQ_REL = 13
    ACT_INQ_SEXUALITY = 14
    ACT_CONFESS_LOVE = 15
    ACT_BREAKUP = 16
    ACT_MARRIAGE_INTEREST = 17
    ACT_PROPOSE = 18
    ACT_MEAL = 19
    ACT_STORE_MONEY = 20
    ACT_COMPLIMENT = 21
    ACT_INSULT = 22
    ACT_ENTER_TREE_MAIN = 100
    ACT_NAV_ROMANCE = 101
    ACT_NAV_INTERACT = 102
    ACT_NAV_PROSTITUTION = 103
    ACT_NAV_SOLICIT = 104
    ACT_NAV_RELATIONSHIP = 105
    ACT_ENTER_TREE_QUIET = 106

    # Dialogue Tree DIAL FormIDs (0x01000830..0x0100084D)
    T_ENTRY = 0x01000830
    T_CAT_ROMANCE = 0x01000831
    T_CAT_INTERACT = 0x01000832
    T_RETURN_MAIN = 0x01000833
    T_HAVE_SEX = 0x01000834
    T_CANCEL_SEX = 0x01000835
    T_APOLOGIZE = 0x01000836
    T_GIFT_APOLOGY = 0x01000837
    T_SEDUCE = 0x01000838
    T_KISS = 0x01000839
    T_CAT_PROSTITUTION = 0x0100083A
    T_BACK_TO_MAIN = 0x0100083B
    T_SOLICIT = 0x0100083C
    T_BACK_TO_ROMANCE = 0x0100083D
    T_SOLICIT_VAGINAL = 0x0100083E
    T_SOLICIT_HANDJOB = 0x0100083F
    T_SOLICIT_BLOWJOB = 0x01000840
    T_CAT_INQUIRE = 0x01000841
    T_CAT_RELATIONSHIP = 0x01000842
    T_CAT_SAY = 0x01000843
    T_GIVE_GIFT = 0x01000844
    T_INQ_EXP = 0x01000845
    T_INQ_REL = 0x01000846
    T_INQ_SEXUALITY = 0x01000847
    T_BACK_TO_INTERACT = 0x01000848
    T_REL_PARTNER = 0x01000849
    T_REL_MARRIAGE_INTEREST = 0x0100084A
    T_REL_PROPOSE = 0x0100084B
    T_REL_MEAL = 0x0100084C
    T_REL_STORE_MONEY = 0x0100084D
    T_COMPLIMENT = 0x0100084E
    T_INSULT = 0x0100084F
    T_EXIT_APOLOGIZE = 0x01000850

    # 1. GLOB GRUP
    glob_recs = [make_glob(fid, edid, val) for fid, edid, val in globals_def]
    glob_grup = grup(b"GLOB", 0, b"".join(glob_recs))

    # 2. Classic DIAL + INFO (preserved FormIDs 0x01000803, 0x01000804)
    classic_info_vmad = (
        struct.pack("<HHH", 5, 2, 1)
        + wstr("ORDO_TIF_OpenMenu")
        + struct.pack("<BH", 0, 0)
        + struct.pack("<BB", 2, 1)
        + wstr("ORDO_TIF_OpenMenu")
        + struct.pack("<B", 1)
        + wstr("ORDO_TIF_OpenMenu")
        + wstr("Fragment_0")
    )
    classic_info_rec = rec(
        "INFO",
        classic_info_id,
        [
            sub("VMAD", classic_info_vmad),
            sub("ENAM", struct.pack("<HH", 0x0001, 0)),
            sub("PNAM", struct.pack("<I", 0)),
            sub("CNAM", b"\x00"),
            sub("TRDT", struct.pack("<IIIIII", 5, 50, 0, 1, 0, 0)),
            sub("NAM1", b" \x00"),
            sub("NAM2", b"\x00"),
            sub("NAM3", b"\x00"),
            *npc_eligibility_ctdas(),
            *ctda_min_rel_rank(G_MIN_REL_RANK),
            ctda_global_eq(G_DIALOGUE_MODE, 0.0),
        ],
    )
    classic_dial_rec = rec(
        "DIAL",
        classic_topic_id,
        [
            sub("EDID", zstr("ORDO_OpenMenuTopic")),
            sub("FULL", zstr("Something else... (Romance)")),
            sub("PNAM", struct.pack("<f", 1.0)),
            sub("BNAM", struct.pack("<I", classic_branch_id)),
            sub("QNAM", struct.pack("<I", classic_quest_id)),
            sub("DATA", b"\x00\x00\x00\x00"),
            sub("SNAM", b"CUST"),
            sub("TIFC", struct.pack("<I", 1)),
        ],
    )
    classic_dial_block = classic_dial_rec + grup(struct.pack("<I", classic_topic_id), 7, classic_info_rec)

    # 3. Dialogue Tree DIAL + INFOs
    next_info_id = [0x01000860]
    dial_blocks: list[bytes] = [classic_dial_block]
    dial_record_count = 2  # classic DIAL + INFO

    def add_dial(dial_id: int, edid: str, full: str, priority: float, infos: list[dict]) -> None:
        nonlocal dial_record_count
        block, cnt = make_dial_with_infos(
            dial_id, edid, full, priority, tree_branch_id, tree_quest_id, infos, next_info_id
        )
        dial_blocks.append(block)
        dial_record_count += cnt

    # Shared TCLT targets
    tclt_main = [T_CAT_ROMANCE, T_CAT_INTERACT, T_RETURN_MAIN]
    tclt_start_sex = [T_HAVE_SEX, T_CANCEL_SEX, T_RETURN_MAIN]
    tclt_apologize = [T_CAT_ROMANCE, T_CAT_INTERACT, T_APOLOGIZE, T_GIFT_APOLOGY, T_RETURN_MAIN]
    tclt_romance = [T_SEDUCE, T_KISS, T_CAT_PROSTITUTION, T_BACK_TO_MAIN]
    tclt_solicit = [T_SOLICIT, T_BACK_TO_ROMANCE]
    tclt_solicit_specific = [T_SOLICIT_VAGINAL, T_SOLICIT_HANDJOB, T_SOLICIT_BLOWJOB, T_BACK_TO_ROMANCE]
    tclt_interact = [T_CAT_INQUIRE, T_CAT_RELATIONSHIP, T_CAT_SAY, T_GIVE_GIFT, T_BACK_TO_MAIN]
    tclt_interact_or_apol = [
        T_CAT_INQUIRE,
        T_CAT_RELATIONSHIP,
        T_CAT_SAY,
        T_GIVE_GIFT,
        T_BACK_TO_MAIN,
        T_APOLOGIZE,
        T_GIFT_APOLOGY,
        T_EXIT_APOLOGIZE,
    ]
    tclt_inquire = [T_INQ_EXP, T_INQ_REL, T_INQ_SEXUALITY, T_BACK_TO_INTERACT]
    tclt_relationship = [T_REL_PARTNER, T_REL_MARRIAGE_INTEREST, T_REL_PROPOSE, T_REL_MEAL, T_REL_STORE_MONEY, T_BACK_TO_INTERACT]
    tclt_talk = [T_COMPLIMENT, T_INSULT, T_BACK_TO_INTERACT]

    base_entry_conds = [
        *npc_eligibility_ctdas(),
        *ctda_min_rel_rank(G_MIN_REL_RANK),
        ctda_global_eq(G_DIALOGUE_MODE, 1.0),
    ]

    # Entry topic
    add_dial(
        T_ENTRY,
        "ORDO_T_Entry",
        "Something else... (Romance)",
        1.0,
        [
            {
                "goodbye": True,
                "action_id": ACT_RANDOM_KISS,
                "conditions": [*base_entry_conds, ctda_global_eq(G_RANDOM_KISS, 1.0)],
            },
            {
                "goodbye": False,
                "action_id": ACT_ENTER_TREE_QUIET,
                "tclt": tclt_start_sex,
                "conditions": [*base_entry_conds, ctda_global_eq(G_ROOT_PAGE, 1.0)],
            },
            {
                "goodbye": False,
                "action_id": ACT_ENTER_TREE_QUIET,
                "tclt": [T_APOLOGIZE, T_GIFT_APOLOGY, T_RETURN_MAIN],
                "conditions": [*base_entry_conds, ctda_global_eq(G_ROOT_PAGE, 2.0)],
            },
            {
                "goodbye": False,
                "action_id": ACT_ENTER_TREE_MAIN,
                "tclt": tclt_main,
                "conditions": base_entry_conds,
            },
        ],
    )

    # PageMain
    add_dial(
        T_CAT_ROMANCE,
        "ORDO_T_CatRomance",
        "Romance...",
        50.0,
        [
            {
                "action_id": ACT_NAV_ROMANCE,
                "tclt": tclt_romance,
                "conditions": [ctda_global_eq(G_ROOT_PAGE, 0.0)],
            }
        ],
    )
    add_dial(
        T_CAT_INTERACT,
        "ORDO_T_CatInteract",
        "Interact...",
        45.0,
        [
            {
                "action_id": ACT_NAV_INTERACT,
                "tclt": tclt_interact,
                "conditions": [ctda_global_eq(G_ROOT_PAGE, 0.0)],
            }
        ],
    )
    add_dial(
        T_RETURN_MAIN,
        "ORDO_T_ReturnMain",
        "Never mind.",
        10.0,
        [{}],
    )

    # PageStartSex
    add_dial(
        T_HAVE_SEX,
        "ORDO_T_HaveSex",
        "Have sex",
        50.0,
        [{"goodbye": True, "action_id": ACT_START_SEX}],
    )
    add_dial(
        T_CANCEL_SEX,
        "ORDO_T_CancelSex",
        "Cancel sex",
        40.0,
        [{"goodbye": True, "action_id": ACT_CANCEL_SEX}],
    )

    # PageApologize
    add_dial(
        T_APOLOGIZE,
        "ORDO_T_Apologize",
        "Apologize",
        50.0,
        [
            {
                "action_id": ACT_APOLOGIZE,
                "tclt": tclt_apologize,
                "conditions": [ctda_global_eq(G_ROOT_PAGE, 2.0)],
            }
        ],
    )
    add_dial(
        T_GIFT_APOLOGY,
        "ORDO_T_GiftApology",
        "Give a gift (Apology)",
        40.0,
        [
            {
                "goodbye": True,
                "action_id": ACT_GIFT_APOLOGY,
                "conditions": [ctda_global_eq(G_ROOT_PAGE, 2.0)],
            }
        ],
    )
    add_dial(
        T_EXIT_APOLOGIZE,
        "ORDO_T_ExitApologize",
        "Never mind.",
        10.0,
        [{"conditions": [ctda_global_eq(G_ROOT_PAGE, 2.0)]}],
    )

    # PageRomance
    seduce_infos = []
    for followed, base_label in ((0, "Try to seduce"), (1, "Invite to group sex")):
        for code in (0, 1, 2, 3):
            seduce_infos.append(
                {
                    "goodbye": True,
                    "action_id": ACT_SEDUCE,
                    "conditions": [
                        ctda_global_eq(G_IS_FOLLOWED, float(followed)),
                        ctda_global_eq(G_CHANCE_SEDUCE, float(code)),
                    ],
                    "prompt": base_label + chance_suffix(code),
                }
            )
    add_dial(T_SEDUCE, "ORDO_T_Seduce", "Try to seduce", 50.0, seduce_infos)

    kiss_infos = [
        {
            "goodbye": True,
            "action_id": ACT_KISS,
            "conditions": [ctda_global_eq(G_CHANCE_KISS, float(code))],
            "prompt": "Try to kiss" + chance_suffix(code),
        }
        for code in (0, 1, 2, 3)
    ]
    add_dial(T_KISS, "ORDO_T_Kiss", "Try to kiss", 45.0, kiss_infos)

    add_dial(
        T_CAT_PROSTITUTION,
        "ORDO_T_CatProstitution",
        "Prostitution...",
        40.0,
        [
            {
                "action_id": ACT_NAV_PROSTITUTION,
                "tclt": tclt_solicit,
                "conditions": [ctda_global_eq(G_IS_PROSTITUTE, 1.0)],
            }
        ],
    )
    add_dial(
        T_BACK_TO_MAIN,
        "ORDO_T_BackToMain",
        "Back",
        10.0,
        [
            {
                "tclt": tclt_main,
                "conditions": [ctda_global_eq(G_ROOT_PAGE, 0.0)],
            }
        ],
    )

    # PageSolicit & PageSolicitSpecific
    add_dial(
        T_SOLICIT,
        "ORDO_T_Solicit",
        "Solicit (<Global=ORDO_G_CostMin> - <Global=ORDO_G_CostVaginal> septims)",
        50.0,
        [{"action_id": ACT_NAV_SOLICIT, "tclt": tclt_solicit_specific}],
    )
    add_dial(
        T_BACK_TO_ROMANCE,
        "ORDO_T_BackToRomance",
        "Back",
        10.0,
        [{"tclt": tclt_romance}],
    )
    add_dial(
        T_SOLICIT_VAGINAL,
        "ORDO_T_SolicitVaginal",
        "Vaginal / Anything (<Global=ORDO_G_CostVaginal> septims)",
        50.0,
        [{"goodbye": True, "action_id": ACT_SOLICIT_VAGINAL}],
    )
    add_dial(
        T_SOLICIT_HANDJOB,
        "ORDO_T_SolicitHandjob",
        "Hand job (<Global=ORDO_G_CostHandjob> septims)",
        45.0,
        [{"goodbye": True, "action_id": ACT_SOLICIT_HANDJOB}],
    )
    add_dial(
        T_SOLICIT_BLOWJOB,
        "ORDO_T_SolicitBlowjob",
        "Blow job (<Global=ORDO_G_CostBlowjob> septims)",
        40.0,
        [{"goodbye": True, "action_id": ACT_SOLICIT_BLOWJOB}],
    )

    # PageInteract
    add_dial(
        T_CAT_INQUIRE,
        "ORDO_T_CatInquire",
        "Inquire...",
        50.0,
        [{"tclt": tclt_inquire, "conditions": [ctda_global_eq(G_ROOT_PAGE, 0.0)]}],
    )
    add_dial(
        T_CAT_RELATIONSHIP,
        "ORDO_T_CatRelationship",
        "Relationship...",
        45.0,
        [
            {
                "action_id": ACT_NAV_RELATIONSHIP,
                "tclt": tclt_relationship,
                "conditions": [ctda_global_eq(G_ROOT_PAGE, 0.0)],
            }
        ],
    )
    add_dial(
        T_CAT_SAY,
        "ORDO_T_CatSay",
        "Say something...",
        40.0,
        [{"tclt": tclt_talk, "conditions": [ctda_global_eq(G_ROOT_PAGE, 0.0)]}],
    )
    add_dial(
        T_GIVE_GIFT,
        "ORDO_T_GiveGift",
        "Give a gift",
        35.0,
        [{"goodbye": True, "action_id": ACT_GIFT, "conditions": [ctda_global_eq(G_ROOT_PAGE, 0.0)]}],
    )

    # PageInquire
    add_dial(
        T_INQ_EXP,
        "ORDO_T_InqExp",
        "Ask about sexual experience",
        50.0,
        [
            {
                "action_id": ACT_INQ_EXP,
                "tclt": tclt_interact_or_apol,
                "conditions": [ctda_global_eq(G_CHANCE_INQUIRE, 0.0)],
                "prompt": "Ask about sexual experience",
            },
            {
                "action_id": ACT_INQ_EXP,
                "tclt": tclt_interact_or_apol,
                "conditions": [ctda_global_eq(G_CHANCE_INQUIRE, 1.0)],
                "prompt": "Ask about sexual experience (No chance)",
            },
            {
                "action_id": ACT_INQ_EXP,
                "tclt": tclt_interact_or_apol,
                "conditions": [ctda_global_ge(G_CHANCE_INQUIRE, 2.0)],
                "prompt": "Ask about sexual experience (High chance)",
            },
        ],
    )
    add_dial(
        T_INQ_REL,
        "ORDO_T_InqRel",
        "Ask about current relationships",
        45.0,
        [
            {
                "action_id": ACT_INQ_REL,
                "tclt": tclt_interact,
                "conditions": [ctda_global_eq(G_CHANCE_INQUIRE, 0.0)],
                "prompt": "Ask about current relationships",
            },
            {
                "action_id": ACT_INQ_REL,
                "tclt": tclt_interact,
                "conditions": [ctda_global_ge(G_CHANCE_INQUIRE, 1.0)],
                "prompt": "Ask about current relationships (High chance)",
            },
        ],
    )
    add_dial(
        T_INQ_SEXUALITY,
        "ORDO_T_InqSexuality",
        "Ask about sexuality",
        40.0,
        [
            {
                "action_id": ACT_INQ_SEXUALITY,
                "tclt": tclt_interact_or_apol,
                "conditions": [ctda_global_eq(G_CHANCE_INQUIRE, 0.0)],
                "prompt": "Ask about sexuality",
            },
            {
                "action_id": ACT_INQ_SEXUALITY,
                "tclt": tclt_interact_or_apol,
                "conditions": [ctda_global_eq(G_CHANCE_INQUIRE, 1.0)],
                "prompt": "Ask about sexuality (No chance)",
            },
            {
                "action_id": ACT_INQ_SEXUALITY,
                "tclt": tclt_interact_or_apol,
                "conditions": [ctda_global_ge(G_CHANCE_INQUIRE, 2.0)],
                "prompt": "Ask about sexuality (High chance)",
            },
        ],
    )
    add_dial(
        T_BACK_TO_INTERACT,
        "ORDO_T_BackToInteract",
        "Back",
        10.0,
        [{"tclt": tclt_interact}],
    )

    # PageRelationship
    partner_infos = [
        {
            "goodbye": True,
            "action_id": ACT_CONFESS_LOVE,
            "conditions": [
                ctda_global_eq(G_IS_PARTNER, 0.0),
                ctda_global_eq(G_CHANCE_ASK_OUT, float(code)),
            ],
            "prompt": "Confess love" + chance_suffix(code),
        }
        for code in (0, 1, 2, 3)
    ]
    partner_infos.extend(
        [
            {
                "goodbye": True,
                "action_id": ACT_BREAKUP,
                "conditions": [
                    ctda_global_eq(G_IS_PARTNER, 1.0),
                    ctda_global_eq(G_IS_PLAYER_SPOUSE, 0.0),
                ],
                "prompt": "Break up",
            },
            {
                "goodbye": True,
                "action_id": ACT_BREAKUP,
                "conditions": [
                    ctda_global_eq(G_IS_PARTNER, 1.0),
                    ctda_global_eq(G_IS_PLAYER_SPOUSE, 1.0),
                ],
                "prompt": "Divorce",
            },
        ]
    )
    add_dial(T_REL_PARTNER, "ORDO_T_RelPartner", "Confess love", 50.0, partner_infos)

    marriage_interest_infos = [
        {
            "action_id": ACT_MARRIAGE_INTEREST,
            "tclt": tclt_relationship,
            "conditions": [
                ctda_global_eq(G_SHOW_MARRY, 1.0),
                ctda_global_eq(G_CHANCE_PROPOSE, float(code)),
            ],
            "prompt": "Ask about marriage interest" + chance_suffix(code),
        }
        for code in (0, 1, 2, 3)
    ]
    add_dial(
        T_REL_MARRIAGE_INTEREST,
        "ORDO_T_RelMarriageInterest",
        "Ask about marriage interest",
        45.0,
        marriage_interest_infos,
    )

    propose_infos = [
        {
            "goodbye": True,
            "action_id": ACT_PROPOSE,
            "conditions": [
                ctda_global_eq(G_SHOW_MARRY, 1.0),
                ctda_global_eq(G_CHANCE_PROPOSE, float(code)),
            ],
            "prompt": "Propose marriage" + chance_suffix(code),
        }
        for code in (0, 1, 2, 3)
    ]
    add_dial(T_REL_PROPOSE, "ORDO_T_RelPropose", "Propose marriage", 40.0, propose_infos)

    add_dial(
        T_REL_MEAL,
        "ORDO_T_RelMeal",
        "Ask for homemade meal",
        45.0,
        [{"goodbye": True, "action_id": ACT_MEAL, "conditions": [ctda_global_eq(G_SHOW_MEAL, 1.0)]}],
    )
    add_dial(
        T_REL_STORE_MONEY,
        "ORDO_T_RelStoreMoney",
        "Ask for store money",
        40.0,
        [{"goodbye": True, "action_id": ACT_STORE_MONEY, "conditions": [ctda_global_eq(G_SHOW_SHOP_MONEY, 1.0)]}],
    )

    # PageTalk
    add_dial(
        T_COMPLIMENT,
        "ORDO_T_Compliment",
        "Compliment",
        50.0,
        [
            {
                "action_id": ACT_COMPLIMENT,
                "tclt": tclt_interact_or_apol,
                "conditions": [ctda_global_eq(G_CAN_COMPLIMENT, 1.0)],
            }
        ],
    )
    add_dial(
        T_INSULT,
        "ORDO_T_Insult",
        "Insult",
        45.0,
        [{"action_id": ACT_INSULT, "tclt": tclt_interact_or_apol}],
    )

    dial_grup = grup(b"DIAL", 0, b"".join(dial_blocks))

    # 4. QUST GRUP (classic quest preserved + MCM quest + Tree quest)
    classic_qust_vmad = (
        struct.pack("<HHH", 5, 2, 1)
        + wstr("ORDO_QuestScript")
        + struct.pack("<BH", 0, 0)
        + struct.pack("<BHHH", 2, 0, 0, 0)
    )
    classic_qust_rec = rec(
        "QUST",
        classic_quest_id,
        [
            sub("EDID", zstr("ORDO_DialogueQuest")),
            sub("VMAD", classic_qust_vmad),
            sub("FULL", zstr("ORomance+ in Dialogue")),
            sub("DNAM", struct.pack("<HBBII", 0x0011, 0, 0, 0, 0)),
            sub("NEXT", b""),
        ],
    )

    mcm_qust_rec = rec(
        "QUST",
        mcm_quest_id,
        [
            sub("EDID", zstr("ORDO_MCMQuest")),
            sub("VMAD", make_qust_alias_vmad(mcm_quest_id, "ORDO_MCM", [], "SKI_PlayerLoadGameAlias")),
            sub("FULL", zstr("ORomance+ in Dialogue MCM")),
            sub("DNAM", struct.pack("<HBBII", 0x0011, 0, 0, 0, 0)),
            sub("NEXT", b""),
            *make_player_alias_subrecords(),
        ],
    )

    tree_qust_rec = rec(
        "QUST",
        tree_quest_id,
        [
            sub("EDID", zstr("ORDO_TreeQuest")),
            sub(
                "VMAD",
                make_qust_alias_vmad(tree_quest_id, "ORDO_TreeScript", tree_prop_map, "ORDO_PlayerAliasScript"),
            ),
            sub("FULL", zstr("ORomance+ in Dialogue Tree")),
            sub("DNAM", struct.pack("<HBBII", 0x0011, 0, 0, 0, 0)),
            sub("QTGL", struct.pack("<I", G_COST_MIN)),
            sub("QTGL", struct.pack("<I", G_COST_VAGINAL)),
            sub("QTGL", struct.pack("<I", G_COST_HANDJOB)),
            sub("QTGL", struct.pack("<I", G_COST_BLOWJOB)),
            sub("NEXT", b""),
            *make_player_alias_subrecords(),
        ],
    )
    qust_grup = grup(b"QUST", 0, classic_qust_rec + mcm_qust_rec + tree_qust_rec)

    # 5. DLBR GRUP
    classic_dlbr_rec = rec(
        "DLBR",
        classic_branch_id,
        [
            sub("EDID", zstr("ORDO_OpenMenuBranch")),
            sub("QNAM", struct.pack("<I", classic_quest_id)),
            sub("TNAM", struct.pack("<I", 0)),
            sub("DNAM", struct.pack("<I", 1)),
            sub("SNAM", struct.pack("<I", classic_topic_id)),
        ],
    )
    tree_dlbr_rec = rec(
        "DLBR",
        tree_branch_id,
        [
            sub("EDID", zstr("ORDO_TreeBranch")),
            sub("QNAM", struct.pack("<I", tree_quest_id)),
            sub("TNAM", struct.pack("<I", 0)),
            sub("DNAM", struct.pack("<I", 1)),
            sub("SNAM", struct.pack("<I", T_ENTRY)),
        ],
    )
    dlbr_grup = grup(b"DLBR", 0, classic_dlbr_rec + tree_dlbr_rec)

    # 6. DLVW GRUP
    classic_dlvw_rec = rec(
        "DLVW",
        classic_view_id,
        [
            sub("EDID", zstr("ORDO_DialogueView")),
            sub("QNAM", struct.pack("<I", classic_quest_id)),
            sub("BNAM", struct.pack("<I", classic_branch_id)),
            sub("ENAM", struct.pack("<I", 0)),
            sub("DNAM", b"\x00"),
        ],
    )
    tree_dlvw_rec = rec(
        "DLVW",
        tree_view_id,
        [
            sub("EDID", zstr("ORDO_TreeView")),
            sub("QNAM", struct.pack("<I", tree_quest_id)),
            sub("BNAM", struct.pack("<I", tree_branch_id)),
            sub("ENAM", struct.pack("<I", 0)),
            sub("DNAM", b"\x00"),
        ],
    )
    dlvw_grup = grup(b"DLVW", 0, classic_dlvw_rec + tree_dlvw_rec)

    # Compute HEDR numRecords (all top-level GRUPs + child GRUPs + all non-TES4 records)
    num_top_grups = 5  # GLOB, DIAL, QUST, DLBR, DLVW
    num_dial_child_grups = len(dial_blocks)
    num_records_and_grups = (
        num_top_grups
        + num_dial_child_grups
        + len(glob_recs)
        + dial_record_count
        + 3  # QUSTs
        + 2  # DLBRs
        + 2  # DLVWs
    )
    next_obj_id = max(next_info_id[0], 0x010008D0) & 0x00FFFFFF

    tes4_rec = rec(
        "TES4",
        0,
        [
            sub("HEDR", struct.pack("<fII", 1.70, num_records_and_grups, next_obj_id)),
            sub("CNAM", zstr("Saruzoru")),
            sub(
                "SNAM",
                zstr(
                    "Adds a 'Something else... (Romance)' dialogue option to open the ORomance Plus menu or play out all ORomance Plus interactions as native Skyrim dialogue choices."
                ),
            ),
            sub("MAST", zstr("Skyrim.esm")),
            sub("DATA", struct.pack("<Q", 0)),
        ],
        flags=0x00000200,
    )

    plugin_bytes = tes4_rec + glob_grup + dial_grup + qust_grup + dlbr_grup + dlvw_grup
    with open(ESP_PATH, "wb") as f:
        f.write(plugin_bytes)

    os.makedirs(SEQ_DIR, exist_ok=True)
    with open(SEQ_PATH, "wb") as f:
        f.write(struct.pack("<III", classic_quest_id, mcm_quest_id, tree_quest_id))

    print(f"Wrote {ESP_PATH} ({len(plugin_bytes)} bytes, {num_records_and_grups} records+GRUPs)")
    print(f"Wrote {SEQ_PATH} (12 bytes)")
    validate_plugin(ESP_PATH, SEQ_PATH)


def validate_plugin(esp_path: str, seq_path: str) -> None:
    with open(esp_path, "rb") as f:
        data = f.read()

    records: dict[int, tuple[str, dict[str, list[bytes]]]] = {}
    edids: dict[int, str] = {}
    glob_edids: set[str] = set()
    dial_children: dict[int, list[int]] = {}
    total_non_tes4 = 0
    scripts_referenced: set[str] = set()

    def parse_subs(body: bytes) -> dict[str, list[bytes]]:
        out: dict[str, list[bytes]] = {}
        sp = 0
        while sp < len(body):
            assert sp + 6 <= len(body), "Truncated subrecord header"
            stag = body[sp : sp + 4].decode("ascii")
            slen = struct.unpack_from("<H", body, sp + 4)[0]
            assert sp + 6 + slen <= len(body), f"Truncated subrecord payload {stag}"
            sval = body[sp + 6 : sp + 6 + slen]
            out.setdefault(stag, []).append(sval)
            sp += 6 + slen
        assert sp == len(body)
        return out

    def walk(start: int, end: int, parent_dial: int | None = None) -> None:
        nonlocal total_non_tes4
        p = start
        while p < end:
            assert p + 24 <= end, "Truncated header"
            tag = data[p : p + 4].decode("ascii")
            size = struct.unpack_from("<I", data, p + 4)[0]
            if tag == "GRUP":
                assert p + size <= end, "Truncated GRUP"
                total_non_tes4 += 1
                gtype = struct.unpack_from("<I", data, p + 12)[0]
                child_dial = struct.unpack_from("<I", data, p + 8)[0] if gtype == 7 else parent_dial
                walk(p + 24, p + size, child_dial)
                p += size
            else:
                assert p + 24 + size <= end, f"Truncated record {tag}"
                flags, fid = struct.unpack_from("<II", data, p + 8)
                subs = parse_subs(data[p + 24 : p + 24 + size])
                if tag != "TES4":
                    total_non_tes4 += 1
                    assert 0x01000800 <= fid <= 0x01000FFF, f"FormID out of ESL range: {fid:08X}"
                    assert fid not in records, f"Duplicate FormID: {fid:08X}"
                    records[fid] = (tag, subs)
                    if "EDID" in subs:
                        edids[fid] = subs["EDID"][0].rstrip(b"\x00").decode("utf-8")
                    if tag == "GLOB":
                        glob_edids.add(edids[fid])
                    if tag == "INFO" and parent_dial is not None:
                        dial_children.setdefault(parent_dial, []).append(fid)
                else:
                    hedr_cnt = struct.unpack_from("<I", subs["HEDR"][0], 4)[0]
                    records[0] = ("TES4", subs)
                    records[-1] = ("HEDR_CNT", {"val": [struct.pack("<I", hedr_cnt)]})
                p += 24 + size
        assert p == end, "Walk alignment mismatch"

    walk(0, len(data))

    hedr_cnt = struct.unpack_from("<I", records[-1][1]["val"][0], 0)[0]
    assert hedr_cnt == total_non_tes4, f"HEDR count {hedr_cnt} != actual {total_non_tes4}"

    # Verify SEQ matches Start-Game-Enabled quests
    with open(seq_path, "rb") as f:
        seq = f.read()
    seq_ids = set(struct.unpack(f"<{len(seq) // 4}I", seq))
    for fid, (tag, subs) in list(records.items()):
        if fid <= 0:
            continue
        if tag == "QUST":
            dnam_flags = struct.unpack_from("<H", subs["DNAM"][0], 0)[0]
            if dnam_flags & 0x0001:
                assert fid in seq_ids, f"Start-game-enabled quest {fid:08X} missing from SEQ"
        elif tag == "DIAL":
            bnam = struct.unpack_from("<I", subs["BNAM"][0], 0)[0]
            qnam = struct.unpack_from("<I", subs["QNAM"][0], 0)[0]
            tifc = struct.unpack_from("<I", subs["TIFC"][0], 0)[0]
            assert records[bnam][0] == "DLBR", f"DIAL {fid:08X} bad BNAM {bnam:08X}"
            assert records[qnam][0] == "QUST", f"DIAL {fid:08X} bad QNAM {qnam:08X}"
            children = dial_children.get(fid, [])
            assert tifc == len(children), f"DIAL {fid:08X} TIFC={tifc} != children={len(children)}"
            prev_expected = 0
            for ciid in children:
                csubs = records[ciid][1]
                pnam = struct.unpack_from("<I", csubs["PNAM"][0], 0)[0]
                assert pnam == prev_expected, f"INFO {ciid:08X} PNAM={pnam:08X} != {prev_expected:08X}"
                prev_expected = ciid
                for tid_raw in csubs.get("TCLT", []):
                    tid = struct.unpack_from("<I", tid_raw, 0)[0]
                    assert records[tid][0] == "DIAL", f"INFO {ciid:08X} bad TCLT {tid:08X}"
        elif tag == "DLBR":
            qnam = struct.unpack_from("<I", subs["QNAM"][0], 0)[0]
            snam = struct.unpack_from("<I", subs["SNAM"][0], 0)[0]
            assert records[qnam][0] == "QUST"
            assert records[snam][0] == "DIAL"
        elif tag == "DLVW":
            qnam = struct.unpack_from("<I", subs["QNAM"][0], 0)[0]
            bnam = struct.unpack_from("<I", subs["BNAM"][0], 0)[0]
            assert records[qnam][0] == "QUST"
            assert records[bnam][0] == "DLBR"

        # Check local CTDAs
        for raw_c in subs.get("CTDA", []):
            assert len(raw_c) == 32, f"Bad CTDA length {len(raw_c)} in {fid:08X}"
            op_byte = raw_c[0]
            comp_u32, func_idx, p1 = struct.unpack_from("<IH2xI", raw_c, 4)
            if func_idx == FUNC_GET_GLOBAL_VALUE:
                assert records[p1][0] == "GLOB", f"CTDA bad global {p1:08X} in {fid:08X}"
            if op_byte & FLAG_USE_GLOBAL:
                assert records[comp_u32][0] == "GLOB", f"CTDA bad UseGlobal {comp_u32:08X} in {fid:08X}"
            if func_idx == FUNC_GET_RELATIONSHIP_RANK:
                assert p1 == FID_PLAYERREF, f"CTDA GetRelationshipRank bad p1 {p1:08X} in {fid:08X}"

        # Check <Global=...> tags against QTGL on ORDO_TreeQuest
        for txt_sub in ("FULL", "RNAM"):
            for raw_s in subs.get(txt_sub, []):
                s = raw_s.rstrip(b"\x00").decode("utf-8", errors="replace")
                for m in re.finditer(r"<Global=([^>]+)>", s):
                    gname = m.group(1)
                    assert gname in glob_edids, f"Unknown global tag {gname}"
                    tree_qtgls = {
                        edids[struct.unpack_from("<I", q, 0)[0]]
                        for q in records[0x01000806][1].get("QTGL", [])
                    }
                    assert gname in tree_qtgls, f"Global {gname} missing from ORDO_TreeQuest QTGL"

        # Collect VMAD scripts (first script in each VMAD, plus alias scripts in QUST)
        if "VMAD" in subs:
            vmad = subs["VMAD"][0]
            scount = struct.unpack_from("<H", vmad, 4)[0]
            p = 6
            for _ in range(scount):
                nlen = struct.unpack_from("<H", vmad, p)[0]
                scripts_referenced.add(vmad[p + 2 : p + 2 + nlen].decode("ascii"))
                break
            if tag == "QUST" and b"ORDO_PlayerAliasScript" in vmad:
                scripts_referenced.add("ORDO_PlayerAliasScript")

    # Verify compiled .pex existence for our custom scripts
    for sname in sorted(scripts_referenced):
        if sname == "SKI_PlayerLoadGameAlias":
            continue
        pex_path = os.path.join(SCRIPTS_DIR, f"{sname}.pex")
        assert os.path.isfile(pex_path), f"Missing compiled script: {pex_path}"

    print(
        f"Validation PASSED: {len(records) - 2} records, {len(dial_children)} DIALs, "
        f"{len(glob_edids)} GLOBs, scripts={sorted(scripts_referenced)}"
    )


if __name__ == "__main__":
    build_plugin()
