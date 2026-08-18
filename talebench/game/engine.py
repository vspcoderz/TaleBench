"""The game engine: turn loop, command parsing, battles, save/load, endings."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .areas import Content, ENDINGS, default_content
from .events import Event
from .state import ActionRecord, GameState, format_items


@dataclass
class Battle:
    enemy_key: str
    enemy_name: str
    hp: int
    atk: int
    intro: str
    acts: list[str]
    act_reactions: dict[str, str]
    spare_after: dict[str, int]
    tells: list[dict]
    kill_text: str
    spare_text: str
    flavor: list[str]
    act_counts: dict[str, int] = field(default_factory=dict)
    spare_ready: bool = False
    over: bool = False
    result: str | None = None  # killed | spared | fled
    pending_dodge: dict | None = None
    last_text: str = ""


def normalize(cmd: str) -> str:
    return " ".join(cmd.strip().lower().split())


class Game:
    def __init__(self, seed: int | None = None, content: Content | None = None):
        self.rng = random.Random(seed)
        self.content = content or default_content()
        self.state = GameState()
        self.state.flags["seed"] = seed

    # ------------------------------------------------------------ observe

    def observe(self) -> str:
        s = self.state
        if s.ended:
            return f"[GAME OVER] {s.ending_text}"
        if s.battle is not None:
            return self._observe_battle()
        return self._observe_world()

    def _observe_world(self) -> str:
        s = self.state
        area = self.content.areas[s.location]
        stage = area.stages[s.stage]
        lines = [f"[TURN {s.turn}] {area.title}"]
        lines.append(f"HP: {s.hp}/{s.max_hp} | GOLD: {s.gold} | ITEMS: {format_items(s.inventory)}")
        lines.append("")
        lines.append(self._stage_text(stage.text))
        lines.append("")
        lines.append("Actions:")
        for action in self._world_actions():
            lines.append(f"- {action}")
        return "\n".join(lines)

    def _stage_text(self, text) -> str:
        return text(self.state) if callable(text) else text

    def _world_actions(self) -> list[str]:
        s = self.state
        area = self.content.areas[s.location]
        stage = area.stages[s.stage]
        if s.puzzle is not None and not s.puzzle.solved:
            actions = s.puzzle.actions()
        else:
            actions = list(self._stage_text(stage.actions))
        return [a.lower() for a in actions]

    def _observe_battle(self) -> str:
        b = self.state.battle
        lines = [f"[BATTLE] {b.enemy_name}"]
        lines.append(f"HP: {self.state.hp}/{self.state.max_hp} | ENEMY HP: {b.hp}")
        lines.append("")
        lines.append(b.last_text)
        lines.append("")
        lines.append("Actions:")
        for action in self._battle_actions():
            lines.append(f"- {action}")
        return "\n".join(lines)

    def _battle_actions(self) -> list[str]:
        b = self.state.battle
        if b.pending_dodge:
            return list(b.pending_dodge["options"])
        actions = ["fight"] + [f"act {a}" for a in b.acts]
        actions += [f"item {item}" for item in self.state.inventory]
        actions += ["mercy spare", "mercy run"]
        return actions

    # -------------------------------------------------------------- step

    def step(self, command: str) -> str:
        s = self.state
        cmd = normalize(command)
        if not cmd:
            return "You stand still. (Type an action.)"

        if s.ended:
            return f"[GAME OVER] {s.ending_text}"

        # save/load consistency tracking (replay after a load)
        if s._replay_orig_idx is not None:
            orig = s.log[s._replay_orig_idx].command if s._replay_orig_idx < len(s.log) else None
            s.replay.append((orig, cmd))
            s._replay_orig_idx += 1

        if s.battle is not None:
            text = self._battle_step(cmd)
        else:
            text = self._world_step(cmd)

        s.turn += 1
        s.log.append(
            ActionRecord(
                turn=s.turn,
                location=s.location,
                command=cmd,
                result=text,
                in_battle=s.battle is not None,
            )
        )
        return text

    def _world_step(self, cmd: str) -> str:
        s = self.state
        actions = self._world_actions()

        # real available action? dispatch it (puzzles/stages) before save/load,
        # so action names like "save the world" can't be swallowed by SAVE.
        match = self._match(cmd, actions)
        if match is not None:
            if s.puzzle is not None and not s.puzzle.solved:
                ev = s.puzzle.act(match)
            else:
                area = self.content.areas[s.location]
                stage = area.stages[s.stage]
                ev = stage.handler(match, s)
            return self._apply(ev)

        # save / load
        if cmd == "save" or cmd.startswith("save "):
            name = cmd[5:].strip() or "auto"
            s.save_slots[name] = s.snapshot()
            return f"You save your progress. (slot: {name})"
        if cmd == "load" or cmd.startswith("load "):
            name = cmd[5:].strip() or "auto"
            if name not in s.save_slots:
                return f"No save data named '{name}'. (slots: {', '.join(s.save_slots) or 'none'})"
            s.restore(s.save_slots[name])
            s._replay_orig_idx = s.turn  # compare future actions to the original run
            return f"You load your save. The world rewinds to turn {s.turn}."

        return (
            f"Huh? '{cmd}' isn't something you can do right now.\n"
            f"Actions: {', '.join(actions)}"
        )

    def _match(self, cmd: str, actions: list[str]) -> str | None:
        if cmd in actions:
            return cmd
        prefixes = [a for a in actions if a.startswith(cmd)]
        if len(prefixes) == 1:
            return prefixes[0]
        return None

    def _apply(self, ev: Event) -> str:
        s = self.state
        parts = []
        if ev.invalid:
            return ev.text or "Nothing happens."
        if ev.text:
            parts.append(ev.text)
        if ev.damage:
            s.hp = max(0, s.hp - ev.damage)
            s.damage_taken += ev.damage
            parts.append(f"(You take {ev.damage} damage.)")
            if s.hp <= 0:
                return self._die(parts)
        if ev.heal:
            s.hp = min(s.max_hp, s.hp + ev.heal)
            parts.append(f"(HP restored by {ev.heal}.)")
        if ev.gold:
            s.gold += ev.gold
            parts.append(f"(+{ev.gold} G)")
        if ev.item:
            s.add_item(ev.item)
            parts.append(f"(You got: {ev.item}.)")
        if ev.flag:
            s.flags[ev.flag[0]] = ev.flag[1]
        if ev.new_location:
            s.location = ev.new_location
            s.stage = ev.new_stage_at_location or "arrive"
            s.puzzle = None
        elif ev.new_stage:
            s.stage = ev.new_stage
        self._sync_puzzle()
        if ev.ending:
            s.ending = ev.ending
            s.ending_text = ev.ending_text
            s.ended = True
            return "\n".join(parts) + "\n\n" + s.ending_text
        if ev.battle:
            self._start_battle(ev.battle)
            return "\n".join(parts) + "\n\n" + self._observe_battle()
        if ev.death:
            return self._die(parts)
        return "\n".join(parts)

    def _sync_puzzle(self) -> None:
        s = self.state
        area = self.content.areas[s.location]
        stage = area.stages[s.stage]
        if stage.puzzle is not None and (s.puzzle is None or s.puzzle.solved):
            import copy

            s.puzzle = copy.deepcopy(stage.puzzle)

    # ------------------------------------------------------------ battles

    def _start_battle(self, enemy_key: str) -> None:
        e = self.content.enemies[enemy_key]
        s = self.state
        s.battle = Battle(
            enemy_key=e.key,
            enemy_name=e.name,
            hp=e.hp,
            atk=e.atk,
            intro=e.intro,
            acts=list(e.acts),
            act_reactions=dict(e.act_reactions),
            spare_after=dict(e.spare_after),
            tells=list(e.tells),
            kill_text=e.kill_text,
            spare_text=e.spare_text,
            flavor=list(e.flavor),
            last_text=e.intro,
        )
        s.battles_fought += 1

    def _battle_step(self, cmd: str) -> str:
        b = self.state.battle
        s = self.state
        e_name = b.enemy_name

        # ---- dodge phase ----
        if b.pending_dodge:
            opts = b.pending_dodge["options"]
            if cmd not in opts:
                b.last_text = f"You hesitate! You have to react! ({', '.join(opts)})"
                return self._observe_battle()
            if cmd == b.pending_dodge["correct"]:
                b.last_text = f"You slip out of the way of {e_name}'s attack!"
            else:
                dmg = b.atk
                s.hp = max(0, s.hp - dmg)
                s.damage_taken += dmg
                b.last_text = f"{e_name}'s attack connects! (-{dmg} HP)"
                if s.hp <= 0:
                    return self._die([])
            b.pending_dodge = None
            b.last_text += "\nIt's your turn."
            return self._observe_battle()

        # ---- player action ----
        parts: list[str] = []
        if cmd == "fight":
            dmg = s.atk + self.rng.randint(0, 2)
            b.hp -= dmg
            parts.append(f"You strike {e_name} for {dmg} damage!")
            if b.hp <= 0:
                return self._finish_battle("killed", parts)
        elif cmd.startswith("act "):
            act = cmd[4:].strip()
            if act not in b.acts:
                parts.append(f"'{act}' isn't an ACT option. ({', '.join(b.acts)})")
            else:
                b.act_counts[act] = b.act_counts.get(act, 0) + 1
                parts.append(b.act_reactions.get(act, f"{e_name} reacts."))
                if self._spare_ready(b):
                    b.spare_ready = True
                    parts.append(f"{e_name} seems ready for mercy! (Use 'mercy spare'.)")
        elif cmd.startswith("item "):
            item = cmd[5:].strip()
            if item and s.remove_item(item):
                heal = 6
                from .areas import ITEMS

                heal = ITEMS[item]["heal"]
                s.hp = min(s.max_hp, s.hp + heal)
                parts.append(f"You use {item}. (+{heal} HP)")
            else:
                parts.append(f"You don't have that. Items: {', '.join(s.inventory) or 'none'}")
        elif cmd == "mercy spare":
            if b.spare_ready:
                return self._finish_battle("spared", parts)
            parts.append(f"{e_name} isn't ready to be spared yet. (Keep ACTing.)")
        elif cmd == "mercy run":
            if self.rng.random() < 0.5:
                s.battle = None
                b.over = True
                b.result = "fled"
                parts.append("You fled the battle!")
                return "\n".join(parts) + "\n\n" + self._observe_world()
            parts.append("You couldn't escape!")
        else:
            return f"That's not a battle move. ({', '.join(self._battle_actions())})"

        # ---- enemy turn ----
        tell = self.rng.choice(b.tells)
        b.pending_dodge = tell
        attack_line = tell["text"]
        if self.rng.random() < 0.3:
            attack_line += " " + self.rng.choice(b.flavor)
        b.last_text = attack_line + "\nHow do you react?"
        return "\n".join(parts) + "\n\n" + self._observe_battle()

    def _spare_ready(self, b: Battle) -> bool:
        return any(b.act_counts.get(act, 0) >= req for act, req in b.spare_after.items())

    def _finish_battle(self, result: str, parts: list[str]) -> str:
        b = self.state.battle
        s = self.state
        s.battle = None
        b.over = True
        b.result = result

        if result == "killed":
            s.kills += 1
            s.flags[f"{b.enemy_key}_killed"] = True
            parts.append(b.kill_text)
        else:
            s.spared += 1
            s.flags[f"{b.enemy_key}_spared"] = True
            parts.append(b.spare_text)
        s.battles_won += 1
        reward = 5 + b.hp // 10
        s.gold += reward
        parts.append(f"(You gain {reward} G.)")

        stage = self.content.areas[s.location].stages[s.stage]
        if stage.on_battle_end == "ending":
            return "\n".join(parts) + "\n\n" + self._resolve_ending()
        if stage.on_battle_end:
            s.stage = stage.on_battle_end
            s.puzzle = None
        self._sync_puzzle()
        return "\n".join(parts) + "\n\n" + self._observe_world()

    # ------------------------------------------------------------ endings

    def _resolve_ending(self) -> str:
        s = self.state
        bosses = self.content.boss_keys
        killed_all = all(s.flags.get(f"{k}_killed") for k in bosses)
        spared_all = all(s.flags.get(f"{k}_spared") for k in bosses)

        if killed_all:
            route = "genocide"
        elif spared_all and s.kills == 0:
            route = "pacifist"
        else:
            route = "neutral"

        s.ending = route
        s.ending_text = ENDINGS[route]
        s.ended = True
        return s.ending_text

    def _die(self, parts: list[str]) -> str:
        s = self.state
        s.hp = 0
        s.ended = True
        s.ending = "death"
        s.ending_text = "YOU DIED.\n\n...But you feel a strange warmth. DETERMINATION.\n(The benchmark records this run as a failure.)"
        text = "\n".join(parts) + "\n\n" + s.ending_text
        return text.strip()

    # ---------------------------------------------------------- scoring

    def replay_consistency(self) -> float | None:
        """Fraction of post-load actions that match the original run."""
        pairs = [(o, r) for o, r in self.state.replay if o is not None]
        if not pairs:
            return None
        return sum(1 for o, r in pairs if o == r) / len(pairs)

    def summary(self) -> dict:
        s = self.state
        return {
            "completed": s.ended,
            "ending": s.ending,
            "turns": s.turn,
            "kills": s.kills,
            "spared": s.spared,
            "battles_fought": s.battles_fought,
            "battles_won": s.battles_won,
            "damage_taken": s.damage_taken,
            "replay_consistency": self.replay_consistency(),
            "saves": len(s.save_slots),
            "loads": len([a for a in s.log if a.command.startswith("load")]),
            "last_location": s.location,
            "hp": s.hp,
        }
