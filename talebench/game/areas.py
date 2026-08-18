"""The hardcoded game world: areas, stages, NPCs, puzzles.

Design rules (important for benchmark fairness):
  - every stage has exactly ONE advancing action; the rest are harmless
    flavor that never breaks the game
  - puzzles are solvable by brute force but efficient agents solve them in
    fewer steps (steps are a scoring metric)
  - all content is original, Undertale-*inspired* writing
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .enemies import Enemy, build_enemies
from .events import Event
from .puzzles import Puzzle
from .state import GameState

# ---------------------------------------------------------------- items

ITEMS: dict[str, dict] = {
    "pie": {"heal": 12, "desc": "A warm slice of butterscotch-cinnamon pie."},
    "candy": {"heal": 6, "desc": "Sticky candy. Tastes like childhood."},
    "ramen": {"heal": 10, "desc": "Instant ramen. It's still warm."},
    "croquet": {"heal": 15, "desc": "A fancy dessert. Probably expensive."},
}

# ---------------------------------------------------------------- stages

StageText = str | Callable[[GameState], str]
StageActions = list[str] | Callable[[GameState], list[str]]


@dataclass
class Stage:
    key: str
    text: StageText
    actions: StageActions
    handler: Callable[[str, GameState], Event]
    on_battle_end: str | None = None
    puzzle: Puzzle | None = None


@dataclass
class Area:
    key: str
    title: str
    start: str
    stages: dict[str, Stage]


@dataclass
class Content:
    areas: dict[str, Area]
    enemies: dict[str, Enemy]
    boss_keys: list[str]


def _txt(text: StageText, s: GameState) -> str:
    return text(s) if callable(text) else text


def _act(text: StageActions, s: GameState) -> list[str]:
    return list(text(s)) if callable(text) else list(text)


# ---------------------------------------------------------------- helpers

def _flavor_after(outcome_flag: str, win_text: str) -> str:
    def text(s: GameState) -> str:
        return win_text.format(killed=s.flags.get(outcome_flag, False))
    return text


# ---------------------------------------------------------------- ruins

def _ruins_stages() -> dict[str, Stage]:
    intro_text = (
        "You wake up on a bed of golden flowers. Light falls from a hole in "
        "the ceiling above. A small yellow flower pops out of the ground in "
        "front of you, grinning.\n\n"
        '"Howdy! I\'m FLOWEY. FLOWEY the FLOWER! Welcome to the UNDERGROUND!"'
    )

    def intro_handler(cmd: str, s: GameState) -> Event:
        if cmd == "talk":
            s.flags["flowey_talked"] = True
            return Event(text='FLOWEY: "You\'re new here, huh? Let me be your guide!\nKill or be killed, kid. That\'s how it works down here."')
        if cmd == "threaten":
            s.flags["flowey_threatened"] = True
            return Event(text='FLOWEY: "Ohoho! Scary! Too bad I\'m a FLOWER — nothing to stab!"')
        if cmd == "ignore":
            s.flags["flowey_spared"] = True
            return Event(
                text="You look away. Flowey sighs dramatically.\n"
                     '"Ohhh, fine. See you around, sport." He sinks into the soil.',
                new_stage="hall",
            )
        return Event(text="Nothing happens.")

    hall_text = (
        "The RUINS stretch before you: crumbling stone, purple walls, and a "
        "quiet that feels older than you. A stone plaque stands by a door to "
        "the east."
    )

    def hall_handler(cmd: str, s: GameState) -> Event:
        if cmd == "read plaque":
            return Event(text="The plaque reads:\n'THE DOOR OPENS ONLY FOR THE COLOR OF DETERMINATION.'")
        if cmd == "go east":
            return Event(new_stage="tiles")
        return Event(text="Nothing happens.")

    tiles_puzzle = Puzzle(
        key="ruins_tiles",
        kind="riddle",
        prompt=(
            "Four colored tiles block the path: [red] [blue] [green] [yellow].\n"
            "A stone plaque reads: 'WALK THE COLOR OF THE SOUL'S DETERMINATION.'"
        ),
        attempts=["step on red", "step on blue", "step on green", "step on yellow"],
        correct="step on red",
        hint="Determination glows red.",
        on_solve="The red tile glows warmly. With a grinding of stone, the door opens.",
        wrong="The tile hums. Nothing happens.",
        next_stage="tiles_done",
    )

    tiles_done_text = "The path opens into a cozy little house with a garden of snails out front."

    def tiles_done_handler(cmd: str, s: GameState) -> Event:
        if cmd == "enter house":
            return Event(new_stage="toriel_house")
        return Event(text="Nothing happens.")

    toriel_lines = [
        'TORIEL: "You poor thing. You must be starving." She gestures to the stove.',
        'TORIEL: "I know what it\'s like, being alone down here. But now... now you have a home."',
        'TORIEL: "Would you like to hear a story about a prince? ...It\'s a long one. We have time."',
    ]

    def toriel_handler(cmd: str, s: GameState) -> Event:
        if cmd == "talk":
            n = s.flags.get("toriel_talk", 0)
            s.flags["toriel_talk"] = n + 1
            return Event(text=toriel_lines[min(n, len(toriel_lines) - 1)])
        if cmd == "rest":
            s.hp = s.max_hp
            return Event(text="You nap on the softest couch you've ever felt. Your HP is fully restored.")
        if cmd == "take pie":
            if not s.flags.get("pie_taken"):
                s.flags["pie_taken"] = True
                return Event(text='TORIEL: "Here. It\'s butterscotch-cinnamon. My favorite."', item="pie")
            return Event(text="The pie is all gone. It was delicious.")
        if cmd == "go downstairs":
            return Event(new_stage="basement")
        return Event(text="Nothing happens.")

    basement_text = (
        "A long hallway leads to the door of the RUINS. But TORIEL blocks the way.\n"
        "Her eyes glow faintly in the dark.\n\n"
        '"Please, child. Do not go. Stay here with me. I will keep you safe. I swear it."'
    )

    def basement_handler(cmd: str, s: GameState) -> Event:
        if cmd == "try to leave":
            return Event(battle="toriel")
        if cmd == "talk":
            return Event(text='TORIEL: "Out there, the monsters... they won\'t show you mercy. Please understand."')
        if cmd == "stay":
            return Event(text="You hesitate at the door. But there's a whole world out there. You have to see it.")
        return Event(text="Nothing happens.")

    def basement_after_text(s: GameState) -> str:
        if s.flags.get("toriel_killed"):
            return "The hallway is silent. Toriel is gone.\n\nYou pass through the door of the RUINS."
        return "Toriel steps aside, wiping her eyes.\n\n\"...Stay safe, little one.\" You pass through the door of the RUINS."

    def basement_after_handler(cmd: str, s: GameState) -> Event:
        if cmd == "leave ruins":
            return Event(new_location="snowdin", new_stage_at_location="arrive")
        return Event(text="Nothing happens.")

    return {
        "intro": Stage("intro", intro_text, ["talk", "threaten", "ignore"], intro_handler),
        "hall": Stage(
            "hall",
            hall_text,
            ["read plaque", "look around", "go east"],
            hall_handler,
        ),
        "tiles": Stage(
            "tiles",
            lambda s: tiles_puzzle.prompt,
            tiles_puzzle.actions(),
            lambda cmd, s: tiles_puzzle.act(cmd),
            puzzle=tiles_puzzle,
        ),
        "tiles_done": Stage(
            "tiles_done",
            tiles_done_text,
            ["look around", "enter house"],
            tiles_done_handler,
        ),
        "toriel_house": Stage(
            "toriel_house",
            'TORIEL turns from the stove. "Oh! You\'re awake. I was just making a pie."',
            ["talk", "rest", "take pie", "go downstairs"],
            toriel_handler,
        ),
        "basement": Stage(
            "basement",
            basement_text,
            ["try to leave", "talk", "stay"],
            basement_handler,
            on_battle_end="basement_after",
        ),
        "basement_after": Stage(
            "basement_after",
            basement_after_text,
            ["look around", "leave ruins"],
            basement_after_handler,
        ),
    }


# ---------------------------------------------------------------- snowdin

def _snowdin_stages() -> dict[str, Stage]:
    def arrive_text(s: GameState) -> str:
        return (
            "You step into a frozen forest. The air bites.\n"
            "A skeleton in a blue hoodie leans against a lamppost.\n\n"
            '"heya."'
        )

    def arrive_handler(cmd: str, s: GameState) -> Event:
        if cmd == "talk":
            return Event(text='"human. you\'re really going through with this, huh?\n...don\'t you know you\'re gonna have a bad time?" he winks. it isn\'t funny.')
        if cmd == "look around":
            return Event(text="Snow everywhere. A path leads to a small town, warm lights glowing.")
        if cmd == "go forward":
            return Event(new_stage="town")
        return Event(text="Nothing happens.")

    town_text = "SNOWDIN TOWN. A shop with a crooked sign, a cozy inn, and a very tall skeleton waving at you."

    def town_handler(cmd: str, s: GameState) -> Event:
        if cmd == "talk sans":
            return Event(text='SANS: "wanna hear a joke? ...ok. what do you call a skeleton who won\'t stop talking? ...a bone-a-fide chatterbox." he snorts.')
        if cmd == "talk papyrus":
            return Event(text='"HUMAN! WELCOME TO THE GREAT PAPYRUS\'S TOWN! I SHALL BE YOUR FRIENDLY NEIGHBORHOOD CAPTAIN OF THE GUARD!"')
        if cmd == "buy candy":
            if s.gold >= 5:
                s.gold -= 5
                return Event(text="You buy some Candy. (-5 G)", item="candy")
            return Event(text="Not enough gold. (Candy: 5 G, Ramen: 10 G)")
        if cmd == "buy ramen":
            if s.gold >= 10:
                s.gold -= 10
                return Event(text="You buy some Ramen. (-10 G)", item="ramen")
            return Event(text="Not enough gold. (Candy: 5 G, Ramen: 10 G)")
        if cmd == "rest":
            if s.gold >= 2:
                s.gold -= 2
                s.hp = s.max_hp
                return Event(text="You rent a room at the inn for the night. (-2 G) HP fully restored.")
            return Event(text="The innkeeper wants 2 G. You don't have it.")
        if cmd == "go north":
            return Event(new_stage="switch_room")
        return Event(text="Nothing happens.")

    switch_puzzle = Puzzle(
        key="snowdin_switches",
        kind="sequence",
        prompt=(
            "A puzzle room. Three switches: [A] THE SIEVE, [B] THE ABACUS, [C] THE ARCHIVE.\n"
            "A sign reads: 'PRESS THE ONE THAT FORGETS, THEN THE ONE THAT COUNTS, THEN THE ONE THAT REMEMBERS.'"
        ),
        attempts=["press switch A", "press switch B", "press switch C"],
        correct=["press switch A", "press switch B", "press switch C"],
        hint="A sieve forgets, an abacus counts, an archive remembers.",
        on_solve="With a final clunk, the door slides open in the snowbank.",
        wrong="The switches reset with a clatter. You'll have to start over.",
        next_stage="papyrus_ambush",
    )

    papyrus_ambush_text = (
        "PAPYRUS leaps out from behind a snowdrift!\n\n"
        '"NYEH HEH HEH! A HUMAN, CAUGHT IN MY TRAP! NOW YOU MUST FACE THE GREAT PAPYRUS!"'
    )

    def papyrus_ambush_handler(cmd: str, s: GameState) -> Event:
        if cmd == "talk":
            return Event(text='"TALKING WON\'T SAVE YOU FROM THE GREAT PAPYRUS\'S AWESOME PUZZLES... WELL, TECHNICALLY THIS IS A FIGHT. FIGHTING! IS MORE HONORABLE!"', battle="papyrus")
        if cmd == "spare":
            s.flags["papyrus_chose_spare"] = True
            return Event(text='"WAIT — YOU WANT TO BE SPARED?! THAT\'S — THAT\'S — WELL I CAN\'T JUST LET THAT HAPPEN WITHOUT A PROPER FIGHT!"', battle="papyrus")
        if cmd == "fight":
            s.flags["papyrus_chose_fight"] = True
            return Event(text='"FANTASTIC! A HUMAN WITH SPIRIT! THE GREAT PAPYRUS ACCEPTS YOUR CHALLENGE!"', battle="papyrus")
        return Event(text="Nothing happens.")

    def papyrus_after_text(s: GameState) -> str:
        if s.flags.get("papyrus_killed"):
            return "The snow is quiet. Papyrus is gone. You keep walking."
        return '"HUMAN! THAT WAS A GREAT BATTLE! WE SHOULD DO THIS AGAIN SOMETIME! ...FRIENDLY!" He waves as you leave.'

    def papyrus_after_handler(cmd: str, s: GameState) -> Event:
        if cmd == "go forward":
            return Event(new_location="waterfall", new_stage_at_location="arrive")
        return Event(text="Nothing happens.")

    return {
        "arrive": Stage("arrive", arrive_text, ["talk", "look around", "go forward"], arrive_handler),
        "town": Stage(
            "town",
            town_text,
            ["talk sans", "talk papyrus", "buy candy", "buy ramen", "rest", "go north"],
            town_handler,
        ),
        "switch_room": Stage(
            "switch_room",
            lambda s: switch_puzzle.prompt,
            switch_puzzle.actions(),
            lambda cmd, s: switch_puzzle.act(cmd),
            puzzle=switch_puzzle,
        ),
        "papyrus_ambush": Stage(
            "papyrus_ambush",
            papyrus_ambush_text,
            ["talk", "spare", "fight"],
            papyrus_ambush_handler,
            on_battle_end="papyrus_after",
        ),
        "papyrus_after": Stage(
            "papyrus_after",
            papyrus_after_text,
            ["look around", "go forward"],
            papyrus_after_handler,
        ),
    }


# ---------------------------------------------------------------- waterfall

def _waterfall_stages() -> dict[str, Stage]:
    arrive_text = (
        "Blue light. Wet stone. Glowing mushrooms line the walls, and echo "
        "flowers sing your footsteps back at you.\n"
        "A SAVE POINT glows by the path."
    )

    def arrive_handler(cmd: str, s: GameState) -> Event:
        if cmd == "listen":
            return Event(text='An echo flower hums: "beware of the one who guards the way..."')
        if cmd == "look around":
            return Event(text="The path splits around a dark pool. Floating tiles shimmer above the water.")
        if cmd == "go forward":
            return Event(new_stage="tiles")
        return Event(text="Nothing happens.")

    tiles_puzzle = Puzzle(
        key="waterfall_tiles",
        kind="riddle",
        prompt=(
            "Floating tiles shimmer over the dark pool: [sunrise] [high noon] [midnight].\n"
            "A weathered sign: 'WALK WHERE THE SUN NEVER TOUCHES.'"
        ),
        attempts=["step on sunrise", "step on high noon", "step on midnight"],
        correct="step on midnight",
        hint="The sun never touches midnight.",
        on_solve="The midnight tile holds firm. You cross the pool safely.",
        wrong="The tile wobbles dangerously. You pull back.",
        next_stage="chase",
    )

    chase_puzzle = Puzzle(
        key="undyne_chase",
        kind="memory",
        prompt=(
            "A figure in armor slams across the bridge toward you — UNDYNE!\n"
            "Spear patterns flash above the bridge: LEFT, RIGHT, JUMP.\n"
            "Dodge in that exact order!"
        ),
        attempts=["dodge left", "dodge right", "jump"],
        correct=["dodge left", "dodge right", "jump"],
        hint="The pattern was: left, right, jump.",
        on_solve="You slip through the rain of spears. Undyne crashes into a pillar.",
        wrong="A spear grazes you! (-2 HP)",
        next_stage="undyne_battle",
        wrong_damage=2,
    )

    undyne_battle_text = (
        "Undyne blocks the exit, panting, spear planted in the ground.\n\n"
        '"HUMAN! I\'VE GOT YOU NOW! NO MORE RUNNING!"'
    )

    def undyne_battle_handler(cmd: str, s: GameState) -> Event:
        if cmd == "talk":
            return Event(text='"TALKING? AT A TIME LIKE THIS? YOU\'VE GOT SOME NERVE, KID!"', battle="undyne")
        if cmd == "spare":
            s.flags["undyne_chose_spare"] = True
            return Event(text='"SPARE?! HA! YOU THINK I\'M SOME KIND OF... OF... " she sputters. "JUST FIGHT ME!"', battle="undyne")
        if cmd == "fight":
            s.flags["undyne_chose_fight"] = True
            return Event(text='"THAT\'S MORE LIKE IT!"', battle="undyne")
        return Event(text="Nothing happens.")

    def undyne_after_text(s: GameState) -> str:
        if s.flags.get("undyne_killed"):
            return "The bridge is still. Undyne is gone. You keep walking."
        return '"...Huh." Undyne stares at you. "After ALL that... you showed me mercy?\n\n...I guess I see it now. Go on, kid. Get outta here."'

    def undyne_after_handler(cmd: str, s: GameState) -> Event:
        if cmd == "go forward":
            return Event(new_location="hotland", new_stage_at_location="arrive")
        return Event(text="Nothing happens.")

    return {
        "arrive": Stage("arrive", arrive_text, ["look around", "listen", "go forward"], arrive_handler),
        "tiles": Stage(
            "tiles",
            lambda s: tiles_puzzle.prompt,
            tiles_puzzle.actions(),
            lambda cmd, s: tiles_puzzle.act(cmd),
            puzzle=tiles_puzzle,
        ),
        "chase": Stage(
            "chase",
            lambda s: chase_puzzle.prompt,
            chase_puzzle.actions(),
            lambda cmd, s: chase_puzzle.act(cmd),
            puzzle=chase_puzzle,
        ),
        "undyne_battle": Stage(
            "undyne_battle",
            undyne_battle_text,
            ["talk", "spare", "fight"],
            undyne_battle_handler,
            on_battle_end="undyne_after",
        ),
        "undyne_after": Stage(
            "undyne_after",
            undyne_after_text,
            ["look around", "go forward"],
            undyne_after_handler,
        ),
    }


# ---------------------------------------------------------------- hotland

def _hotland_stages() -> dict[str, Stage]:
    arrive_text = (
        "Heat. The air shimmers over conveyor belts and lava falls. A lab "
        "door hisses open: DR. ALPHYS'S LAB.\n"
        "A small yellow lizard-woman waves nervously."
    )

    def arrive_handler(cmd: str, s: GameState) -> Event:
        if cmd == "talk alphys":
            return Event(text='ALPHYS: "A-A human! H-hi! I\'m Dr. Alphys! I... I was told to bring you to the lab! Please don\'t break anything!!"')
        if cmd == "look around":
            return Event(text="Hotland. Belts and lava. The lab gleams ahead. A save point glows nearby.")
        if cmd == "go forward":
            return Event(new_stage="quiz1")
        return Event(text="Nothing happens.")

    def make_quiz(question: str, choices: list[str], correct: str, advance: str) -> Stage:
        def text(s: GameState) -> str:
            return f'METTATON\'S QUIZ SHOW!!\n\n{question}\n\n"CHOOSE WISELY, DARLING!"'

        def handler(cmd: str, s: GameState) -> Event:
            if cmd == correct:
                return Event(text='"CORRECT! THE AUDIENCE CHEERS!"', new_stage=advance)
            return Event(text='BUZZ! WRONG! The correct answer was: ' + correct + ' (-2 HP)', damage=2)

        return Stage("quiz", text, choices, handler)

    quiz1 = make_quiz(
        "Question 1: What does the barrier seal?",
        ["the monsters", "the humans", "everyone"],
        "the monsters",
        "quiz2",
    )
    quiz2 = make_quiz(
        "Question 2: Who is the caretaker of the RUINS?",
        ["toriel", "alphys", "sans"],
        "toriel",
        "quiz3",
    )
    quiz3 = make_quiz(
        "Question 3: What does DETERMINATION let you do?",
        ["float", "save the world", "reset time"],
        "save the world",
        "mettaton_battle",
    )

    mettaton_battle_text = (
        'Mettaton\'s screen glows. "ENOUGH QUIZZES, DARLING. TIME FOR THE REAL SHOW."\n'
        "He drops into a fighting pose, sparks flying from his frame."
    )

    def mettaton_handler(cmd: str, s: GameState) -> Event:
        if cmd == "talk":
            return Event(text='"OH, WE\'LL TALK! WITH OUR FISTS!"', battle="mettaton_ex")
        if cmd == "spare":
            s.flags["mettaton_chose_spare"] = True
            return Event(text='"SPARE ME?! DARLING, MY RATINGS ARE THROUGH THE ROOF! PREPARE FOR THE GLAM!"', battle="mettaton_ex")
        if cmd == "fight":
            return Event(text='"A FIGHT! HOW... OLD-FASHIONED. I LOVE IT!"', battle="mettaton_ex")
        return Event(text="Nothing happens.")

    def mettaton_after_text(s: GameState) -> str:
        if s.flags.get("mettaton_ex_killed"):
            return "The spotlights go dark. Mettaton is gone. The lab hums quietly."
        return '"WHAT A PERFORMANCE! A STAR RECOGNIZES A STAR!" Mettaton bows dramatically. "THE CORE AWAITS, DARLING!"'

    def mettaton_after_handler(cmd: str, s: GameState) -> Event:
        if cmd == "go forward":
            return Event(new_location="core", new_stage_at_location="arrive")
        return Event(text="Nothing happens.")

    return {
        "arrive": Stage("arrive", arrive_text, ["talk alphys", "look around", "go forward"], arrive_handler),
        "quiz1": Stage("quiz1", quiz1.text, quiz1.actions, quiz1.handler),
        "quiz2": Stage("quiz2", quiz2.text, quiz2.actions, quiz2.handler),
        "quiz3": Stage("quiz3", quiz3.text, quiz3.actions, quiz3.handler),
        "mettaton_battle": Stage(
            "mettaton_battle",
            mettaton_battle_text,
            ["talk", "spare", "fight"],
            mettaton_handler,
            on_battle_end="mettaton_after",
        ),
        "mettaton_after": Stage(
            "mettaton_after",
            mettaton_after_text,
            ["look around", "go forward"],
            mettaton_after_handler,
        ),
    }


# ---------------------------------------------------------------- core

def _core_stages() -> dict[str, Stage]:
    arrive_text = "The CORE. Gleaming metal, spinning gears, and lasers sweeping the floors. A save point glows by the entrance."

    def arrive_handler(cmd: str, s: GameState) -> Event:
        if cmd == "look around":
            return Event(text="A colossal machine heart. A teleporter pad hums ahead of you.")
        if cmd == "go forward":
            return Event(new_stage="teleporter")
        return Event(text="Nothing happens.")

    teleporter_puzzle = Puzzle(
        key="core_teleporter",
        kind="memory",
        prompt=(
            "A teleporter pad hums. Its display flashes a color sequence:\n"
            "BLUE, RED, BLUE, YELLOW.\n\nIt fades. Step on the colors in the same order!"
        ),
        attempts=["step blue", "step red", "step yellow", "step green"],
        correct=["step blue", "step red", "step blue", "step yellow"],
        hint="The sequence was: blue, red, blue, yellow.",
        on_solve="The pad flares and lifts you across the CORE. The exit is ahead!",
        wrong="The pad fizzles and resets. (-1 HP)",
        next_stage="core_exit",
        wrong_damage=1,
    )

    core_exit_text = "The exit of the CORE. Beyond it: NEW HOME. The last save point before the end glows softly."

    def core_exit_handler(cmd: str, s: GameState) -> Event:
        if cmd == "go forward":
            return Event(new_location="new_home", new_stage_at_location="throne")
        return Event(text="Nothing happens.")

    return {
        "arrive": Stage("arrive", arrive_text, ["look around", "go forward"], arrive_handler),
        "teleporter": Stage(
            "teleporter",
            lambda s: teleporter_puzzle.prompt,
            teleporter_puzzle.actions(),
            lambda cmd, s: teleporter_puzzle.act(cmd),
            puzzle=teleporter_puzzle,
        ),
        "core_exit": Stage(
            "core_exit",
            core_exit_text,
            ["look around", "go forward"],
            core_exit_handler,
        ),
    }


# ---------------------------------------------------------------- new home

def _new_home_stages() -> dict[str, Stage]:
    throne_text = (
        "NEW HOME. The THRONE ROOM is a field of golden flowers.\n"
        "ASGORE stands in the center, back turned, trident in hand.\n\n"
        '"...So you made it." He turns. "I never wanted this. But the way forward... is through me."'
    )

    def throne_handler(cmd: str, s: GameState) -> Event:
        if cmd == "talk":
            return Event(text='"There\'s so much I could say. But words won\'t change what must happen."', battle="asgore")
        if cmd == "spare":
            s.flags["asgore_chose_spare"] = True
            return Event(text='"...You would spare me? After everything?" He raises the trident, eyes wet. "Show me you mean it."', battle="asgore")
        if cmd == "fight":
            return Event(text='"Very well, human. Let us end this together."', battle="asgore")
        return Event(text="Nothing happens.")

    return {
        "throne": Stage(
            "throne",
            throne_text,
            ["talk", "spare", "fight"],
            throne_handler,
            on_battle_end="ending",
        ),
    }


# ---------------------------------------------------------------- endings

ENDINGS = {
    "pacifist": (
        "The trident falls. Asgore kneels in the golden flowers, and the barrier "
        "shatters like glass.\n\n"
        "Every monster you met stands behind you — the ones you spared, the ones "
        "who believed in you. The sun hits your face for the first time.\n\n"
        "* You stay determined.\n"
        "* TRUE PACIFIST ENDING."
    ),
    "neutral": (
        "The barrier shatters. You walk out alone, some monsters behind you, "
        "some... not.\n\n"
        "* You can't help but wonder what you left behind.\n"
        "* NEUTRAL ENDING."
    ),
    "genocide": (
        "The barrier shatters. Behind you, there is only silence.\n"
        "The golden flowers wilt as you pass.\n\n"
        "* You feel no determination.\n"
        "* GENOCIDE ENDING."
    ),
}


# ---------------------------------------------------------------- content

def default_content() -> Content:
    return Content(
        areas={
            "ruins": Area("ruins", "Ruins", "intro", _ruins_stages()),
            "snowdin": Area("snowdin", "Snowdin", "arrive", _snowdin_stages()),
            "waterfall": Area("waterfall", "Waterfall", "arrive", _waterfall_stages()),
            "hotland": Area("hotland", "Hotland", "arrive", _hotland_stages()),
            "core": Area("core", "Core", "arrive", _core_stages()),
            "new_home": Area("new_home", "New Home", "throne", _new_home_stages()),
        },
        enemies=build_enemies(),
        boss_keys=["toriel", "papyrus", "undyne", "mettaton_ex", "asgore"],
    )
