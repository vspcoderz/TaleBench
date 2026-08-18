"""Enemy definitions for the battle system.

Every enemy follows the same shape:
  - an intro line when the battle starts
  - ACT options with reactions (some advance the spare condition)
  - a `spare_after` map telling how many times each ACT must be used
  - a list of attack "tells"; each tell is a dodge challenge with one
    correct response. Wrong dodges cost HP.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Enemy:
    key: str
    name: str
    check_text: str
    hp: int
    atk: int
    intro: str
    acts: list[str]
    act_reactions: dict[str, str]
    spare_after: dict[str, int]  # act_name -> uses required
    tells: list[dict]  # {"text", "options": [...], "correct": ...}
    kill_text: str
    spare_text: str
    flavor: list[str] = field(default_factory=list)


def _dodge(text: str, options: list[str], correct: str) -> dict:
    return {"text": text, "options": options, "correct": correct}


def build_enemies() -> dict[str, Enemy]:
    return {
        "flowey": Enemy(
            key="flowey",
            name="Flowey",
            check_text="Flowey the Flower. Looks friendly. Looks wrong.",
            hp=15,
            atk=1,
            intro="A smiling flower pops out of the ground. \"Howdy! I'm FLOWEY! FLOWEY the FLOWER!\" He giggles. \"You're new to the UNDERGROUND, aren'tcha?\"",
            acts=["talk", "threaten", "warn"],
            act_reactions={
                "talk": "You tell Flowey you don't want any trouble. He snickers. \"Aw, don't be a crybaby!\"",
                "threaten": "You threaten him. He blinks. \"Ohoho! You really think THAT'S scary?\"",
                "warn": "You warn him you're not afraid. \"Good! Being afraid is boring anyway!\"",
            },
            spare_after={"talk": 2, "warn": 1, "threaten": 2},
            tells=[
                _dodge("Flowey flings a tiny pellet at you!", ["dodge left", "dodge right", "jump"], "dodge left"),
                _dodge("He fires another pellet, lower this time.", ["duck", "jump", "dodge right"], "jump"),
            ],
            kill_text="Flowey's face drains of color. \"W-WHAT?\" The petals curl. \"You... actually did it?\" The ground swallows him.",
            spare_text="Flowey rolls his eyes. \"Ohhh, you're one of THOSE. Fine, fine. See you around, sport.\" He sinks into the soil.",
            flavor=["Flowey hums a song you almost recognize.", "He keeps glancing at the sky. There is no sky."],
        ),
        "toriel": Enemy(
            key="toriel",
            name="Toriel",
            check_text="Toriel, caretaker of the Ruins. Your only friend here.",
            hp=88,
            atk=3,
            intro="Toriel stands before the door, arms wide. \"Do not try to leave. Please... stay here with me.\" Her eyes glow faintly.",
            acts=["talk", "flirt", "console"],
            act_reactions={
                "talk": "You tell her you can't stay forever. She flinches. \"I know. I know.\"",
                "flirt": "You tell her she's a great mom. She blushes furiously. \"F-Foolish child! Focus!\"",
                "console": "You tell her it's not her fault. Her fire dims. \"...You get that from all the books I gave you?\"",
            },
            spare_after={"talk": 2, "console": 2, "flirt": 3},
            tells=[
                _dodge("Toriel raises a hand, fire gathering around her palm.", ["dodge left", "dodge right", "jump"], "dodge right"),
                _dodge("A ring of fire sweeps toward you.", ["duck", "jump", "dodge left"], "jump"),
                _dodge("She aims a small burst of fire directly at you.", ["dodge right", "dodge left", "stand still"], "dodge left"),
            ],
            kill_text="The fire in her hands goes out. She looks at you, surprised, then soft. \"...Be good, alright?\" She sinks down gently.",
            spare_text="Her fire sputters out. She sighs. \"You really are determined, aren't you?\" She steps aside. \"Stay safe, little one.\"",
            flavor=["Toriel almost smiles.", "She's holding back. You can tell.", "The room smells like butterscotch."],
        ),
        "papyrus": Enemy(
            key="papyrus",
            name="Papyrus",
            check_text="Papyrus. THE GREAT PAPYRUS! Level of fancy: 100%.",
            hp=80,
            atk=3,
            intro="\"HUMAN! YOU SHALL BE THE GREAT PAPYRUS'S GREATEST CONQUEST!\" He strikes a dramatic pose. \"EN GARDE!\"",
            acts=["talk", "flirt", "praise", "cook"],
            act_reactions={
                "talk": "\"AH, A CONVERSATION! THE SECOND GREATEST THING, AFTER CONQUERING!\"",
                "flirt": "\"OH NO. NO NO NO. I'M NOT READY FOR THIS LEVEL OF ATTACK!\"",
                "praise": "\"FANTASTIC COMPLIMENT! YOUR EYES ARE GOOD, LIKE A FINE SPAGHETTI!\"",
                "cook": "\"YOU WANT TO COOK?? TOGETHER?? FRIENDLY?? WELL— WELL— I HAVE NO CHOICE BUT TO SAY YES LATER!\"",
            },
            spare_after={"talk": 2, "flirt": 1, "praise": 1, "cook": 1},
            tells=[
                _dodge("Papyrus slams a bone into the ground beside you!", ["dodge left", "dodge right", "jump"], "dodge right"),
                _dodge("Bones fly at you from both sides.", ["duck", "jump", "stand still"], "jump"),
                _dodge("He charges a BIG bone attack. \"PREPARE!\"", ["dodge left", "dodge right", "apologize"], "dodge right"),
            ],
            kill_text="He stops mid-swing, shocked. \"...HUMAN?\" His scarf flutters. \"THIS... THIS ISN'T THE GREAT PAPYRUS ENDING AT ALL.\"",
            spare_text="He freezes, then grins ear to ear. \"A FRIEND! I, THE GREAT PAPYRUS, SHALL NOW SHOW YOU MY GREAT RECIPES!\"",
            flavor=["Papyrus is trying his absolute best.", "He does a little spin. It's adorable.", "\"THE GREAT PAPYRUS NEVER LOSES! WELL— EXCEPT NOW! WINNING IS FINE TOO!\""],
        ),
        "undyne": Enemy(
            key="undyne",
            name="Undyne",
            check_text="Undyne the Undying, captain of the Royal Guard. Spears at the ready.",
            hp=100,
            atk=4,
            intro="\"HUMAN!\" Undyne rips her helmet off and hurls it. \"You're not getting past ME! I don't care if you're friendly or not!\"",
            acts=["talk", "flirt", "stand", "encourage"],
            act_reactions={
                "talk": "\"TALK? TALKING IS FOR PEOPLE WHO AREN'T ABOUT TO GET SPEARED!\"",
                "flirt": "\"W-WHAT?? NO! FOCUS! WE'RE FIGHTING!\" She's flustered.",
                "stand": "You refuse to move. \"HEY! HEY!! That's... actually pretty cool.\"",
                "encourage": "You tell her she's the strongest person you've met. \"...W-Who gave you permission to say stuff like that?!\"",
            },
            spare_after={"encourage": 2, "stand": 2, "talk": 3},
            tells=[
                _dodge("Undyne hurls a spear straight at you!", ["dodge left", "dodge right", "duck"], "dodge left"),
                _dodge("Spears erupt from the ground in a line.", ["run left", "run right", "jump"], "jump"),
                _dodge("She leaps into the air with a spear raised high.", ["dodge left", "dodge right", "throw sand"], "dodge right"),
            ],
            kill_text="She drops the spear. \"...Not bad, punk.\" She falls to one knee. \"Captain... of the guard...\" A last grin. \"You're strong.\"",
            spare_text="Her spear clatters to the floor. \"...A-Are you serious?\" She stares at you. \"After ALL that...?\" A long silence. \"...Huh. Alright. I see it now.\"",
            flavor=["Undyne is sweating. She won't admit it.", "\"I'VE TRAINED FOR YEARS! YEARS!!\"", "Her hands tremble. She grips the spear tighter."],
        ),
        "mettaton_ex": Enemy(
            key="mettaton_ex",
            name="Mettaton EX",
            check_text="Mettaton EX. Rated 5 stars. Now with legs!",
            hp=120,
            atk=4,
            intro="\"WELCOME, DARLING, TO MY GRAND FINALE!\" Mettaton strikes a pose, sparks flying. \"CANNONBALLS!\"",
            acts=["pose", "boast", "flirt", "review"],
            act_reactions={
                "pose": "You strike a pose. \"OH MY, RIVALRY! THE AUDIENCE IS EATING IT UP!\"",
                "boast": "You call him the best robot ever. \"F-FLATTERY WON'T WORK! ...KEEP GOING.\"",
                "flirt": "\"DARLING, I'M A ROBOT. BUT I RESPECT THE EFFORT!\" The audience 'aww's.",
                "review": "You give him a perfect 5-star review on the spot. \"THAT'S... THAT'S ALL I'VE EVER WANTED!\"",
            },
            spare_after={"pose": 2, "boast": 2, "review": 1, "flirt": 2},
            tells=[
                _dodge("Mettaton fires a cannonball!", ["dodge left", "dodge right", "jump"], "jump"),
                _dodge("The floor under you turns to hot pink! DANGER!", ["dodge left", "dodge right", "jump"], "dodge left"),
                _dodge("He spins wildly, shooting beams everywhere.", ["duck", "jump", "strike a pose"], "duck"),
            ],
            kill_text="He powers down with a staticky whine. \"...Oh. OH. The ratings... the ratings are gone...\" His screen flicks off.",
            spare_text="He steps back, screen glowing. \"THE AUDIENCE LOVES YOU! I CAN'T COMPETE WITH SINCERITY!\" He bows. \"A star recognizes a star.\"",
            flavor=["The imaginary audience gasps.", "Mettaton winks at a camera that isn't there.", "\"REMEMBER TO STAY GLAMOROUS!... AFTER THIS! IS THE GLAM!\""],
        ),
        "asgore": Enemy(
            key="asgore",
            name="Asgore",
            check_text="Asgore Dreemurr, King of the Underground. He doesn't want to do this.",
            hp=160,
            atk=5,
            intro="Asgore stands in a field of golden flowers, trident in hand. \"...Human. It's you.\" He closes his eyes. \"I'm sorry.\"",
            acts=["talk", "flirt", "plead", "remember"],
            act_reactions={
                "talk": "You tell him you don't want to fight. \"...Neither do I.\"",
                "flirt": "You tell him his flower crown is pretty. He nearly chokes. \"T-That's... inappropriate, child.\"",
                "plead": "You beg him to spare you. \"If only it were that simple.\"",
                "remember": "You tell him the Ruins miss him. He grips the trident. \"...Please. Don't.\"",
            },
            spare_after={"plead": 3, "remember": 2, "talk": 3, "flirt": 2},
            tells=[
                _dodge("Asgore swings the trident in a wide arc!", ["dodge left", "dodge right", "jump"], "dodge right"),
                _dodge("Fire pillars erupt from the golden flowers.", ["dodge left", "dodge right", "jump"], "jump"),
                _dodge("He thrusts the trident straight at your heart.", ["dodge left", "dodge right", "apologize"], "dodge left"),
            ],
            kill_text="The trident falls. Asgore kneels in the flowers. \"...Thank you, child.\" He looks past you, almost relieved. \"The Underground is yours now.\"",
            spare_text="He lowers the trident. \"...I see.\" A long, tired breath. \"You really are different, aren't you?\" He smiles, finally. \"Then let's both go home.\"",
            flavor=["Asgore is crying. You pretend not to see.", "The golden flowers glow softly in the dark.", "\"Do you know... what a flower tastes like?\" He laughs, sad."],
        ),
    }
