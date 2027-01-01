#!/usr/bin/env python3
"""LOGOS Gauntlet — Learn to Earn Lifetime Edition (O Zone Academy Engine).

Stdlib-only adaptive learning engine covering 12 sovereign domains:
Scripture, History, Coding, Physics, Math & Logic, Cryptography, Astronomy,
Chemistry, Biology, Economics, Philosophy, and Engineering.

Features:
  - Adaptive difficulty Tiers 1-5 per domain
  - Cryptographic RNG (secrets.SystemRandom) with rolling anti-repeat windows
    (recent_ids capped at 24, recent_fingerprints capped at 32, avoiding
    back-to-back same domain in Mixed mode)
  - Parameterized procedural generators across all 12 domains
  - Strict 3-attempt teaching loop with 6-hour app lock (21,600 seconds)
  - Persistent Twin-Gun Cyber Defense arcade high-score state (Top 10)
    with silent free-pass benchmark award (strictly beating prev high score)
  - Every-100 Achievement Gates (100, 200, 300, 400, 500) + strict 144,000
    OZGC1 local Lifetime License Certificate generator and verifier
  - Zero external dependencies, zero secrets, zero network calls.
"""
from __future__ import annotations

import collections
import dataclasses
import hashlib
import hmac
import json
import pathlib
import re
import secrets
import time
from typing import Any

DOMAINS = (
    "scripture",
    "history",
    "coding",
    "physics",
    "math_logic",
    "cryptography",
    "astronomy",
    "chemistry",
    "biology",
    "economics",
    "philosophy",
    "engineering",
)

DOMAIN_LABELS: dict[str, str] = {
    "scripture": "Scripture",
    "history": "History",
    "coding": "Coding",
    "physics": "Physics",
    "math_logic": "Math & Logic",
    "cryptography": "Cryptography",
    "astronomy": "Astronomy",
    "chemistry": "Chemistry",
    "biology": "Biology",
    "economics": "Economics",
    "philosophy": "Philosophy",
    "engineering": "Engineering",
}

MAX_ATTEMPTS = 3
MAX_HINTS = 3
INITIAL_HINTS = 3
QUESTIONS_PER_HINT = 10
APP_LOCK_SECONDS = 6 * 60 * 60  # 21600 seconds (6 hours)
LICENSE_UNLOCK_SOLVES = 144_000
CERTIFICATE_SCHEMA = "OZGC1"
LOCAL_EDITION_SIGNING_LABEL = "LOGOS-GAUNTLET-LOCAL-OZONE-EDITION-V1"
RECENT_IDS_CAP = 24
RECENT_FINGERPRINTS_CAP = 32
ARCADE_TOP_CAP = 10

_SYS_RNG = secrets.SystemRandom()

GUMROAD_OFFERS: list[dict[str, Any]] = [
    {
        "id": "aether_suite",
        "title": "Aether Suite v7.7.0",
        "pricing": "$149 one-time lifetime (purchased version) or $9/mo for 6 months, then $19/mo",
        "url": "https://dylvelops.gumroad.com/l/aoisst",
        "summary": "All-in-one sovereign suite unifying encrypted social messaging, zero-screen-time executive concierge, and anti-phishing commerce.",
        "pillars": [
            "Aether Social: ECDH P-256 + AES-GCM-256 E2EE messaging, zero-plaintext relay, 60-digit safety numbers, burn timers, thread shred, panic zeroize wipe, and offline encrypted outbox.",
            "Aether Concierge: Zero-screen-time executive commander with duplicate-bill & price-hike detection, checking-to-treasury sweep optimizer, phishing sentinel, FIDO2 passkey readiness, and offline read-aloud briefs.",
            "Hey LOGOS Commerce: Anti-phishing & price-tamper checkout gate, tokenized vault (never stores raw PAN/CVV), and SHA-256 hash-chained receipt vault.",
        ],
    },
    {
        "id": "ai_atlas_workbench",
        "title": "LOGOS AI Atlas Business Workbench v1.4.1",
        "pricing": "One-time lifetime single-business license",
        "url": "https://dylvelops.gumroad.com/l/tzceha",
        "summary": "Local-first business workbench with Command Chat, hybrid local indexer, business task bots, finance search, local MCP server, optional local Ollama support, diagnostics/accessibility, Local Commander (11 stdio MCP tools, SHA-256 undo, hash-chained audit), and Trade Desk (paper-only Believer/Doubter/Risk council).",
        "pillars": [],
    },
    {
        "id": "ai_atlas_v1",
        "title": "LOGOS AI Atlas v1.0.0",
        "pricing": "One-time lifetime single-business license",
        "url": "https://dylvelops.gumroad.com/l/glkdhzz",
        "summary": "Foundational single-business AI Atlas edition for teams operating strictly on local hardware with verifiable custody.",
        "pillars": [],
    },
    {
        "id": "personal_edition",
        "title": "LOGOS v1 Personal Edition v1.0.13",
        "pricing": "Lifetime license (klhcfz) or launch/monthly option (mqbnyf)",
        "url": "https://dylvelops.gumroad.com/l/klhcfz",
        "monthly_url": "https://dylvelops.gumroad.com/l/mqbnyf",
        "summary": "Sovereign local personal AI workspace packaged as a verified clean zip + .sha256 checksum.",
        "pillars": [],
    },
]
STOREFRONT_URL = "https://dylvelops.gumroad.com"

SOVEREIGNTY_GUARANTEES: list[dict[str, str]] = [
    {
        "id": "zero_tracking",
        "title": "Zero Tracking, Zero Telemetry, Zero Cookies, Zero CDNs",
        "detail": "100% local vanilla HTML/CSS/JS running directly in your browser or local O Zone loopback (127.0.0.1) with zero external fonts, ad networks, or analytics.",
    },
    {
        "id": "total_ownership",
        "title": "Total User Control & Data Ownership",
        "detail": "Local browser/SQLite custody only, one-click JSON progress export/backup, and full local reset/zeroize wipe—no accounts, no external sign-in, no hidden phoning home.",
    },
    {
        "id": "verifiable_integrity",
        "title": "Verifiable Integrity & Offline Audio",
        "detail": "SHA-256 release checksums, offline-ready local design, and Web Audio synthesis for the 90 BPM Boom Bap Beat Deck and Game Lab SFX (zero remote MP3s).",
    },
]

COMMERCIAL_DISCLOSURES: dict[str, str] = {
    "auto_renew": "All subscriptions will automatically renew every month after six months unless unsubscribed.",
    "promo_pricing": "Promotional prices are subject to change.",
    "terms": "Software is provided AS-IS. All sales are final and non-refundable. Lifetime licenses apply to the purchased single version.",
}

ANSWER_BOOST_PACK: dict[str, Any] = {
    "id": "boost_100",
    "answers": 100,
    "price_usd": 10.0,
    "label": "100 Answers Boost Pack",
    "pricing_label": "$10 one-time",
    "checkout_status": "sandbox_only",
    "note": "Local sandbox preview only — live payment processing is not yet wired to a Gumroad listing. No real charge occurs; never stores PAN/CVV/card data.",
    "terms": "Optional boost pack terms: provided AS-IS, all sales final and non-refundable.",
}

PASSES_PACK: dict[str, Any] = {
    "id": "passes_100",
    "passes": 100,
    "price_usd": 10.0,
    "label": "100 Passes Pack",
    "pricing_label": "$10 one-time",
    "checkout_status": "sandbox_only",
    "note": "Local sandbox preview only — live payment processing is not yet wired to a Gumroad listing. No real charge occurs; never stores PAN/CVV/card data.",
    "terms": "Optional passes pack terms: provided AS-IS, all sales final and non-refundable.",
}

ACHIEVEMENT_GATES: list[dict[str, Any]] = [
    {
        "points": 100,
        "id": "gate_100_hud_beatdeck",
        "title": "Spectral Obsidian HUD + 90 BPM Boom Bap Beat Deck",
        "unlocks": [
            "Spectral Obsidian visual HUD theme toggle",
            "Local 90 BPM East Coast Boom Bap Beat Deck (Web Audio API, zero MP3s)",
        ],
    },
    {
        "points": 200,
        "id": "gate_200_glyph_lens",
        "title": "Aether Glyph (OZG1) Cipher Lens",
        "unlocks": [
            "Interactive OZG1 glyph preview and cipher lens encoder",
            "Local-only glyph signature readout inside the Gauntlet HUD",
        ],
    },
    {
        "points": 300,
        "id": "gate_300_century_lab",
        "title": "Century Lab (2126) Proof Bench & Self-Healing Vault",
        "unlocks": [
            "Century Lab (2126) deterministic proof bench panel",
            "Self-healing vault parity check preview",
        ],
    },
    {
        "points": 400,
        "id": "gate_400_mesh_recall",
        "title": "Offline Mesh Sync & Blind Semantic Recall",
        "unlocks": [
            "Offline O Zone mesh sync readiness module",
            "Blind semantic recall hash drill mode",
        ],
    },
    {
        "points": 500,
        "id": "gate_500_ascendant_rank",
        "title": "Ascendant Rank Badge (Toward 144,000 Correct Answers)",
        "unlocks": [
            "Ascendant Rank emblem & milestone marker",
            "Live telemetry tracking toward the 144,000 correct-answer Lifetime License",
        ],
    },
    {
        "points": 144000,
        "metric": "solves",
        "id": "gate_144000_lifetime_cert",
        "title": "Earned Free Lifetime License Certificate (144,000 Correct Answers)",
        "unlocks": [
            "Deterministically signed local JSON certificate (OZGC1)",
            "Verifiable completion proof unlocking local LOGOS Gauntlet Core lifetime access",
        ],
    },
]


@dataclasses.dataclass(frozen=True)
class Question:
    qid: str
    domain: str
    tier: int
    prompt: str
    answer: str
    aliases: tuple[str, ...]
    hint_1: str
    hint_2: str
    explanation: str
    choices: tuple[str, ...] = ()
    procedural: bool = False

    def fingerprint(self) -> str:
        return hashlib.sha256(_norm(self.prompt).encode("utf-8")).hexdigest()[:16]

    def public_view(self, attempt_count: int = 0) -> dict[str, Any]:
        return {
            "qid": self.qid,
            "domain": self.domain,
            "domain_label": DOMAIN_LABELS.get(self.domain, self.domain.title()),
            "tier": self.tier,
            "prompt": self.prompt,
            "choices": list(self.choices),
            "attempt_count": attempt_count,
            "attempts_remaining": max(0, MAX_ATTEMPTS - attempt_count),
            "max_attempts": MAX_ATTEMPTS,
            "procedural": self.procedural,
        }


def _norm(text: str) -> str:
    s = str(text or "").strip().lower()
    s = re.sub(r"[^a-z0-9.\-+:/ ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _build_base_bank() -> list[Question]:
    """112 curated questions across 12 domains, every domain spanning Tiers 1-5."""
    q: list[Question] = []

    # ---- SCRIPTURE (12) ----
    scripture = [
        ("scr_01", 1, "How many books are in the Protestant Old Testament?", "39", ("thirty nine", "thirty-nine"),
         "Count 3 x 13.", "The New Testament has 27 books; the full canon has 66.",
         "The Protestant Old Testament contains 39 books (66 total minus 27 New Testament books)."),
        ("scr_02", 1, "Which book immediately follows Genesis?", "Exodus", ("the book of exodus",),
         "It records the departure from Egypt.", "Its Greek name means 'exit' or 'way out'.",
         "Exodus is the second book of the Pentateuch, following Genesis and narrating Israel's deliverance from Egypt."),
        ("scr_03", 1, "In which Gospel does the Sermon on the Mount appear in chapters 5 to 7?", "Matthew", ("gospel of matthew",),
         "It is the first book of the New Testament.", "It opens with a genealogy from Abraham to Jesus.",
         "The Sermon on the Mount is recorded in Matthew 5–7, opening with the Beatitudes."),
        ("scr_04", 2, "Who interpreted Nebuchadnezzar's dream of the great statue in Daniel 2?", "Daniel", ("belteshazzar",),
         "The book itself bears his name.", "He was a Judean exile serving in Babylon.",
         "Daniel revealed and interpreted Nebuchadnezzar's statue dream in Daniel 2, describing four successive kingdoms."),
        ("scr_05", 2, "How many days and nights did rain fall during Noah's flood in Genesis 7:12?", "40", ("forty", "40 days"),
         "It is the same number as Jesus' fasting in the wilderness.", "Count four decades.",
         "Genesis 7:12 states that rain fell on the earth for 40 days and 40 nights."),
        ("scr_06", 2, "Which apostle wrote the letter to the church at Rome (Romans)?", "Paul", ("apostle paul", "saul", "saul of tarsus"),
         "He was originally from Tarsus.", "He authored most of the New Testament epistles.",
         "The Apostle Paul wrote Romans (c. AD 57), laying out a systematic exposition of the gospel."),
        ("scr_07", 3, "Which Old Testament prophet confronted King David with the parable of the ewe lamb?", "Nathan", ("prophet nathan",),
         "He told David, 'You are the man!'", "His name means 'he gave' in Hebrew.",
         "The prophet Nathan confronted David in 2 Samuel 12 using the parable of a rich man taking a poor man's only lamb."),
        ("scr_08", 3, "In which epistle is the 'Armor of God' passage found?", "Ephesians", ("letter to the ephesians",),
         "It is in chapter 6 of a prison epistle.", "Written to believers in a major port city of Asia Minor.",
         "Paul describes the Armor of God (belt of truth, breastplate of righteousness, shield of faith) in Ephesians 6:10–18."),
        ("scr_09", 3, "Which river was Naaman told to wash in seven times to be healed of leprosy?", "Jordan", ("jordan river", "the jordan"),
         "It flows between the Sea of Galilee and the Dead Sea.", "It is the same river where John baptized Jesus.",
         "In 2 Kings 5, Elisha instructed Naaman the Syrian commander to dip seven times in the Jordan River."),
        ("scr_10", 4, "What is the shortest verse in English translations of the Bible (John 11:35)?", "Jesus wept", ("jesus wept.",),
         "Two words spoken in grief at Bethany.", "It occurs just before Lazarus is raised.",
         "John 11:35 ('Jesus wept.') is the shortest verse in most English Bible translations, showing Christ's compassion."),
        ("scr_11", 4, "Which Old Testament book contains the acrostic poems of mourning over Jerusalem's fall?", "Lamentations", ("book of lamentations",),
         "Traditionally associated with Jeremiah.", "It sits right after Jeremiah in English Bibles.",
         "Lamentations consists of five poetic laments (four acrostic) mourning Babylon's destruction of Jerusalem in 586 BC."),
        ("scr_12", 5, "In Revelation 1:11, how many churches in Asia receive individual letters?", "7", ("seven", "seven churches"),
         "A number symbolizing completeness throughout Revelation.", "Ephesus is the first and Laodicea is the last.",
         "Revelation 2–3 contains letters to seven churches: Ephesus, Smyrna, Pergamum, Thyatira, Sardis, Philadelphia, and Laodicea."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in scripture:
        q.append(Question(qid, "scripture", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- HISTORY (12) ----
    history = [
        ("his_01", 1, "In what year was the United States Declaration of Independence adopted?", "1776", (),
         "It was signed in Philadelphia on July 4.", "Late 18th century, thirteen years before the French Revolution.",
         "The Continental Congress formally adopted the Declaration of Independence on July 4, 1776."),
        ("his_02", 1, "In what year did Apollo 11 first land humans on the Moon?", "1969", (),
         "Late 1960s, on July 20.", "Neil Armstrong and Buzz Aldrin walked on the lunar surface.",
         "Apollo 11 landed on the Moon on July 20, 1969, fulfilling the decade's crewed lunar mission goal."),
        ("his_03", 1, "In what year did the Berlin Wall fall?", "1989", (),
         "November 9, at the close of the 1980s.", "Two years before the dissolution of the Soviet Union.",
         "The Berlin Wall fell on November 9, 1989, accelerating German reunification in 1990."),
        ("his_04", 2, "In what year was the Magna Carta sealed at Runnymede?", "1215", (),
         "Early 13th century during King John's reign.", "Think of the digits 1-2-1-5.",
         "King John of England sealed the Magna Carta in 1215, establishing limits on royal authority."),
        ("his_05", 2, "In what year did Johannes Gutenberg's movable-type printing press begin major production in Mainz?", "1450", ("c. 1450", "1455"),
         "Mid-15th century, just before the Gutenberg Bible.", "A round year halfway through the 1400s.",
         "Gutenberg developed his movable-type press around 1450, followed by the 42-line Bible around 1455."),
        ("his_06", 2, "In what year did the Western Roman Empire traditionally end with the deposition of Romulus Augustulus?", "476", ("476 ad", "476 ce"),
         "Late 5th century AD.", "Odoacer deposed the last Western emperor.",
         "In AD 476, Odoacer deposed Romulus Augustulus, marking the conventional end of the Western Roman Empire."),
        ("his_07", 3, "In what year did the Wright brothers achieve the first powered, controlled flight at Kitty Hawk?", "1903", (),
         "December 17, very early 20th century.", "Three years into the 1900s.",
         "Orville and Wilbur Wright flew the Wright Flyer at Kitty Hawk, North Carolina on December 17, 1903."),
        ("his_08", 3, "In what year did the Battle of Hastings take place?", "1066", (),
         "11th century Norman Conquest of England.", "William the Conqueror defeated Harold II.",
         "The Battle of Hastings was fought on October 14, 1066, reshaping English law, language, and feudal governance."),
        ("his_09", 3, "In what year did the Peace of Westphalia end the Thirty Years' War?", "1648", (),
         "Mid-17th century, thirty years after 1618.", "1618 + 30 = ?",
         "The Peace of Westphalia (1648) ended the Thirty Years' War and helped define modern sovereign statehood."),
        ("his_10", 4, "In what year was the first transcontinental railroad completed at Promontory Summit, Utah?", "1869", (),
         "One hundred years before the Apollo 11 Moon landing.", "May 10, post-Civil War Reconstruction era.",
         "The Golden Spike was driven on May 10, 1869, linking the Central Pacific and Union Pacific railroads."),
        ("his_11", 4, "In what year was the Treaty of Verdun signed, dividing the Carolingian Empire?", "843", ("843 ad", "843 ce"),
         "Mid-9th century, 43 years after Charlemagne's coronation in 800.", "It created West, Middle, and East Francia.",
         "The Treaty of Verdun (843) split Charlemagne's empire among his three grandsons, laying roots for France and Germany."),
        ("his_12", 5, "In what year was the Code of Justinian (Codex Justinianus) first promulgated?", "529", ("529 ad", "529 ce"),
         "Early 6th century under Emperor Justinian I in Constantinople.", "Same year Benedict founded Monte Cassino.",
         "The first edition of the Codex Justinianus was issued in AD 529, codifying centuries of Roman jurisprudence."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in history:
        q.append(Question(qid, "history", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- CODING (12) ----
    coding = [
        ("cod_01", 1, "What is the time complexity of binary search on a sorted array of n items?", "O(log n)", ("ologn", "log n", "log(n)"),
         "Each comparison cuts the search space in half.", "Use standard Big-O notation with log.",
         "Binary search halves the remaining interval on each step, giving O(log n) worst-case time complexity."),
        ("cod_02", 1, "Which Python built-in function returns the number of items in a list or string?", "len", ("len()",),
         "Three letters, short for length.", "Example: ___(my_list) == 5.",
         "Python's len() returns an object's length in O(1) time for built-in sequences like lists, tuples, and strings."),
        ("cod_03", 1, "In HTTP, which numeric status code means 'Not Found'?", "404", (),
         "It is in the 4xx client-error family.", "Famous web error for a missing resource.",
         "HTTP 404 Not Found indicates the server could not find the requested resource."),
        ("cod_04", 2, "Which data structure operates strictly on a First-In, First-Out (FIFO) basis?", "queue", ("a queue", "fifo queue"),
         "Think of people standing in a line.", "Contrast with a stack, which is LIFO.",
         "A queue enqueues at the rear and dequeues from the front, enforcing First-In, First-Out (FIFO) order."),
        ("cod_05", 2, "What is the decimal value of the binary number 10110?", "22", (),
         "Add powers of two: 16 + 0 + 4 + 2 + 0.", "16 + 4 + 2 = ?",
         "In binary, 10110 = 1*16 + 0*8 + 1*4 + 1*2 + 0*1 = 22."),
        ("cod_06", 2, "In Git, which command creates a new local copy of an existing remote repository?", "git clone", ("clone",),
         "It copies the repo and its commit history.", "Two words starting with 'git'.",
         "`git clone <url>` downloads a repository along with its full commit history and remote tracking refs."),
        ("cod_07", 3, "What is the worst-case time complexity of quicksort without randomization or median-of-three?", "O(n^2)", ("on^2", "n^2", "o(n2)", "n2"),
         "Unbalanced pivots shrink the array by only 1 element each call.", "Quadratic Big-O notation.",
         "With consistently poor pivot choices (e.g., already-sorted input), naive quicksort degrades to O(n^2) time."),
        ("cod_08", 3, "What is the output bit length of a SHA-256 cryptographic digest?", "256", ("256 bits",),
         "The name tells you the exact bit count.", "32 bytes x 8 bits per byte.",
         "SHA-256 always produces a 256-bit (32-byte, 64 hex character) cryptographic digest."),
        ("cod_09", 3, "Which SQL clause filters grouped rows AFTER a GROUP BY aggregation?", "HAVING", ("having clause",),
         "WHERE filters rows before grouping; this filters after.", "Starts with H, six letters.",
         "In SQL, WHERE filters individual rows prior to grouping, while HAVING filters aggregated groups afterward."),
        ("cod_10", 4, "In Python, which stdlib module provides constant-time digest comparison via compare_digest()?", "hmac", ("hmac module",),
         "Four letters; stands for Hash-based Message Authentication Code.", "Often paired with hashlib.",
         "The `hmac` module exposes `hmac.compare_digest(a, b)` to prevent timing side-channel leaks during verification."),
        ("cod_11", 4, "In graph theory, which algorithm finds shortest paths in weighted graphs with non-negative edges?", "Dijkstra", ("dijkstra's", "dijkstra's algorithm", "dijkstra algorithm"),
         "Named after a Dutch computer scientist.", "Uses a min-priority queue to relax edges greedily.",
         "Dijkstra's algorithm computes single-source shortest paths when all edge weights are non-negative."),
        ("cod_12", 5, "In a Merkle tree with n leaves, how many hashes (excluding the leaf itself) form an inclusion proof?", "ceil(log2(n))", ("log2(n)", "log n", "o(log n)"),
         "You need one sibling hash at each level up to the root.", "For 8 leaves, it takes 3 sibling hashes.",
         "A Merkle inclusion proof contains one sibling hash per tree level, scaling logarithmically as ceil(log2(n))."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in coding:
        q.append(Question(qid, "coding", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- PHYSICS (12) ----
    physics = [
        ("phy_01", 1, "What is the SI unit of force?", "newton", ("newtons", "n"),
         "Named after Isaac _____.", "Defined as kg * m / s^2.",
         "One newton (N) is the force required to accelerate a 1 kg mass at 1 m/s^2."),
        ("phy_02", 1, "What is the approximate speed of light in vacuum in m/s (scientific notation or 3e8)?", "3e8", ("300000000", "299792458", "3*10^8", "3x10^8"),
         "Roughly 300 million meters per second.", "Exact value is 299,792,458 m/s; shorthand 3e8.",
         "Light travels in vacuum at exactly c = 299,792,458 m/s (approximately 3.0 x 10^8 m/s)."),
        ("phy_03", 1, "According to Ohm's Law, voltage V equals current I multiplied by what quantity?", "resistance", ("r",),
         "V = I * ? Measured in ohms.", "Opposition to electric current flow.",
         "Ohm's Law states V = I * R, where R is electrical resistance measured in ohms."),
        ("phy_04", 2, "What is the SI unit of electrical power?", "watt", ("watts", "w"),
         "Equal to 1 joule per second.", "Named after James ____.",
         "The watt (W) is the SI unit of power, equal to 1 joule of energy transferred per second."),
        ("phy_05", 2, "Which law states that every action has an equal and opposite reaction?", "Newton's third law", ("third law", "newtons third law", "3rd law", "newton's 3rd law"),
         "Part of Newton's three laws of motion.", "It comes after F = ma.",
         "Newton's Third Law states that forces between two interacting bodies are equal in magnitude and opposite in direction."),
        ("phy_06", 2, "What is the kinetic energy (in joules) of a 2 kg mass moving at 3 m/s?", "9", ("9 j", "9 joules"),
         "Use KE = 0.5 * m * v^2.", "0.5 * 2 * 9 = ?",
         "KE = (1/2) * m * v^2 = 0.5 * 2 * 3^2 = 9 J."),
        ("phy_07", 3, "What is the SI unit of frequency (cycles per second)?", "hertz", ("hz",),
         "Abbreviated Hz.", "Named after Heinrich _____.",
         "One hertz (Hz) equals one cycle per second."),
        ("phy_08", 3, "In thermodynamics, which quantity measures the dispersal of energy or number of microstates?", "entropy", ("s",),
         "Symbol S; tends to increase in isolated systems.", "Central to the Second Law of Thermodynamics.",
         "Entropy (S) quantifies microscopic disorder/energy dispersal; total entropy of an isolated system never decreases."),
        ("phy_09", 3, "What particle carries a negative elementary charge around an atomic nucleus?", "electron", ("electrons",),
         "It is a lepton much lighter than protons or neutrons.", "Its flow forms electric current in metals.",
         "Electrons carry a charge of -1.602 x 10^-19 C and occupy quantized orbitals around the nucleus."),
        ("phy_10", 4, "What is the SI unit of magnetic flux density (magnetic field strength B)?", "tesla", ("t",),
         "Abbreviated T; equals 1 Wb/m^2.", "Named after Nikola _____.",
         "The tesla (T) measures magnetic flux density, defined as 1 newton per ampere-meter."),
        ("phy_11", 4, "What dimensionless number is the ratio of flow speed to the local speed of sound?", "Mach", ("mach number",),
         "Supersonic jets fly faster than ____ 1.", "Named after Ernst ____.",
         "The Mach number (M = v / c_sound) classifies subsonic (M < 1), transonic, and supersonic (M > 1) flow."),
        ("phy_12", 5, "In quantum mechanics, the minimum product of position and momentum uncertainties is hbar divided by what integer?", "2", ("two",),
         "Heisenberg: Delta x * Delta p >= hbar / ?", "Half of the reduced Planck constant.",
         "Heisenberg's uncertainty principle states sigma_x * sigma_p >= hbar / 2."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in physics:
        q.append(Question(qid, "physics", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- MATH & LOGIC (8) ----
    math_logic = [
        ("mth_01", 1, "What is the only even prime number?", "2", ("two",),
         "Every larger even integer is divisible by 2.", "It is the smallest prime number.",
         "2 is the only even prime because all other even integers greater than 2 have 2 as a proper factor."),
        ("mth_02", 1, "What is the sum of the interior angles of a Euclidean triangle (in degrees)?", "180", ("180 degrees", "180 deg"),
         "Twice a right angle.", "A straight line forms this angle.",
         "In Euclidean geometry, the three interior angles of any triangle sum to 180 degrees."),
        ("mth_03", 2, "What is the derivative of x^3 with respect to x?", "3x^2", ("3*x^2", "3x2"),
         "Apply the power rule: d/dx(x^n) = n*x^(n-1).", "Multiply by 3 and reduce the exponent by 1.",
         "By the power rule, d/dx(x^3) = 3x^(3-1) = 3x^2."),
        ("mth_04", 2, "What is 6! (6 factorial)?", "720", (),
         "Multiply 6 * 5 * 4 * 3 * 2 * 1.", "5! = 120; multiply by 6.",
         "6! = 6 * 5 * 4 * 3 * 2 * 1 = 720."),
        ("mth_05", 3, "In propositional logic, what is the contrapositive of 'If P then Q' (P -> Q)?", "not Q -> not P", ("if not q then not p", "~q -> ~p", "if not q, then not p"),
         "Swap and negate both statements.", "It is logically equivalent to P -> Q.",
         "The contrapositive of P -> Q is (not Q) -> (not P), which always shares the same truth value."),
        ("mth_06", 3, "What is the value of log2(64)?", "6", ("six",),
         "2 raised to what power equals 64?", "2^5 = 32.",
         "Since 2^6 = 64, log2(64) = 6."),
        ("mth_07", 4, "What is the determinant of the 2x2 matrix [[3, 2], [1, 4]]?", "10", (),
         "Use ad - bc.", "3*4 - 2*1 = ?",
         "For [[a, b], [c, d]], det = ad - bc = (3)(4) - (2)(1) = 12 - 2 = 10."),
        ("mth_08", 5, "According to Euler's formula for connected planar graphs, V - E + F equals what integer?", "2", ("two",),
         "Test it on a cube: 8 - 12 + 6.", "Test on a tetrahedron: 4 - 6 + 4.",
         "Euler's polyhedral formula states V - E + F = 2 for every connected planar graph."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in math_logic:
        q.append(Question(qid, "math_logic", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- CRYPTOGRAPHY (8) ----
    cryptography = [
        ("cry_01", 1, "How many bits are in one byte?", "8", ("eight", "8 bits"),
         "A byte holds 256 distinct values (2^?).", "Two nibbles make one byte.",
         "A standard byte consists of 8 bits, representing 2^8 = 256 distinct states."),
        ("cry_02", 1, "Which type of encryption uses the same key for both encryption and decryption?", "symmetric", ("symmetric encryption", "symmetric key"),
         "Contrast with asymmetric (public-key) cryptography.", "AES and ChaCha20 are examples.",
         "Symmetric encryption uses a single shared secret key for both encrypting and decrypting data."),
        ("cry_03", 2, "What is the key size (in bits) of AES-256?", "256", ("256 bits",),
         "The number is right in the algorithm name.", "32 bytes times 8 bits.",
         "AES-256 uses a 256-bit (32-byte) symmetric key."),
        ("cry_04", 2, "Which classic substitution cipher shifts each letter of the alphabet by a fixed offset?", "Caesar", ("caesar cipher", "shift cipher"),
         "Named after a Roman general.", "ROT13 is a specific case of this cipher.",
         "The Caesar cipher shifts each letter by a constant integer modulo 26."),
        ("cry_05", 3, "Which key-exchange protocol allows two parties to derive a shared secret over a public channel using discrete logs or elliptic curves?", "Diffie-Hellman", ("diffie hellman", "ecdh", "dh"),
         "Hyphenated surname of two 1976 pioneers.", "ECDH is its elliptic-curve variant.",
         "Diffie-Hellman (and ECDH) lets two parties agree on a shared secret without transmitting it directly."),
        ("cry_06", 3, "In AEAD encryption like AES-GCM or ChaCha20-Poly1305, what should NEVER be reused with the same key?", "nonce", ("iv", "a nonce", "initialization vector"),
         "Short for 'number used once'.", "Reusing it breaks confidentiality and authenticity.",
         "Reusing a nonce/IV under the same AEAD key catastrophically leaks XORed plaintext and enables forgery."),
        ("cry_07", 4, "What attack complexity (in evaluations) does the birthday paradox give for finding a collision in an n-bit hash?", "2^(n/2)", ("2^n/2", "o(2^(n/2))", "sqrt(2^n)"),
         "Square root of the output space 2^n.", "For a 256-bit hash, it is about 2^128.",
         "By the birthday bound, collision search on an n-bit hash requires roughly 2^(n/2) evaluations."),
        ("cry_08", 5, "In Shamir's Secret Sharing with threshold k, what is the degree of the secret-encoding polynomial?", "k-1", ("k - 1",),
         "Two points define a line (degree 1).", "k points uniquely determine a polynomial of degree ___.",
         "A degree (k - 1) polynomial is uniquely determined by any k distinct points via Lagrange interpolation."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in cryptography:
        q.append(Question(qid, "cryptography", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- ASTRONOMY (8) ----
    astronomy = [
        ("ast_01", 1, "Which planet is closest to the Sun?", "Mercury", (),
         "It is the smallest major planet.", "It orbits the Sun in just 88 Earth days.",
         "Mercury is the innermost planet in our Solar System, orbiting at an average distance of 0.39 AU."),
        ("ast_02", 1, "What is the name of the galaxy that contains our Solar System?", "Milky Way", ("the milky way", "milky way galaxy"),
         "A barred spiral galaxy visible as a luminous band at night.", "Derived from Greek 'galaxias kyklos' (milky circle).",
         "Our Solar System resides in the Orion Arm of the Milky Way barred spiral galaxy."),
        ("ast_03", 2, "What is the average distance from Earth to the Sun called (1 ____)?", "astronomical unit", ("au", "1 au"),
         "Abbreviated AU (~149.6 million km).", "Two words starting with 'astronomical'.",
         "One astronomical unit (AU) is defined as exactly 149,597,870.7 km."),
        ("ast_04", 2, "Which planet is known as the Red Planet due to iron oxide dust on its surface?", "Mars", (),
         "The fourth planet from the Sun.", "Home to Olympus Mons, the tallest volcano in the Solar System.",
         "Mars appears reddish because iron-oxide dust coats much of its rocky surface."),
        ("ast_05", 3, "Which Kepler law states that a planet sweeps out equal areas in equal times?", "second", ("second law", "kepler's second law", "2nd law", "2"),
         "It expresses conservation of angular momentum.", "Between his first and third laws.",
         "Kepler's Second Law states the radius vector from the Sun to a planet sweeps equal areas in equal time intervals."),
        ("ast_06", 3, "What is the boundary around a black hole beyond which not even light can escape?", "event horizon", ("the event horizon",),
         "Defined by the Schwarzschild radius for a non-rotating black hole.", "Two words: event ______.",
         "The event horizon marks the point of no return where escape velocity reaches the speed of light."),
        ("ast_07", 4, "What spectral class letter represents Sun-like yellow main-sequence stars?", "G", ("g2v", "class g"),
         "In the sequence O B A F _ K M.", "Our Sun is a _2V star.",
         "The Sun is a G2V main-sequence star with a surface temperature near 5,778 K."),
        ("ast_08", 5, "Approximately what is the Chandrasekhar limit (in solar masses) above which a white dwarf collapses?", "1.4", ("1.44", "1.4 solar masses", "1.44 solar masses"),
         "Between 1.3 and 1.5 solar masses.", "Calculated by Subrahmanyan Chandrasekhar in 1930.",
         "The Chandrasekhar limit is about 1.44 solar masses, the maximum mass supported by electron degeneracy pressure."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in astronomy:
        q.append(Question(qid, "astronomy", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- CHEMISTRY (8) ----
    chemistry = [
        ("chm_01", 1, "What is the chemical symbol for water?", "H2O", ("h2o",),
         "Two hydrogen atoms and one oxygen atom.", "Three characters.",
         "Water has the molecular formula H2O: two hydrogen atoms covalently bonded to one oxygen atom."),
        ("chm_02", 1, "What is the chemical symbol for gold?", "Au", ("au",),
         "From the Latin word 'aurum'.", "Atomic number 79.",
         "Gold's symbol Au derives from Latin 'aurum' (shining dawn)."),
        ("chm_03", 2, "What is the atomic number of Carbon?", "6", ("six",),
         "It has 6 protons in its nucleus.", "Right before Nitrogen (7).",
         "Carbon has atomic number 6, meaning every carbon atom contains 6 protons."),
        ("chm_04", 2, "What pH value represents a neutral aqueous solution at 25 degrees Celsius?", "7", ("seven", "ph 7"),
         "Right in the middle of the 0–14 scale.", "Pure water has this pH.",
         "A pH of 7 indicates equal concentrations of H+ and OH- ions (10^-7 M each) at 25 °C."),
        ("chm_05", 3, "Which gas makes up roughly 78% of Earth's dry atmosphere?", "nitrogen", ("n2",),
         "Atomic number 7; exists as a diatomic molecule.", "More abundant than oxygen (~21%).",
         "Dry air is approximately 78.08% nitrogen (N2) and 20.95% oxygen (O2)."),
        ("chm_06", 3, "What type of chemical bond involves the sharing of electron pairs between atoms?", "covalent", ("covalent bond",),
         "Contrast with ionic bonding (transfer of electrons).", "Starts with 'co-'.",
         "A covalent bond forms when two atoms share one or more pairs of valence electrons."),
        ("chm_07", 4, "In the ideal gas law PV = nRT, what does the variable 'n' represent?", "moles", ("amount of substance", "number of moles", "mol"),
         "Measured in 'mol'.", "Relates mass to molar mass.",
         "In PV = nRT, n is the amount of gas expressed in moles (mol)."),
        ("chm_08", 5, "According to the octet rule, how many valence electrons give most main-group atoms a stable noble-gas shell?", "8", ("eight",),
         "Think of the prefix 'oct-'.", "Two in s and six in p subshells.",
         "Filling the outer s (2) and p (6) orbitals yields 8 valence electrons."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in chemistry:
        q.append(Question(qid, "chemistry", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- BIOLOGY (8) ----
    biology = [
        ("bio_01", 1, "What molecule carries genetic instructions in most living organisms?", "DNA", ("deoxyribonucleic acid",),
         "Shaped as a double helix.", "Three-letter acronym.",
         "DNA (deoxyribonucleic acid) stores hereditary genetic instructions inside cells."),
        ("bio_02", 1, "Which organelle is commonly called the powerhouse of the eukaryotic cell?", "mitochondria", ("mitochondrion", "the mitochondria"),
         "Generates most of the cell's ATP.", "Has its own small circular genome.",
         "Mitochondria synthesize ATP via oxidative phosphorylation, powering cellular processes."),
        ("bio_03", 2, "In DNA, which nitrogenous base always pairs with Adenine (A)?", "Thymine", ("t",),
         "Chargaff's rule: A pairs with ___, C pairs with G.", "Starts with T (in RNA it is Uracil).",
         "In double-stranded DNA, Adenine (A) forms two hydrogen bonds with Thymine (T)."),
        ("bio_04", 2, "What process do plants use to convert light energy, water, and CO2 into glucose and oxygen?", "photosynthesis", (),
         "Occurs inside chloroplasts.", "Contains 'photo-' meaning light.",
         "Photosynthesis uses chlorophyll to turn sunlight, H2O, and CO2 into glucose and O2."),
        ("bio_05", 3, "How many pairs of chromosomes are typically found in a human somatic cell?", "23", ("23 pairs",),
         "Half of 46 total chromosomes.", "22 autosome pairs plus 1 sex chromosome pair.",
         "Human somatic cells are diploid, normally containing 23 pairs (46 total) of chromosomes."),
        ("bio_06", 3, "Which molecule serves as the primary energy currency inside living cells?", "ATP", ("adenosine triphosphate",),
         "Three-letter acronym ending in P (phosphate).", "Hydrolyzes to ADP + Pi to release energy.",
         "ATP (adenosine triphosphate) transfers chemical energy for cellular work."),
        ("bio_07", 4, "Which enzyme synthesizes a complementary RNA strand from a DNA template during transcription?", "RNA polymerase", ("rna pol",),
         "Two words: RNA _______.", "Builds RNA 5' to 3'.",
         "RNA polymerase binds to a promoter and transcribes DNA into RNA in the 5'-to-3' direction."),
        ("bio_08", 5, "In meiosis, which stage features crossing-over (homologous recombination) between non-sister chromatids?", "Prophase I", ("prophase 1",),
         "Happens very early in the first meiotic division.", "First stage of meiosis I.",
         "Crossing-over occurs during Prophase I of meiosis, shuffling alleles to increase genetic variation."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in biology:
        q.append(Question(qid, "biology", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- ECONOMICS (8) ----
    economics = [
        ("eco_01", 1, "When demand exceeds supply at the current price, what tends to happen to the price?", "increase", ("rise", "goes up", "up", "rises", "increases"),
         "A shortage pushes buyers to bid higher.", "Up or down?",
         "With excess demand (a shortage), prices tend to rise until quantity demanded equals quantity supplied."),
        ("eco_02", 1, "What does the acronym GDP stand for?", "Gross Domestic Product", ("gross domestic product",),
         "Measures total final goods and services produced within a country.", "Three words: Gross ______ Product.",
         "GDP (Gross Domestic Product) measures the market value of all final goods and services produced domestically in a period."),
        ("eco_03", 2, "What is the value of the next best alternative forgone when making a choice?", "opportunity cost", ("opportunity",),
         "Two words: ______ cost.", "Every trade-off has one.",
         "Opportunity cost is the benefit you give up by choosing one option over the next best alternative."),
        ("eco_04", 2, "What term describes a sustained general rise in the price level (reducing purchasing power)?", "inflation", (),
         "Opposite of deflation.", "Often tracked by CPI.",
         "Inflation erodes money's purchasing power as average prices rise over time."),
        ("eco_05", 3, "If nominal interest rate is 7% and inflation is 3%, what is the approximate real interest rate (in %)?", "4", ("4%", "4 percent"),
         "Use the Fisher approximation: real ≈ nominal - inflation.", "7 - 3 = ?",
         "By the Fisher approximation, real rate ≈ 7% - 3% = 4%."),
        ("eco_06", 3, "What market structure has only a single seller with high barriers to entry?", "monopoly", ("a monopoly",),
         "Prefix 'mono-' means one.", "Also the name of a famous board game.",
         "A monopoly exists when one firm is the sole supplier of a good with no close substitutes."),
        ("eco_07", 4, "What curve illustrates the trade-off between two goods given fixed resources and technology?", "production possibilities frontier", ("ppf", "production possibilities curve", "ppc"),
         "Abbreviated PPF (or PPC).", "Points on the curve are productively efficient.",
         "The Production Possibilities Frontier (PPF) shows maximum feasible output combinations for two goods."),
        ("eco_08", 5, "In game theory, what is a strategy profile where no player can improve their payoff by unilaterally deviating?", "Nash equilibrium", ("nash",),
         "Named after mathematician John ____.", "Featured in A Beautiful Mind.",
         "In a Nash equilibrium, each player's strategy is a best response to the others' strategies."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in economics:
        q.append(Question(qid, "economics", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- PHILOSOPHY (8) ----
    philosophy = [
        ("phl_01", 1, "Which ancient Greek philosopher famously taught by asking probing questions (the Socratic method)?", "Socrates", (),
         "Mentor of Plato.", "The method is named after him.",
         "Socrates used systematic questioning (elenchus) to examine beliefs and expose contradictions."),
        ("phl_02", 1, "Which branch of philosophy studies the nature of knowledge and justified belief?", "epistemology", (),
         "Comes from Greek 'episteme' (knowledge).", "Distinct from ethics and metaphysics.",
         "Epistemology investigates what knowledge is, how we justify beliefs, and the limits of certainty."),
        ("phl_03", 2, "Who wrote 'The Republic', outlining the allegory of the cave?", "Plato", (),
         "Student of Socrates, teacher of Aristotle.", "Founded the Academy in Athens.",
         "Plato wrote 'The Republic' (c. 375 BC), including the Allegory of the Cave on perception and truth."),
        ("phl_04", 2, "Which principle states that among competing hypotheses explaining the same facts, the simplest is generally preferred?", "Occam's razor", ("occams razor", "ockham's razor", "law of parsimony"),
         "Named after William of Ockham.", "Two words: _____'s razor.",
         "Occam's razor favors the hypothesis making the fewest unnecessary assumptions."),
        ("phl_05", 3, "Which Latin phrase by Rene Descartes translates to 'I think, therefore I am'?", "cogito ergo sum", ("cogito, ergo sum",),
         "Starts with 'cogito'.", "Three Latin words.",
         "Descartes wrote 'Cogito, ergo sum' as his foundational epistemic certainty."),
        ("phl_06", 3, "What logical fallacy attacks the person making an argument rather than the argument itself?", "ad hominem", ("ad hominem fallacy",),
         "Latin for 'to the person'.", "Two Latin words starting with 'ad'.",
         "An ad hominem fallacy dismisses a claim by targeting the speaker's character instead of the evidence."),
        ("phl_07", 4, "What is Immanuel Kant's universalizable moral rule called (the ____ imperative)?", "categorical", ("categorical imperative",),
         "Contrasted with a hypothetical imperative.", "Act only according to maxims you could will as universal law.",
         "Kant's categorical imperative holds unconditionally as a duty for all rational agents."),
        ("phl_08", 5, "In Aristotelian logic, what is a three-part deductive argument consisting of major premise, minor premise, and conclusion?", "syllogism", ("a syllogism",),
         "Classic example: All men are mortal; Socrates is a man; therefore Socrates is mortal.", "Starts with 'syl-'.",
         "A syllogism deduces a conclusion from two premises sharing a middle term."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in philosophy:
        q.append(Question(qid, "philosophy", tier, prompt, ans, aliases, h1, h2, exp))

    # ---- ENGINEERING (8) ----
    engineering = [
        ("eng_01", 1, "What is the unit of electrical resistance?", "ohm", ("ohms",),
         "Named after Georg Simon ___.", "Represented by the Greek letter Omega.",
         "The ohm (Omega) is the SI unit of electrical resistance (1 V/A)."),
        ("eng_02", 1, "Which simple machine consists of a rigid bar pivoting around a fulcrum?", "lever", ("a lever",),
         "Think of a seesaw or crowbar.", "One of the six classical simple machines.",
         "A lever amplifies force or distance by rotating about a fixed fulcrum."),
        ("eng_03", 2, "In control systems, what type of feedback stabilizes a system by opposing deviations from the setpoint?", "negative", ("negative feedback",),
         "Contrast with positive (runaway) feedback.", "A thermostat uses this.",
         "Negative feedback subtracts error from the input to dampen oscillations and hold a target setpoint."),
        ("eng_04", 2, "What is the unit of electrical capacitance?", "farad", ("farads", "f"),
         "Named after Michael Faraday.", "Symbol F; typically used in microfarads (uF).",
         "One farad (F) stores 1 coulomb of charge at a potential difference of 1 volt."),
        ("eng_05", 3, "In a PID controller, what do the letters P, I, and D stand for?", "Proportional Integral Derivative", ("proportional, integral, derivative", "proportional-integral-derivative"),
         "Present error, accumulated past error, predicted rate of change.", "Three calculus/math terms.",
         "A PID controller sums Proportional, Integral, and Derivative error terms to achieve smooth control."),
        ("eng_06", 3, "What is stress divided by strain within a material's elastic linear region called?", "Young's modulus", ("elastic modulus", "youngs modulus", "modulus of elasticity"),
         "Measures stiffness of a solid material.", "Named after Thomas ____.",
         "Young's modulus (E = stress / strain) quantifies a material's stiffness under uniaxial load."),
        ("eng_07", 4, "What dimensionless number predicts laminar vs. turbulent fluid flow?", "Reynolds number", ("reynolds", "re"),
         "Ratio of inertial forces to viscous forces.", "Abbreviated Re.",
         "The Reynolds number (Re = rho * v * L / mu) distinguishes smooth laminar flow from chaotic turbulence."),
        ("eng_08", 5, "According to the Nyquist-Shannon sampling theorem, sampling frequency must be strictly greater than what multiple of the highest signal frequency?", "2", ("2x", "twice", "two"),
         "Avoids aliasing in digital signal processing.", "Fs > ? * f_max.",
         "To reconstruct a band-limited signal without aliasing, sample at Fs > 2 * f_max (the Nyquist rate)."),
    ]
    for qid, tier, prompt, ans, aliases, h1, h2, exp in engineering:
        q.append(Question(qid, "engineering", tier, prompt, ans, aliases, h1, h2, exp))

    return q


BASE_BANK: list[Question] = _build_base_bank()


def generate_procedural_question(
    domain: str,
    tier: int,
    seq: int,
    rng: secrets.SystemRandom | None = None,
) -> Question:
    """Generate a parameterized question across all 12 domains using cryptographic RNG."""
    tier = max(1, min(5, int(tier)))
    gen = rng if rng is not None else _SYS_RNG
    tag = secrets.token_hex(3)

    if domain == "coding":
        kind = gen.randrange(3)
        if kind == 0:
            n = gen.randint(2 ** (tier + 1), 2 ** (tier + 3))
            ans = bin(n)[2:]
            return Question(
                qid=f"proc_cod_bin_{tier}_{seq}_{tag}",
                domain="coding",
                tier=tier,
                prompt=f"Convert decimal integer {n} to binary (no 0b prefix).",
                answer=ans,
                aliases=(f"0b{ans}",),
                hint_1=f"Find the highest power of 2 less than or equal to {n}.",
                hint_2=f"Repeatedly divide {n} by 2 and read the remainders bottom-to-top.",
                explanation=f"{n} in base-2 is {ans} (0b{ans}).",
                procedural=True,
            )
        if kind == 1:
            a = gen.randint(5 * tier, 15 * tier)
            b = gen.randint(3, 7 + tier)
            ans = str(a % b)
            return Question(
                qid=f"proc_cod_mod_{tier}_{seq}_{tag}",
                domain="coding",
                tier=tier,
                prompt=f"What does the Python expression `{a} % {b}` evaluate to?",
                answer=ans,
                aliases=(),
                hint_1="`%` is the modulo operator (remainder after integer division).",
                hint_2=f"{b} * {a // b} = {(a // b) * b}. Subtract that from {a}.",
                explanation=f"{a} = {b} * {a // b} + {a % b}, so `{a} % {b}` equals {ans}.",
                procedural=True,
            )
        bits = tier + gen.randint(2, 4)
        a = gen.randint(1, (1 << bits) - 1)
        b = gen.randint(1, (1 << bits) - 1)
        ans = str(a ^ b)
        return Question(
            qid=f"proc_cod_xor_{tier}_{seq}_{tag}",
            domain="coding",
            tier=tier,
            prompt=f"Compute the bitwise XOR result in decimal: `{a} ^ {b}`.",
            answer=ans,
            aliases=(),
            hint_1=f"Convert {a} and {b} to binary and output 1 where bits differ.",
            hint_2=f"{a} = {bin(a)[2:]} and {b} = {bin(b)[2:]} in binary.",
            explanation=f"{a} ({bin(a)[2:]}) XOR {b} ({bin(b)[2:]}) = {a ^ b} ({bin(a ^ b)[2:]}).",
            procedural=True,
        )

    if domain == "physics":
        kind = gen.randrange(3)
        if kind == 0:
            m = gen.randint(1, 3 * tier)
            a = gen.randint(2, 2 + 2 * tier)
            f = m * a
            return Question(
                qid=f"proc_phy_f_{tier}_{seq}_{tag}",
                domain="physics",
                tier=tier,
                prompt=f"Using F = m * a, what net force (in N) accelerates a {m} kg mass at {a} m/s^2?",
                answer=str(f),
                aliases=(f"{f} n", f"{f}n", f"{f} newtons"),
                hint_1="Multiply mass (kg) by acceleration (m/s^2).",
                hint_2=f"Compute {m} * {a}.",
                explanation=f"By Newton's Second Law, F = m * a = {m} * {a} = {f} N.",
                procedural=True,
            )
        if kind == 1:
            current = gen.randint(2, 2 + tier)
            resistance = gen.randint(3, 4 + 2 * tier)
            voltage = current * resistance
            return Question(
                qid=f"proc_phy_ohm_{tier}_{seq}_{tag}",
                domain="physics",
                tier=tier,
                prompt=f"Using Ohm's Law (V = I * R), find voltage (in V) for I = {current} A and R = {resistance} ohms.",
                answer=str(voltage),
                aliases=(f"{voltage} v", f"{voltage}v", f"{voltage} volts"),
                hint_1="Multiply current in amperes by resistance in ohms.",
                hint_2=f"Compute {current} * {resistance}.",
                explanation=f"V = I * R = {current} A * {resistance} ohm = {voltage} V.",
                procedural=True,
            )
        m = gen.choice((2, 4, 6, 8)) * max(1, tier // 2)
        v = gen.randint(2, 2 + tier)
        ke = (m * v * v) // 2
        return Question(
            qid=f"proc_phy_ke_{tier}_{seq}_{tag}",
            domain="physics",
            tier=tier,
            prompt=f"Calculate kinetic energy (in J) for mass {m} kg moving at {v} m/s.",
            answer=str(ke),
            aliases=(f"{ke} j", f"{ke}j", f"{ke} joules"),
            hint_1="Use KE = 0.5 * m * v^2.",
            hint_2=f"First square velocity ({v}^2 = {v * v}), then multiply by {m // 2}.",
            explanation=f"KE = 0.5 * {m} * {v}^2 = {ke} J.",
            procedural=True,
        )

    if domain == "history":
        anchors = [
            ("Magna Carta", 1215),
            ("Declaration of Independence", 1776),
            ("Apollo 11 Moon landing", 1969),
            ("fall of the Berlin Wall", 1989),
            ("Battle of Hastings", 1066),
            ("Wright brothers' first flight", 1903),
            ("Peace of Westphalia", 1648),
            ("Treaty of Verdun", 843),
            ("Code of Justinian", 529),
            ("transcontinental railroad completion", 1869),
        ]
        ev_a, yr_a = gen.choice(anchors)
        ev_b, yr_b = gen.choice([x for x in anchors if x[0] != ev_a])
        diff = abs(yr_a - yr_b)
        return Question(
            qid=f"proc_his_span_{tier}_{seq}_{tag}",
            domain="history",
            tier=tier,
            prompt=f"How many years separated the {ev_a} and the {ev_b}?",
            answer=str(diff),
            aliases=(f"{diff} years",),
            hint_1=f"One of these events occurred in {min(yr_a, yr_b)}.",
            hint_2=f"The other event occurred in {max(yr_a, yr_b)}; subtract them.",
            explanation=f"{ev_a} ({yr_a}) and {ev_b} ({yr_b}) are separated by |{yr_a} - {yr_b}| = {diff} years.",
            procedural=True,
        )

    if domain == "math_logic":
        kind = gen.randrange(2)
        if kind == 0:
            a = gen.randint(2, 6 + tier)
            b = gen.randint(1, 5 + tier)
            c = gen.randint(1, 4 + tier)
            d = gen.randint(2, 6 + tier)
            det = a * d - b * c
            return Question(
                qid=f"proc_mth_det_{tier}_{seq}_{tag}",
                domain="math_logic",
                tier=tier,
                prompt=f"Compute the determinant of the 2x2 matrix [[{a}, {b}], [{c}, {d}]].",
                answer=str(det),
                aliases=(),
                hint_1="Use det = ad - bc.",
                hint_2=f"Compute ({a} * {d}) - ({b} * {c}).",
                explanation=f"det = ({a})({d}) - ({b})({c}) = {a * d} - {b * c} = {det}.",
                procedural=True,
            )
        base = gen.randint(2, 3)
        exp = gen.randint(3, 4 + tier)
        val = base ** exp
        return Question(
            qid=f"proc_mth_log_{tier}_{seq}_{tag}",
            domain="math_logic",
            tier=tier,
            prompt=f"Evaluate log base {base} of {val}.",
            answer=str(exp),
            aliases=(),
            hint_1=f"Ask: {base} raised to what integer power equals {val}?",
            hint_2=f"Try multiplying {base} by itself repeatedly.",
            explanation=f"Since {base}^{exp} = {val}, log_{base}({val}) = {exp}.",
            procedural=True,
        )

    if domain == "cryptography":
        kind = gen.randrange(2)
        if kind == 0:
            bits = gen.choice((32, 48, 64, 96, 128, 160, 256, 384, 512))
            half = bits // 2
            return Question(
                qid=f"proc_cry_bday_{tier}_{seq}_{tag}",
                domain="cryptography",
                tier=tier,
                prompt=f"What is the approximate birthday-bound collision security (in bits) of a {bits}-bit cryptographic hash?",
                answer=str(half),
                aliases=(f"{half} bits",),
                hint_1="Collision resistance is roughly half the digest bit length.",
                hint_2=f"Divide {bits} by 2.",
                explanation=f"By the birthday paradox, a {bits}-bit hash provides ~{half} bits of collision resistance.",
                procedural=True,
            )
        shift = gen.randint(1, 25)
        letter_idx = gen.randint(0, 25)
        plain = chr(ord("A") + letter_idx)
        cipher = chr(ord("A") + ((letter_idx + shift) % 26))
        return Question(
            qid=f"proc_cry_csr_{tier}_{seq}_{tag}",
            domain="cryptography",
            tier=tier,
            prompt=f"Using a Caesar cipher with shift +{shift} (A=0..Z=25), what uppercase letter does '{plain}' become?",
            answer=cipher,
            aliases=(cipher.lower(),),
            hint_1=f"'{plain}' has index {letter_idx}. Add {shift} and take mod 26.",
            hint_2=f"({letter_idx} + {shift}) mod 26 = {(letter_idx + shift) % 26}.",
            explanation=f"Shifting '{plain}' ({letter_idx}) by +{shift} mod 26 yields index {(letter_idx + shift) % 26} = '{cipher}'.",
            procedural=True,
        )

    if domain == "astronomy":
        a_au = gen.choice((1, 4, 9, 16, 25, 36, 49, 64, 81, 100))
        p_yr = int(round(a_au ** 1.5))
        return Question(
            qid=f"proc_ast_kep_{tier}_{seq}_{tag}",
            domain="astronomy",
            tier=tier,
            prompt=f"By Kepler's Third Law (P^2 = a^3), what is the orbital period (in Earth years) of a planet at a = {a_au} AU?",
            answer=str(p_yr),
            aliases=(f"{p_yr} years", f"{p_yr} yr"),
            hint_1=f"Compute a^3 = {a_au}^3 = {a_au ** 3}, then take the square root.",
            hint_2=f"Find P such that P^2 = {a_au ** 3}.",
            explanation=f"P = sqrt({a_au}^3) = sqrt({a_au ** 3}) = {p_yr} Earth years.",
            procedural=True,
        )

    if domain == "chemistry":
        elements = [
            ("Hydrogen", 1), ("Helium", 2), ("Carbon", 6), ("Nitrogen", 7),
            ("Oxygen", 8), ("Neon", 10), ("Sodium", 11), ("Silicon", 14),
            ("Sulfur", 16), ("Argon", 18), ("Iron", 26), ("Copper", 29),
        ]
        name, z = gen.choice(elements)
        mass_num = z * 2 + gen.choice((0, 1, 2))
        neutrons = mass_num - z
        return Question(
            qid=f"proc_chm_neu_{tier}_{seq}_{tag}",
            domain="chemistry",
            tier=tier,
            prompt=f"{name} has atomic number {z}. How many neutrons are in an isotope with mass number A = {mass_num}?",
            answer=str(neutrons),
            aliases=(),
            hint_1="Neutrons = mass number (A) minus atomic number (Z).",
            hint_2=f"Compute {mass_num} - {z}.",
            explanation=f"N = A - Z = {mass_num} - {z} = {neutrons} neutrons.",
            procedural=True,
        )

    if domain == "biology":
        diploid = gen.choice((8, 12, 16, 24, 32, 38, 46, 48, 64))
        haploid = diploid // 2
        return Question(
            qid=f"proc_bio_hap_{tier}_{seq}_{tag}",
            domain="biology",
            tier=tier,
            prompt=f"If an organism's diploid somatic cells have 2n = {diploid} chromosomes, how many chromosomes are in a haploid gamete (n)?",
            answer=str(haploid),
            aliases=(),
            hint_1="Meiosis halves the chromosome count from 2n to n.",
            hint_2=f"Divide {diploid} by 2.",
            explanation=f"Haploid gametes carry n = {diploid} / 2 = {haploid} chromosomes.",
            procedural=True,
        )

    if domain == "economics":
        nominal = gen.randint(4, 9 + tier)
        inflation = gen.randint(1, min(6, nominal - 1))
        real = nominal - inflation
        return Question(
            qid=f"proc_eco_fish_{tier}_{seq}_{tag}",
            domain="economics",
            tier=tier,
            prompt=f"Using the Fisher approximation, if the nominal interest rate is {nominal}% and inflation is {inflation}%, what is the approximate real rate (in %)?",
            answer=str(real),
            aliases=(f"{real}%", f"{real} percent"),
            hint_1="Subtract the inflation rate from the nominal rate.",
            hint_2=f"Compute {nominal} - {inflation}.",
            explanation=f"Real interest rate ≈ nominal - inflation = {nominal}% - {inflation}% = {real}%.",
            procedural=True,
        )

    if domain == "philosophy":
        pairs = [
            ("Socrates", "questioning beliefs via elenchus (the Socratic method)"),
            ("Plato", "writing The Republic and the Allegory of the Cave"),
            ("Aristotle", "formalizing the three-part deductive syllogism"),
            ("Descartes", "proclaiming 'Cogito, ergo sum'"),
            ("Kant", "formulating the categorical imperative"),
            ("William of Ockham", "championing parsimony (Occam's razor)"),
        ]
        thinker, idea = gen.choice(pairs)
        return Question(
            qid=f"proc_phl_thk_{tier}_{seq}_{tag}",
            domain="philosophy",
            tier=tier,
            prompt=f"Which philosopher is most closely associated with {idea}?",
            answer=thinker,
            aliases=(thinker.lower(),),
            hint_1=f"Their name starts with '{thinker[0]}'.",
            hint_2=f"Think of foundational ethics, logic, or epistemology figures ({len(thinker)} characters).",
            explanation=f"{thinker} is famously associated with {idea}.",
            procedural=True,
        )

    if domain == "engineering":
        f_max = gen.randint(5, 25 * tier) * 10
        nyquist = 2 * f_max
        return Question(
            qid=f"proc_eng_nyq_{tier}_{seq}_{tag}",
            domain="engineering",
            tier=tier,
            prompt=f"By the Nyquist-Shannon theorem, what minimum sampling rate (in Hz) avoids aliasing for a signal band-limited to {f_max} Hz?",
            answer=str(nyquist),
            aliases=(f"{nyquist} hz", f"{nyquist}hz"),
            hint_1="The Nyquist rate is twice the highest frequency component.",
            hint_2=f"Compute 2 * {f_max}.",
            explanation=f"Fs_min = 2 * f_max = 2 * {f_max} = {nyquist} Hz.",
            procedural=True,
        )

    # scripture procedural canon order/count
    pairs = [
        ("Genesis", 1, "Pentateuch"),
        ("Exodus", 2, "Pentateuch"),
        ("Leviticus", 3, "Pentateuch"),
        ("Psalms", 19, "Poetry & Wisdom"),
        ("Proverbs", 20, "Poetry & Wisdom"),
        ("Isaiah", 23, "Major Prophets"),
        ("Daniel", 27, "Major Prophets"),
        ("Matthew", 40, "Gospels"),
        ("Mark", 41, "Gospels"),
        ("Luke", 42, "Gospels"),
        ("John", 43, "Gospels"),
        ("Acts", 44, "History"),
        ("Romans", 45, "Epistles"),
    ]
    book, pos, section = gen.choice(pairs)
    return Question(
        qid=f"proc_scr_ord_{tier}_{seq}_{tag}",
        domain="scripture",
        tier=tier,
        prompt=f"In standard Protestant canon order (1–66), what book number is {book}?",
        answer=str(pos),
        aliases=(f"#{pos}", f"book {pos}"),
        hint_1=f"{book} belongs to the {section} section.",
        hint_2=f"It is near book number {max(1, pos - 2)} to {min(66, pos + 2)}.",
        explanation=f"{book} is book #{pos} of 66 in the standard Protestant Bible canon ({section}).",
        procedural=True,
    )


def _cert_signing_key(custom_key: str | None = None) -> bytes:
    raw = (custom_key or LOCAL_EDITION_SIGNING_LABEL).encode("utf-8")
    return hashlib.sha256(raw).digest()


def issue_lifetime_certificate(
    player_name: str,
    points: int,
    solves: int,
    domain_scores: dict[str, int] | None = None,
    issued_at: str | None = None,
    signing_key: str | None = None,
) -> dict[str, Any]:
    """Generate a deterministically signed local JSON Lifetime License Certificate."""
    clean_name = (player_name or "Sovereign Learner").strip()[:64] or "Sovereign Learner"
    ts = issued_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    payload = {
        "schema": CERTIFICATE_SCHEMA,
        "product": "LOGOS Gauntlet — Learn to Earn Lifetime Edition",
        "edition": "Local O Zone Core Edition (Earned at 144,000 Correct Answers)",
        "player_name": clean_name,
        "points": int(points),
        "solves": int(solves),
        "required_solves": LICENSE_UNLOCK_SOLVES,
        "domain_scores": dict(domain_scores or {d: 0 for d in DOMAINS}),
        "issued_at": ts,
        "scope_note": (
            "Honest local proof of completion unlocking local access to the "
            "LOGOS Gauntlet Core edition after 144,000 correct answers. Separate "
            "paid products remain available for instant unlock on Gumroad at "
            "https://dylvelops.gumroad.com/."
        ),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    payload_sha256 = hashlib.sha256(canonical).hexdigest()
    key = _cert_signing_key(signing_key)
    sig = hmac.new(key, canonical, hashlib.blake2b).hexdigest()
    return {
        "payload": payload,
        "payload_sha256": payload_sha256,
        "signature_hmac_blake2b": sig,
        "alg": "SHA256+HMAC-BLAKE2b",
    }


def verify_lifetime_certificate(cert: dict[str, Any], signing_key: str | None = None) -> dict[str, Any]:
    """Verify integrity and deterministic signature of a local certificate."""
    if not isinstance(cert, dict) or "payload" not in cert:
        return {"valid": False, "error": "missing_payload"}
    payload = cert["payload"]
    if not isinstance(payload, dict) or payload.get("schema") != CERTIFICATE_SCHEMA:
        return {"valid": False, "error": "invalid_schema"}
    if int(payload.get("solves", 0)) < LICENSE_UNLOCK_SOLVES:
        return {"valid": False, "error": "below_144000_solves"}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    expected_sha = hashlib.sha256(canonical).hexdigest()
    key = _cert_signing_key(signing_key)
    expected_sig = hmac.new(key, canonical, hashlib.blake2b).hexdigest()
    sha_ok = hmac.compare_digest(str(cert.get("payload_sha256", "")), expected_sha)
    sig_ok = hmac.compare_digest(str(cert.get("signature_hmac_blake2b", "")), expected_sig)
    if not (sha_ok and sig_ok):
        return {"valid": False, "error": "signature_mismatch"}
    return {
        "valid": True,
        "schema": CERTIFICATE_SCHEMA,
        "player_name": payload.get("player_name"),
        "points": int(payload.get("points", 0)),
        "payload_sha256": expected_sha,
    }


class GauntletEngine:
    """Stateful 12-domain adaptive learning engine with cryptographic RNG & arcade state."""

    def __init__(
        self,
        seed: str = "logos-gauntlet-ozone-v1",
        clock=None,
        arcade_state_path: str | pathlib.Path | None = None,
    ) -> None:
        self.seed = seed
        self._clock = clock or time.time
        self._rng = secrets.SystemRandom()
        self.arcade_state_path: pathlib.Path | None = (
            pathlib.Path(arcade_state_path) if arcade_state_path else None
        )
        self.points: int = 0
        self.solves: int = 0
        self.attempts_total: int = 0
        self.streak: int = 0
        self.best_streak: int = 0
        self.seq: int = 0
        self.domain_scores: dict[str, int] = {d: 0 for d in DOMAINS}
        self.domain_tiers: dict[str, int] = {d: 1 for d in DOMAINS}
        self.domain_solves: dict[str, int] = {d: 0 for d in DOMAINS}
        self.unlocked_gates: list[int] = []
        self.seen_base_qids: set[str] = set()
        self.recent_ids: collections.deque[str] = collections.deque(maxlen=RECENT_IDS_CAP)
        self.recent_fingerprints: collections.deque[str] = collections.deque(maxlen=RECENT_FINGERPRINTS_CAP)
        self.last_mixed_domain: str | None = None
        self.active_questions: dict[str, Question] = {}
        self.attempt_counts: dict[str, int] = {}
        self.current_qid: str | None = None
        self.boost_answers_purchased: int = 0
        self.boost_redemptions: int = 0
        self.bonus_passes: int = 0
        self.bonus_passes_purchased: int = 0
        self.hints_remaining: int = INITIAL_HINTS
        self.hints_used: int = 0
        self.hints_earned: int = 0
        self.questions_answered: int = 0
        self.current_question_hint_revealed: bool = False
        self.current_question_hint_text: str = ""
        self.redeemed_codes: set[str] = set()
        self.lock_until: float = 0.0
        self.lock_count: int = 0
        # Twin-Gun Cyber Defense persistent arcade state
        self.arcade_high_score: int = 0
        self.arcade_top_scores: list[dict[str, Any]] = []
        self.passes_earned_from_arcade: int = 0
        self._load_arcade_state()

    def _load_arcade_state(self) -> None:
        if not self.arcade_state_path or not self.arcade_state_path.exists():
            return
        try:
            data = json.loads(self.arcade_state_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self.arcade_high_score = max(0, int(data.get("arcade_high_score", 0)))
                self.passes_earned_from_arcade = max(0, int(data.get("passes_earned_from_arcade", 0)))
                raw_top = data.get("arcade_top_scores", [])
                if isinstance(raw_top, list):
                    cleaned = [e for e in raw_top if isinstance(e, dict) and "score" in e]
                    cleaned.sort(key=lambda x: (-int(x.get("score", 0)), str(x.get("ts", ""))))
                    self.arcade_top_scores = cleaned[:ARCADE_TOP_CAP]
        except Exception:
            pass

    def _save_arcade_state(self) -> None:
        if not self.arcade_state_path:
            return
        try:
            self.arcade_state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "arcade_high_score": self.arcade_high_score,
                "passes_earned_from_arcade": self.passes_earned_from_arcade,
                "arcade_top_scores": self.arcade_top_scores[:ARCADE_TOP_CAP],
            }
            self.arcade_state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def arcade_highscores(self) -> dict[str, Any]:
        return {
            "ok": True,
            "arcade_high_score": self.arcade_high_score,
            "arcade_top_scores": list(self.arcade_top_scores[:ARCADE_TOP_CAP]),
            "passes_earned_from_arcade": self.passes_earned_from_arcade,
            "bonus_passes": self.bonus_passes,
        }

    def record_arcade_score(
        self,
        score: int,
        wave: int = 1,
        bosses_defeated: int = 0,
        player: str = "Pilot",
    ) -> dict[str, Any]:
        """Record a Twin-Gun Cyber Defense run and apply the silent benchmark rule.

        Works even while Gauntlet is 6-hour locked so players can always play
        the embedded Game Lab to earn a free pass.
        """
        try:
            final_score = max(0, int(score))
        except (TypeError, ValueError):
            return {"ok": False, "error": "invalid_score"}
        safe_wave = max(1, min(999, int(wave)))
        safe_bosses = max(0, min(999, int(bosses_defeated)))
        clean_player = re.sub(r"[^A-Za-z0-9 _\-]", "", str(player or "Pilot")).strip()[:24] or "Pilot"
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self._now()))

        prev_high = int(self.arcade_high_score)
        free_pass_awarded = False
        if final_score > prev_high:
            self.arcade_high_score = final_score
            self.bonus_passes += 1
            self.passes_earned_from_arcade += 1
            free_pass_awarded = True

        entry = {
            "score": final_score,
            "wave": safe_wave,
            "bosses_defeated": safe_bosses,
            "player": clean_player,
            "ts": ts,
        }
        self.arcade_top_scores.append(entry)
        self.arcade_top_scores.sort(key=lambda x: (-int(x.get("score", 0)), str(x.get("ts", ""))))
        self.arcade_top_scores = self.arcade_top_scores[:ARCADE_TOP_CAP]
        self._save_arcade_state()

        out: dict[str, Any] = {
            "ok": True,
            "score": final_score,
            "wave": safe_wave,
            "bosses_defeated": safe_bosses,
            "free_pass_awarded": free_pass_awarded,
            "message": "You won a Free Pass!" if free_pass_awarded else "Run recorded.",
            "arcade_high_score": self.arcade_high_score,
            "arcade_top_scores": list(self.arcade_top_scores),
            "passes_earned_from_arcade": self.passes_earned_from_arcade,
            "bonus_passes": self.bonus_passes,
            "status": self.status(),
        }
        return out

    def _now(self) -> float:
        return float(self._clock())

    def _sync_lock(self) -> None:
        if self.lock_until > 0.0 and self._now() >= self.lock_until:
            self.lock_until = 0.0

    def is_locked(self) -> bool:
        self._sync_lock()
        return self.lock_until > 0.0 and self._now() < self.lock_until

    def lock_remaining_seconds(self) -> int:
        self._sync_lock()
        if self.lock_until <= 0.0:
            return 0
        return max(0, int(round(self.lock_until - self._now())))

    def reset_state(self) -> None:
        """Reset/zeroize all session progress including any active 6-hour app lock."""
        self.__init__(
            seed=self.seed,
            clock=self._clock,
            arcade_state_path=self.arcade_state_path,
        )

    def _compute_tier(self, domain: str) -> int:
        s = self.domain_solves.get(domain, 0)
        return max(1, min(5, 1 + (s // 2)))

    def unlocked_gate_details(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for g in ACHIEVEMENT_GATES:
            val = self.solves if g.get("metric") == "solves" else self.points
            if val >= g["points"]:
                out.append(g)
        return out

    def license_progress(self) -> dict[str, Any]:
        remaining = max(0, LICENSE_UNLOCK_SOLVES - self.solves)
        pct = round(min(100.0, (self.solves / LICENSE_UNLOCK_SOLVES) * 100.0), 4)
        return {
            "target_solves": LICENSE_UNLOCK_SOLVES,
            "current_solves": self.solves,
            "remaining_solves": remaining,
            "progress_pct": pct,
            "unlocked": self.solves >= LICENSE_UNLOCK_SOLVES,
        }

    def next_gate_info(self) -> dict[str, Any]:
        for g in ACHIEVEMENT_GATES:
            metric = g.get("metric", "points")
            cur = self.solves if metric == "solves" else self.points
            if cur < g["points"]:
                pct = round(min(100.0, (cur / g["points"]) * 100.0), 4) if metric == "solves" else round(min(100.0, float(cur % 100)), 1)
                return {
                    "target_points": g["points"],
                    "metric": metric,
                    "remaining": g["points"] - cur,
                    "title": g["title"],
                    "progress_pct": pct,
                }
        return {
            "target_points": LICENSE_UNLOCK_SOLVES,
            "metric": "solves",
            "remaining": 0,
            "title": "All Achievement Gates & Lifetime License Unlocked (144,000 Correct Answers)",
            "progress_pct": 100.0,
        }

    def next_hint_in(self) -> int:
        return QUESTIONS_PER_HINT - (self.questions_answered % QUESTIONS_PER_HINT)

    def _record_question_completed(self) -> bool:
        self.questions_answered += 1
        if self.questions_answered > 0 and self.questions_answered % QUESTIONS_PER_HINT == 0:
            if self.hints_remaining < MAX_HINTS:
                self.hints_remaining += 1
                self.hints_earned += 1
                return True
        return False

    def use_hint(self) -> dict[str, Any]:
        """Spend 1 hint for the active question (no double-charge, blocked when locked)."""
        self._sync_lock()
        if self.is_locked():
            return {
                "ok": False,
                "error": "app_locked",
                "locked": True,
                "lock_remaining_seconds": self.lock_remaining_seconds(),
                "status": self.status(),
            }
        qid = self.current_qid
        q = self.active_questions.get(qid) if qid else None
        if q is None:
            return {"ok": False, "error": "no_active_question", "status": self.status()}
        if self.current_question_hint_revealed:
            return {
                "ok": True,
                "hint": self.current_question_hint_text or q.hint_1,
                "hints_remaining": self.hints_remaining,
                "max_hints": MAX_HINTS,
                "next_hint_in": self.next_hint_in(),
                "already_revealed": True,
                "status": self.status(),
            }
        if self.hints_remaining <= 0:
            return {
                "ok": False,
                "error": "no_hints_remaining",
                "hints_remaining": 0,
                "max_hints": MAX_HINTS,
                "next_hint_in": self.next_hint_in(),
                "status": self.status(),
            }
        self.hints_remaining -= 1
        self.hints_used += 1
        self.current_question_hint_revealed = True
        self.current_question_hint_text = q.hint_1
        return {
            "ok": True,
            "hint": q.hint_1,
            "hints_remaining": self.hints_remaining,
            "max_hints": MAX_HINTS,
            "next_hint_in": self.next_hint_in(),
            "already_revealed": False,
            "status": self.status(),
        }

    def status(self) -> dict[str, Any]:
        self._sync_lock()
        return {
            "ok": True,
            "title": "LOGOS Gauntlet — Learn to Earn Lifetime Edition",
            "domains": list(DOMAINS),
            "domain_labels": dict(DOMAIN_LABELS),
            "rng": "secrets.SystemRandom",
            "recent_ids_count": len(self.recent_ids),
            "recent_ids_cap": RECENT_IDS_CAP,
            "recent_fingerprints_count": len(self.recent_fingerprints),
            "recent_fingerprints_cap": RECENT_FINGERPRINTS_CAP,
            "points": self.points,
            "solves": self.solves,
            "attempts_total": self.attempts_total,
            "streak": self.streak,
            "best_streak": self.best_streak,
            "hints_remaining": self.hints_remaining,
            "max_hints": MAX_HINTS,
            "hints_used": self.hints_used,
            "hints_earned": self.hints_earned,
            "questions_answered": self.questions_answered,
            "next_hint_in": self.next_hint_in(),
            "current_question_hint_revealed": self.current_question_hint_revealed,
            "locked": self.is_locked(),
            "lock_until": self.lock_until,
            "lock_remaining_seconds": self.lock_remaining_seconds(),
            "lock_count": self.lock_count,
            "app_lock_seconds": APP_LOCK_SECONDS,
            "domain_scores": dict(self.domain_scores),
            "domain_tiers": dict(self.domain_tiers),
            "domain_solves": dict(self.domain_solves),
            "unlocked_gates": list(self.unlocked_gates),
            "unlocked_features": self.unlocked_gate_details(),
            "all_gates": ACHIEVEMENT_GATES,
            "next_gate": self.next_gate_info(),
            "license_unlock_solves": LICENSE_UNLOCK_SOLVES,
            "license_progress": self.license_progress(),
            "sovereignty_guarantees": SOVEREIGNTY_GUARANTEES,
            "commercial_disclosures": COMMERCIAL_DISCLOSURES,
            "boost_pack": ANSWER_BOOST_PACK,
            "boost_answers_purchased": self.boost_answers_purchased,
            "boost_redemptions": self.boost_redemptions,
            "passes_pack": PASSES_PACK,
            "bonus_passes": self.bonus_passes,
            "bonus_passes_purchased": self.bonus_passes_purchased,
            "arcade_high_score": self.arcade_high_score,
            "arcade_top_scores": list(self.arcade_top_scores[:ARCADE_TOP_CAP]),
            "passes_earned_from_arcade": self.passes_earned_from_arcade,
            "gumroad_offers": GUMROAD_OFFERS,
            "storefront_url": STOREFRONT_URL,
            "certificate_ready": self.solves >= LICENSE_UNLOCK_SOLVES,
        }

    def _pick_domain(self, domain: str | None) -> str:
        d = (domain or "").strip().lower()
        if d in DOMAINS:
            return d
        pool = [x for x in DOMAINS if x != self.last_mixed_domain]
        chosen = self._rng.choice(pool if pool else list(DOMAINS))
        self.last_mixed_domain = chosen
        return chosen

    def next_question(self, domain: str | None = None) -> Question:
        self.seq += 1
        chosen_domain = self._pick_domain(domain)
        tier = self.domain_tiers.get(chosen_domain, 1)

        recent_id_set = set(self.recent_ids)
        recent_fp_set = set(self.recent_fingerprints)

        # Prefer unseen curated base questions near current tier, avoiding rolling windows
        curated = [
            item for item in BASE_BANK
            if item.domain == chosen_domain
            and item.qid not in self.seen_base_qids
            and item.qid not in recent_id_set
            and item.fingerprint() not in recent_fp_set
        ]
        q: Question | None = None
        if curated:
            near_tier = [item for item in curated if abs(item.tier - tier) <= 1]
            pool = near_tier if near_tier else curated
            q = self._rng.choice(pool)
            self.seen_base_qids.add(q.qid)
        else:
            # Generate procedural question, retrying to honor anti-repeat fingerprint window
            for attempt in range(12):
                cand = generate_procedural_question(chosen_domain, tier, self.seq + attempt, rng=self._rng)
                if cand.qid not in recent_id_set and cand.fingerprint() not in recent_fp_set:
                    q = cand
                    break
            if q is None:
                q = generate_procedural_question(chosen_domain, tier, self.seq, rng=self._rng)

        self.recent_ids.append(q.qid)
        self.recent_fingerprints.append(q.fingerprint())
        self.active_questions[q.qid] = q
        self.attempt_counts[q.qid] = 0
        self.current_qid = q.qid
        self.current_question_hint_revealed = False
        self.current_question_hint_text = ""
        return q

    def _is_match(self, q: Question, user_answer: str) -> bool:
        got = _norm(user_answer)
        if not got:
            return False
        accepted = {_norm(q.answer)} | {_norm(a) for a in q.aliases}
        return got in accepted

    def _check_new_gates(self) -> list[dict[str, Any]]:
        newly: list[dict[str, Any]] = []
        for g in ACHIEVEMENT_GATES:
            target = int(g["points"])
            cur = self.solves if g.get("metric") == "solves" else self.points
            if cur >= target and target not in self.unlocked_gates:
                self.unlocked_gates.append(target)
                newly.append(g)
        self.unlocked_gates.sort()
        return newly

    def grant_bonus_points(self, amount: int) -> list[dict[str, Any]]:
        self.points += max(0, int(amount))
        return self._check_new_gates()

    def grant_preview_solves(self, amount: int) -> list[dict[str, Any]]:
        self.solves += max(0, int(amount))
        return self._check_new_gates()

    def redeem_boost_pack(
        self,
        confirm_sandbox: bool = False,
        code: str | None = None,
        quantity: int = 1,
    ) -> dict[str, Any]:
        clean_code = (code or "").strip().upper()
        if not confirm_sandbox and not clean_code:
            return {"ok": False, "error": "sandbox_confirmation_or_code_required"}
        if clean_code:
            if clean_code in self.redeemed_codes:
                return {"ok": False, "error": "code_already_redeemed"}
            self.redeemed_codes.add(clean_code)
            mode = "redemption_code"
        else:
            mode = "sandbox"

        qty = max(1, min(10, int(quantity)))
        added = int(ANSWER_BOOST_PACK["answers"]) * qty
        self.solves += added
        self.points += added
        self.boost_answers_purchased += added
        self.boost_redemptions += qty
        newly = self._check_new_gates()
        return {
            "ok": True,
            "mode": mode,
            "pack_id": ANSWER_BOOST_PACK["id"],
            "quantity": qty,
            "answers_added": added,
            "price_usd_equivalent": round(float(ANSWER_BOOST_PACK["price_usd"]) * qty, 2),
            "boost_answers_purchased": self.boost_answers_purchased,
            "newly_unlocked_gates": newly,
            "status": self.status(),
        }

    def redeem_passes_pack(
        self,
        confirm_sandbox: bool = False,
        code: str | None = None,
        quantity: int = 1,
    ) -> dict[str, Any]:
        clean_code = (code or "").strip().upper()
        if not confirm_sandbox and not clean_code:
            return {"ok": False, "error": "sandbox_confirmation_or_code_required"}
        if clean_code:
            if clean_code in self.redeemed_codes:
                return {"ok": False, "error": "code_already_redeemed"}
            self.redeemed_codes.add(clean_code)
            mode = "redemption_code"
        else:
            mode = "sandbox"

        qty = max(1, min(10, int(quantity)))
        added = int(PASSES_PACK["passes"]) * qty
        self.bonus_passes += added
        self.bonus_passes_purchased += added
        return {
            "ok": True,
            "mode": mode,
            "pack_id": PASSES_PACK["id"],
            "quantity": qty,
            "passes_added": added,
            "price_usd_equivalent": round(float(PASSES_PACK["price_usd"]) * qty, 2),
            "bonus_passes": self.bonus_passes,
            "bonus_passes_purchased": self.bonus_passes_purchased,
            "status": self.status(),
        }

    def use_bonus_pass(self) -> dict[str, Any]:
        self._sync_lock()
        if self.bonus_passes <= 0:
            return {"ok": False, "error": "no_bonus_passes", "status": self.status()}
        self.bonus_passes -= 1
        if self.lock_until > 0.0 and self._now() < self.lock_until:
            self.lock_until = 0.0
            return {
                "ok": True,
                "action": "unlocked_app",
                "bonus_passes": self.bonus_passes,
                "status": self.status(),
            }
        qid = self.current_qid
        if qid and self.attempt_counts.get(qid, 0) > 0:
            self.attempt_counts[qid] -= 1
        return {
            "ok": True,
            "action": "extra_pass_granted",
            "bonus_passes": self.bonus_passes,
            "status": self.status(),
        }

    def submit_answer(
        self,
        qid: str,
        user_answer: str,
        next_domain: str | None = None,
    ) -> dict[str, Any]:
        self._sync_lock()
        if self.is_locked():
            return {
                "ok": False,
                "error": "app_locked",
                "locked": True,
                "lock_until": self.lock_until,
                "lock_remaining_seconds": self.lock_remaining_seconds(),
                "lock_count": self.lock_count,
                "status": self.status(),
            }
        q = self.active_questions.get(qid)
        if q is None:
            return {"ok": False, "error": "question_not_found"}

        used = self.attempt_counts.get(qid, 0) + 1
        self.attempt_counts[qid] = used
        self.attempts_total += 1

        if self._is_match(q, user_answer):
            base_pts = 10 + (q.tier - 1) * 3
            mult = 1.0 if used == 1 else (0.75 if used == 2 else 0.5)
            earned = max(5, int(round(base_pts * mult)))
            self.points += earned
            self.solves += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            self.domain_scores[q.domain] = self.domain_scores.get(q.domain, 0) + earned
            self.domain_solves[q.domain] = self.domain_solves.get(q.domain, 0) + 1
            self.domain_tiers[q.domain] = self._compute_tier(q.domain)
            newly_unlocked = self._check_new_gates()
            hint_earned = self._record_question_completed()

            self.active_questions.pop(qid, None)
            self.attempt_counts.pop(qid, None)
            nxt = self.next_question(next_domain or None)
            return {
                "ok": True,
                "outcome": "correct",
                "attempts_used": used,
                "attempts_remaining": 0,
                "points_earned": earned,
                "revealed_answer": q.answer,
                "explanation": q.explanation,
                "hint_earned": hint_earned,
                "newly_unlocked_gates": newly_unlocked,
                "status": self.status(),
                "next_question": nxt.public_view(0),
            }

        if used < MAX_ATTEMPTS:
            return {
                "ok": True,
                "outcome": "retry",
                "attempts_used": used,
                "attempts_remaining": MAX_ATTEMPTS - used,
                "points_earned": 0,
                "status": self.status(),
            }

        self.streak = 0
        hint_earned = self._record_question_completed()
        self.active_questions.pop(qid, None)
        self.attempt_counts.pop(qid, None)
        self.lock_until = self._now() + APP_LOCK_SECONDS
        self.lock_count += 1
        nxt = self.next_question(next_domain or None)
        return {
            "ok": True,
            "outcome": "revealed",
            "attempts_used": used,
            "attempts_remaining": 0,
            "points_earned": 0,
            "revealed_answer": q.answer,
            "explanation": q.explanation,
            "hint_earned": hint_earned,
            "locked": True,
            "lock_until": self.lock_until,
            "lock_remaining_seconds": self.lock_remaining_seconds(),
            "lock_count": self.lock_count,
            "newly_unlocked_gates": [],
            "status": self.status(),
            "next_question": nxt.public_view(0),
        }

    def generate_certificate(self, player_name: str = "Sovereign Learner") -> dict[str, Any]:
        if self.solves < LICENSE_UNLOCK_SOLVES:
            return {
                "ok": False,
                "error": "license_144000_solves_not_reached",
                "solves": self.solves,
                "required_solves": LICENSE_UNLOCK_SOLVES,
            }
        cert = issue_lifetime_certificate(
            player_name=player_name,
            points=self.points,
            solves=self.solves,
            domain_scores=self.domain_scores,
        )
        return {"ok": True, "certificate": cert, "verification": verify_lifetime_certificate(cert)}


if __name__ == "__main__":
    eng = GauntletEngine()
    q0 = eng.next_question("coding")
    print(json.dumps({"sample_question": q0.public_view(), "status": eng.status()}, indent=2))
