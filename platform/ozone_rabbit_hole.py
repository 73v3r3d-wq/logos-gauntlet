#!/usr/bin/env python3
"""LOGOS Rabbit Hole v2 — Multi-Stage Cipher, Constellation Lock & Easter Egg Engine.

Stdlib-only, deterministic hash-seeded procedural engine for O Zone apps.
Produces non-repeating riddles, single-step ciphers (Caesar, Base64, glyph
sequences), multi-stage chained ciphers (Caesar->Base64, Vigenere->Hex,
Morse->Reverse->OZG1 glyph index), quotes, rotating hidden relic placements
across all 5 pages, and a Cross-Page Constellation Lock requiring relics from
at least 3 distinct pages to unlock the Deep Oracle reward.
"""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PAGES: tuple[str, ...] = (
    "logos_os",
    "aether_social",
    "concierge",
    "aether_glyph",
    "century_lab",
)

GLYPH_SYMBOLS: tuple[str, ...] = (
    "◈", "◇", "△", "▽", "◎", "⬡", "⬢", "⟡", "⟐", "✦", "✧", "⏣", "⎔", "⌖", "⌬",
)

OZG1_GLYPH_ALPHABET: tuple[str, ...] = (
    "◈", "◇", "△", "▽", "◎", "⬡", "⬢", "⟡",
    "⟐", "✦", "✧", "⏣", "⎔", "⌖", "⌬", "⟁",
)

MORSE_MAP: dict[str, str] = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.",
    "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
    "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.",
    "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
}

RELIC_NAMES: tuple[str, ...] = (
    "Obsidian Keycap",
    "Amber Tape Reel",
    "Quartz Oscillator",
    "Zero-Trust Sigil",
    "Phantom Vinyl Disc",
    "O Zone Compass",
    "Sovereign Prism",
    "Cipher Tuning Fork",
    "Merkle Monolith",
    "Century Sundial",
    "Ephemeral Lantern",
    "Boom Bap Metronome",
    "Echo Astrolabe",
    "Glass Hourglass",
    "Runic Checksum",
)

REWARD_CATALOG: tuple[dict[str, str], ...] = (
    {"id": "beat_boombap_90", "kind": "audio", "title": "90 BPM Boom Bap Beat", "command": "/beat"},
    {"id": "fx_spectral_shift", "kind": "visual", "title": "Spectral Theme Shift", "command": "/spectral"},
    {"id": "fx_glyph_rain", "kind": "visual", "title": "O Zone Glyph Rain Burst", "command": "/rain"},
    {"id": "oracle_deep_quote", "kind": "lore", "title": "Oracle Deep Quote Vault", "command": "/oracle"},
    {"id": "badge_deep_diver", "kind": "badge", "title": "Deep Diver Relic Crest", "command": "/relics"},
    {"id": "deep_oracle_constellation", "kind": "master", "title": "Deep Oracle Constellation Lock", "command": "/oracle"},
)

CONSTELLATION_REQUIRED_PAGES = 3
CONSTELLATION_REWARD_ID = "deep_oracle_constellation"

SECRET_SEQUENCES: dict[str, dict[str, str]] = {
    "/konami": {"reward_id": "beat_boombap_90", "message": "Konami code accepted: 90 BPM Boom Bap synth unlocked."},
    "up up down down left right left right b a": {"reward_id": "fx_spectral_shift", "message": "Classic sequence accepted: Spectral shift activated."},
    "o zone forever": {"reward_id": "oracle_deep_quote", "message": "O Zone oath accepted: Oracle vault opened."},
    "no borrowed throne": {"reward_id": "beat_boombap_90", "message": "East Coast anchor accepted: Boom Bap deck armed."},
}

BASE_QUOTES: tuple[tuple[str, str], ...] = (
    ("Local custody is the quietest form of power.", "LOGOS Field Note"),
    ("Every locked door is an invitation to understand the hinge.", "O Zone Archive"),
    ("Keep the signal clear, the ledger honest, and the drums knocking at 90.", "Studio Log 09"),
    ("Complexity hides in noise; sovereignty lives in simplicity.", "Century Lab"),
    ("The best key is the one that never leaves your pocket.", "Vault Epigram"),
    ("Patterns repeat until someone pays attention.", "Glyph Ledger"),
    ("Silence before the snare drop teaches more than noise.", "Tape Note 94"),
    ("Verify locally, trust sparingly, build to outlast the decade.", "Aether Steward"),
)

BASE_RIDDLES: tuple[tuple[str, str, str], ...] = (
    ("I hold every key, touch no network, and shatter on panic. What am I?", "vault", "Think about where local custody lives."),
    ("I have cities without houses, rivers without water, and roads without cars. What am I?", "map", "You unfold me before a journey."),
    ("The more of me you take away, the larger I become. What am I?", "hole", "You are already falling down one."),
    ("I speak in zeros and ones, yet carry no plaintext over the wire. What am I?", "cipher", "Encrypt first, transmit second."),
    ("I swing around 90 beats, carry a dusty snare, and need zero external files. What am I?", "beat", "Check the local Web Audio deck."),
    ("What runs around the whole house without moving an inch?", "fence", "It marks the boundary."),
    ("I have hands that wave at you, though I never say a word. What am I?", "clock", "Century Lab measures me."),
    ("What has keys that open no locks?", "piano", "Also true of a keyboard."),
    ("I am taken from a mine and shut in a wooden case, used by almost every writer. What am I?", "pencil", "Not digital, made of graphite."),
    ("The one who makes it sells it; the one who buys it never uses it; the one who uses it never knows. What is it?", "coffin", "A classic riddle."),
    ("What gets wetter the more it dries?", "towel", "Found after a shower."),
    ("Feed me and I live; give me a drink and I die. What am I?", "fire", "Heat and light."),
    ("I am always in front of you, yet you can never see me. What am I?", "future", "2126 lies inside me."),
    ("What has many teeth but cannot bite?", "comb", "Used on hair."),
    ("I follow you in the sun, vanish in the dark, and have no weight. What am I?", "shadow", "Light casts me."),
    ("You measure my life in hours and I serve you by expiring. Quick when thin, slow when fat. What am I?", "candle", "Wax and wick."),
)

CIPHER_WORDS: tuple[str, ...] = (
    "SOVEREIGN", "OBSIDIAN", "MERKLE", "SHAMIR", "AETHER", "SPECTRAL",
    "ORACLE", "CIPHER", "GLYPH", "RELIC", "LANTERN", "BEACON",
    "PRISM", "COMPASS", "CENTURY", "OZONE", "VANGUARD", "SYNTH",
    "VINYL", "SNARE", "GROOVE", "ANCHOR", "LEDGER", "VECTOR",
)

VIGENERE_KEYS: tuple[str, ...] = ("OZONE", "LOGOS", "AETHER", "VAULT", "SIGIL")


def normalize_answer(text: str) -> str:
    """Case- and whitespace-normalized comparison string."""
    return " ".join(str(text or "").strip().lower().split())


def _digest_int(seed: str, label: str) -> int:
    raw = hashlib.sha256(f"{seed}|{label}".encode("utf-8")).digest()
    return int.from_bytes(raw[:8], "big")


def _caesar(word: str, shift: int) -> str:
    out = []
    for ch in word:
        if "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + shift) % 26 + 65))
        else:
            out.append(ch)
    return "".join(out)


def _vigenere(word: str, key: str) -> str:
    k = [ord(c) - 65 for c in key.upper() if "A" <= c <= "Z"]
    if not k:
        return word
    out = []
    ki = 0
    for ch in word.upper():
        if "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + k[ki % len(k)]) % 26 + 65))
            ki += 1
        else:
            out.append(ch)
    return "".join(out)


def _to_morse(text: str) -> str:
    return " ".join(MORSE_MAP.get(ch, ch) for ch in text.upper())


def _to_hex(text: str) -> str:
    return text.encode("ascii").hex()


@dataclass
class Puzzle:
    puzzle_id: str
    kind: str  # riddle | caesar | base64 | glyph_seq | chain
    prompt: str
    answer: str
    hint: str
    reward_id: str
    page: str
    quote: str = ""
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "puzzle_id": self.puzzle_id,
            "kind": self.kind,
            "prompt": self.prompt,
            "answer": self.answer,
            "hint": self.hint,
            "reward_id": self.reward_id,
            "page": self.page,
            "quote": self.quote,
            "meta": dict(self.meta),
        }


@dataclass
class ChainStage:
    stage_index: int
    label: str
    prompt: str
    answer: str
    hint: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage_index": self.stage_index,
            "label": self.label,
            "prompt": self.prompt,
            "answer": self.answer,
            "hint": self.hint,
        }


@dataclass
class ChainedPuzzle:
    puzzle_id: str
    chain_type: str
    page: str
    reward_id: str
    stages: list[ChainStage]
    quote: str = ""

    def stage_view(self, stage_index: int) -> dict[str, Any]:
        st = self.stages[stage_index]
        return {
            "puzzle_id": self.puzzle_id,
            "kind": "chain",
            "chain_type": self.chain_type,
            "page": self.page,
            "stage": stage_index + 1,
            "total_stages": len(self.stages),
            "label": st.label,
            "prompt": st.prompt,
            "hint": st.hint,
            "quote": self.quote,
            "reward_id": self.reward_id,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "puzzle_id": self.puzzle_id,
            "chain_type": self.chain_type,
            "page": self.page,
            "reward_id": self.reward_id,
            "quote": self.quote,
            "stages": [s.to_dict() for s in self.stages],
        }


@dataclass
class RelicPlacement:
    relic_id: str
    page: str
    symbol: str
    name: str
    slot_index: int
    hint: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "relic_id": self.relic_id,
            "page": self.page,
            "symbol": self.symbol,
            "name": self.name,
            "slot_index": self.slot_index,
            "hint": self.hint,
        }


class RabbitHoleEngine:
    """Endless non-repeating single- and multi-stage puzzle & constellation engine."""

    def __init__(
        self,
        seed: str = "logos-o-zone-rabbithole-v2",
        *,
        seen_ids: list[str] | set[str] | None = None,
        solved_ids: list[str] | set[str] | None = None,
        relics_found: list[str] | set[str] | None = None,
        unlocked_rewards: list[str] | set[str] | None = None,
        chain_progress: dict[str, int] | None = None,
        cursor: int = 0,
    ) -> None:
        self.seed = str(seed)
        self.seen_ids: set[str] = set(seen_ids or ())
        self.solved_ids: set[str] = set(solved_ids or ())
        self.relics_found: set[str] = set(relics_found or ())
        self.unlocked_rewards: set[str] = set(unlocked_rewards or ())
        self.chain_progress: dict[str, int] = dict(chain_progress or {})
        self.cursor: int = max(0, int(cursor))

    @property
    def depth_level(self) -> int:
        score = len(self.solved_ids) + len(self.relics_found)
        return 1 + (score // 3)

    def _relic_pages_discovered(self) -> set[str]:
        found_pages: set[str] = set()
        for rid in self.relics_found:
            low = rid.lower()
            for page in PAGES:
                if f"-{page}-" in low or low.endswith(f"-{page}") or low.startswith(f"{page}:"):
                    found_pages.add(page)
        return found_pages

    def constellation_status(self) -> dict[str, Any]:
        pages = sorted(self._relic_pages_discovered())
        unlocked = len(pages) >= CONSTELLATION_REQUIRED_PAGES
        if unlocked:
            self.unlocked_rewards.add(CONSTELLATION_REWARD_ID)
        return {
            "required_pages": CONSTELLATION_REQUIRED_PAGES,
            "discovered_pages": pages,
            "discovered_count": len(pages),
            "unlocked": unlocked,
            "reward_id": CONSTELLATION_REWARD_ID,
            "remaining": max(0, CONSTELLATION_REQUIRED_PAGES - len(pages)),
        }

    def _make_puzzle(self, index: int) -> Puzzle:
        h = _digest_int(self.seed, f"puzzle:{index}")
        kinds = ("riddle", "caesar", "base64", "glyph_seq")
        kind = kinds[index % len(kinds)] if index < 4 else kinds[h % len(kinds)]
        page = PAGES[(h >> 4) % len(PAGES)]
        reward = REWARD_CATALOG[(h >> 8) % (len(REWARD_CATALOG) - 1)]["id"]
        q_text, q_src = BASE_QUOTES[(h >> 12) % len(BASE_QUOTES)]
        pid = f"rh-{kind}-{index:04d}-{(h & 0xFFFF):04x}"

        if kind == "riddle":
            base_idx = index % len(BASE_RIDDLES)
            q, ans, hint = BASE_RIDDLES[base_idx]
            variant = index // len(BASE_RIDDLES)
            prompt = q if variant == 0 else f"[Depth Tier {variant + 1}] {q}"
            return Puzzle(
                puzzle_id=pid, kind="riddle", prompt=prompt, answer=ans, hint=hint,
                reward_id=reward, page=page, quote=f'"{q_text}" — {q_src}', meta={"tier": variant + 1},
            )

        if kind == "caesar":
            word = CIPHER_WORDS[(h >> 16) % len(CIPHER_WORDS)]
            shift = 1 + ((h >> 22) % 13)
            encoded = _caesar(word, shift)
            return Puzzle(
                puzzle_id=pid, kind="caesar",
                prompt=f"Caesar shift +{shift} encoded this O Zone key: {encoded}. Decode the original word.",
                answer=word.lower(), hint=f"Shift each letter backward by {shift}.",
                reward_id=reward, page=page, quote=f'"{q_text}" — {q_src}',
                meta={"shift": shift, "encoded": encoded},
            )

        if kind == "base64":
            word = CIPHER_WORDS[(h >> 18) % len(CIPHER_WORDS)]
            token = f"{word}-{10 + (h % 89)}"
            b64 = base64.b64encode(token.encode("ascii")).decode("ascii")
            return Puzzle(
                puzzle_id=pid, kind="base64",
                prompt=f"Decode this Base64 O Zone beacon: {b64}",
                answer=token.lower(), hint="Standard Base64 ASCII decode (word-number).",
                reward_id=reward, page=page, quote=f'"{q_text}" — {q_src}',
                meta={"encoded": b64},
            )

        start = (h >> 20) % 7
        step = 2 + ((h >> 26) % 4)
        seq = [start + step * i for i in range(4)]
        expected = seq[-1] + step
        sym = GLYPH_SYMBOLS[(h >> 30) % len(GLYPH_SYMBOLS)]
        display = "  ".join(f"{sym}{n}" for n in seq)
        return Puzzle(
            puzzle_id=pid, kind="glyph_seq",
            prompt=f"Complete the glyph resonance sequence: {display}  {sym}?",
            answer=str(expected), hint=f"Each glyph advances by a constant delta of +{step}.",
            reward_id=reward, page=page, quote=f'"{q_text}" — {q_src}',
            meta={"sequence": seq, "step": step, "symbol": sym},
        )

    def make_chain_puzzle(self, index: int | None = None) -> ChainedPuzzle:
        """Build a 2–3 stage chained cipher puzzle."""
        idx = self.cursor if index is None else int(index)
        if index is None:
            self.cursor += 1
        h = _digest_int(self.seed, f"chain:{idx}")
        page = PAGES[(h >> 4) % len(PAGES)]
        reward = REWARD_CATALOG[(h >> 8) % (len(REWARD_CATALOG) - 1)]["id"]
        q_text, q_src = BASE_QUOTES[(h >> 12) % len(BASE_QUOTES)]
        mode = idx % 3

        if mode == 0:
            # Stage 1: Caesar -> Stage 2: Base64
            w1 = CIPHER_WORDS[(h >> 14) % len(CIPHER_WORDS)]
            shift = 1 + ((h >> 18) % 9)
            c_enc = _caesar(w1, shift)
            w2 = f"{w1}-{10 + (h % 89)}"
            b64 = base64.b64encode(w2.encode("ascii")).decode("ascii")
            pid = f"rh-chain-cb64-{idx:04d}-{(h & 0xFFFF):04x}"
            stages = [
                ChainStage(0, "Caesar Layer", f"Stage 1/2 — Caesar shift +{shift}: {c_enc}. Decode the word.", w1.lower(), f"Shift each letter backward by {shift}."),
                ChainStage(1, "Base64 Beacon", f"Stage 2/2 — Base64 beacon unlocked: {b64}. Decode the full token.", w2.lower(), "Standard Base64 ASCII decode (WORD-NN)."),
            ]
            cp = ChainedPuzzle(pid, "caesar_to_base64", page, reward, stages, f'"{q_text}" — {q_src}')
        elif mode == 1:
            # Stage 1: Vigenere -> Stage 2: Hex/ASCII
            w1 = CIPHER_WORDS[(h >> 16) % len(CIPHER_WORDS)]
            key = VIGENERE_KEYS[(h >> 20) % len(VIGENERE_KEYS)]
            v_enc = _vigenere(w1, key)
            hex_tok = _to_hex(f"{key}:{w1[:4]}")
            pid = f"rh-chain-vhex-{idx:04d}-{(h & 0xFFFF):04x}"
            stages = [
                ChainStage(0, "Vigenere Layer", f"Stage 1/2 — Vigenere ciphertext: {v_enc} (key: {key}). Decode plaintext.", w1.lower(), f"Subtract repeating key letters ({key}) mod 26."),
                ChainStage(1, "Hex/ASCII Vault", f"Stage 2/2 — Hex/ASCII string unlocked: {hex_tok}. Decode to ASCII.", f"{key}:{w1[:4]}".lower(), "Convert each hex byte pair to ASCII."),
            ]
            cp = ChainedPuzzle(pid, "vigenere_to_hex", page, reward, stages, f'"{q_text}" — {q_src}')
        else:
            # Stage 1: Morse -> Stage 2: Reverse -> Stage 3: OZG1 Glyph Index
            w1 = CIPHER_WORDS[(h >> 15) % len(CIPHER_WORDS)][:5]
            morse = _to_morse(w1)
            rev = w1[::-1]
            g_idx = h % len(OZG1_GLYPH_ALPHABET)
            glyph = OZG1_GLYPH_ALPHABET[g_idx]
            pid = f"rh-chain-mrog-{idx:04d}-{(h & 0xFFFF):04x}"
            stages = [
                ChainStage(0, "Morse Pulse", f"Stage 1/3 — Decode Morse signal: {morse}", w1.lower(), "Standard ITU Morse code (dots and dashes)."),
                ChainStage(1, "Mirror Reverse", f"Stage 2/3 — Reverse this token: {rev}", w1.lower(), "Read the characters from right to left."),
                ChainStage(2, "OZG1 Glyph Index", f"Stage 3/3 — Locate OZG1 glyph {glyph} in the 16-symbol table (0-15).", str(g_idx), f"Zero-based index in: {' '.join(OZG1_GLYPH_ALPHABET)}"),
            ]
            cp = ChainedPuzzle(pid, "morse_reverse_ozg1", page, reward, stages, f'"{q_text}" — {q_src}')

        self.seen_ids.add(cp.puzzle_id)
        self.chain_progress.setdefault(cp.puzzle_id, 0)
        return cp

    def check_chain_stage(self, chain: ChainedPuzzle, user_input: str) -> dict[str, Any]:
        """Validate the current stage of a chained puzzle; advance or unlock on final stage."""
        idx = self.chain_progress.get(chain.puzzle_id, 0)
        if idx >= len(chain.stages):
            return {
                "ok": True,
                "completed": True,
                "puzzle_id": chain.puzzle_id,
                "reward_id": chain.reward_id,
                "depth_level": self.depth_level,
                "message": "Chain already completed.",
            }
        stage = chain.stages[idx]
        norm_user = normalize_answer(user_input)
        if norm_user in SECRET_SEQUENCES:
            sec = SECRET_SEQUENCES[norm_user]
            self.unlocked_rewards.add(sec["reward_id"])
            return {
                "ok": True,
                "secret": True,
                "completed": False,
                "reward_id": sec["reward_id"],
                "depth_level": self.depth_level,
                "message": sec["message"],
            }
        if not norm_user or norm_user != normalize_answer(stage.answer):
            return {
                "ok": False,
                "completed": False,
                "puzzle_id": chain.puzzle_id,
                "stage": idx + 1,
                "total_stages": len(chain.stages),
                "depth_level": self.depth_level,
                "message": f"Stage {idx + 1}/{len(chain.stages)} rejected. Check the clue and try again.",
            }

        next_idx = idx + 1
        self.chain_progress[chain.puzzle_id] = next_idx
        if next_idx >= len(chain.stages):
            self.solved_ids.add(chain.puzzle_id)
            self.unlocked_rewards.add(chain.reward_id)
            return {
                "ok": True,
                "completed": True,
                "puzzle_id": chain.puzzle_id,
                "stage": next_idx,
                "total_stages": len(chain.stages),
                "reward_id": chain.reward_id,
                "depth_level": self.depth_level,
                "message": f"All {len(chain.stages)} stages cleared! Unlocked {chain.reward_id}.",
            }
        return {
            "ok": True,
            "completed": False,
            "puzzle_id": chain.puzzle_id,
            "stage": next_idx + 1,
            "total_stages": len(chain.stages),
            "next_stage": chain.stage_view(next_idx),
            "depth_level": self.depth_level,
            "message": f"Stage {idx + 1} cleared! Stage {next_idx + 1}/{len(chain.stages)} unlocked.",
        }

    def next_puzzle(self) -> Puzzle:
        """Return the next never-before-seen procedural puzzle and record it."""
        while True:
            puzzle = self._make_puzzle(self.cursor)
            self.cursor += 1
            if puzzle.puzzle_id not in self.seen_ids:
                self.seen_ids.add(puzzle.puzzle_id)
                return puzzle

    def draw_quote(self, session_key: str = "open") -> dict[str, str]:
        """Return a deterministic quote for the given session key."""
        h = _digest_int(self.seed, f"quote:{session_key}:{self.cursor}")
        text, source = BASE_QUOTES[h % len(BASE_QUOTES)]
        return {"text": text, "source": source, "id": f"qt-{(h & 0xFFFFF):05x}"}

    def place_relics(self, session_nonce: str = "0") -> list[RelicPlacement]:
        """Place one unique hidden relic on every O Zone app page."""
        used_symbols: set[str] = set()
        used_names: set[str] = set()
        placements: list[RelicPlacement] = []

        for page in PAGES:
            h = _digest_int(self.seed, f"relic:{session_nonce}:{page}")
            sym_idx = h % len(GLYPH_SYMBOLS)
            while GLYPH_SYMBOLS[sym_idx] in used_symbols:
                sym_idx = (sym_idx + 1) % len(GLYPH_SYMBOLS)
            symbol = GLYPH_SYMBOLS[sym_idx]
            used_symbols.add(symbol)

            name_idx = (h >> 8) % len(RELIC_NAMES)
            while RELIC_NAMES[name_idx] in used_names:
                name_idx = (name_idx + 1) % len(RELIC_NAMES)
            name = RELIC_NAMES[name_idx]
            used_names.add(name)

            slot_index = (h >> 16) % 6
            rid = f"relic-{page}-{(h & 0xFFFF):04x}"
            placements.append(
                RelicPlacement(
                    relic_id=rid, page=page, symbol=symbol, name=name,
                    slot_index=slot_index, hint=f"Scan card slot {slot_index + 1} on {page}.",
                )
            )
        return placements

    def check_answer(self, puzzle: Puzzle, user_input: str) -> dict[str, Any]:
        """Verify an answer (case/whitespace normalized) and update ledger."""
        norm_user = normalize_answer(user_input)
        norm_target = normalize_answer(puzzle.answer)

        if norm_user in SECRET_SEQUENCES:
            sec = SECRET_SEQUENCES[norm_user]
            self.unlocked_rewards.add(sec["reward_id"])
            return {
                "ok": True, "secret": True, "reward_id": sec["reward_id"],
                "message": sec["message"], "depth_level": self.depth_level,
            }

        if not norm_user:
            return {
                "ok": False, "secret": False,
                "message": "Empty answer. Try again or request a clue.",
                "depth_level": self.depth_level,
            }

        if norm_user == norm_target:
            already = puzzle.puzzle_id in self.solved_ids
            self.solved_ids.add(puzzle.puzzle_id)
            self.unlocked_rewards.add(puzzle.reward_id)
            return {
                "ok": True, "secret": False, "already_solved": already,
                "puzzle_id": puzzle.puzzle_id, "reward_id": puzzle.reward_id,
                "message": f"Solved! Reward unlocked: {puzzle.reward_id}.",
                "depth_level": self.depth_level,
            }

        return {
            "ok": False, "secret": False, "puzzle_id": puzzle.puzzle_id,
            "message": "Not quite. Try another angle or run /clue.",
            "depth_level": self.depth_level,
        }

    def record_relic(self, relic_id: str) -> dict[str, Any]:
        """Log a discovered Easter-egg relic and evaluate the Constellation Lock."""
        clean = str(relic_id).strip()
        if not clean:
            return {"ok": False, "message": "Invalid relic ID."}
        is_new = clean not in self.relics_found
        self.relics_found.add(clean)
        if len(self.relics_found) >= 1:
            self.unlocked_rewards.add("badge_deep_diver")
        constellation = self.constellation_status()
        return {
            "ok": True,
            "is_new": is_new,
            "relic_id": clean,
            "relics_count": len(self.relics_found),
            "depth_level": self.depth_level,
            "constellation": constellation,
        }

    def http_headers(self, slug: str = "logos_os", nonce: str = "0") -> dict[str, str]:
        """Generate safe, non-sensitive rotating discovery headers for /builds/*."""
        h = _digest_int(self.seed, f"hdr:{slug}:{nonce}")
        sym = GLYPH_SYMBOLS[h % len(GLYPH_SYMBOLS)]
        seed_hex = f"{(h & 0xFFFFFFFF):08x}"
        b64_hint = base64.b64encode(f"try /api/rabbithole/clue | /.well-known/ozone-rabbit-hole | {slug}".encode("ascii")).decode("ascii")
        return {
            "X-OZone-Sigil": sym,
            "X-OZone-Depth-Hint": b64_hint,
            "X-OZone-Cipher-Seed": seed_hex,
        }

    def discovery_beacon(self) -> dict[str, Any]:
        """Return the /.well-known/ozone-rabbit-hole discovery document."""
        encoded = base64.b64encode(
            b"logos_os -> aether_social -> concierge -> aether_glyph -> century_lab | find 3 relics"
        ).decode("ascii")
        return {
            "ok": True,
            "schema": "OZONE_RABBIT_HOLE_BEACON_V2",
            "zone": "O Zone",
            "clue_endpoint": "/api/rabbithole/clue",
            "solve_endpoint": "/api/rabbithole/solve",
            "client_script": "/rabbit_hole_client.js",
            "pages": list(PAGES),
            "constellation_required_pages": CONSTELLATION_REQUIRED_PAGES,
            "encoded_map": encoded,
            "hint": "Base64-decode encoded_map and watch X-OZone-Sigil headers on /builds/*.",
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": "OZONE_RABBIT_HOLE_LEDGER_V2",
            "seed": self.seed,
            "cursor": self.cursor,
            "depth_level": self.depth_level,
            "seen_ids": sorted(self.seen_ids),
            "solved_ids": sorted(self.solved_ids),
            "relics_found": sorted(self.relics_found),
            "unlocked_rewards": sorted(self.unlocked_rewards),
            "chain_progress": dict(self.chain_progress),
            "constellation": self.constellation_status(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RabbitHoleEngine:
        return cls(
            seed=str(data.get("seed", "logos-o-zone-rabbithole-v2")),
            seen_ids=data.get("seen_ids", []),
            solved_ids=data.get("solved_ids", []),
            relics_found=data.get("relics_found", []),
            unlocked_rewards=data.get("unlocked_rewards", []),
            chain_progress=data.get("chain_progress", {}),
            cursor=int(data.get("cursor", 0)),
        )

    def save_ledger(self, path: str | Path) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return out

    @classmethod
    def load_ledger(cls, path: str | Path) -> RabbitHoleEngine:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(raw)


if __name__ == "__main__":
    engine = RabbitHoleEngine()
    print(json.dumps({"beacon": engine.discovery_beacon(), "chain": engine.make_chain_puzzle(0).to_dict()}, indent=2))
