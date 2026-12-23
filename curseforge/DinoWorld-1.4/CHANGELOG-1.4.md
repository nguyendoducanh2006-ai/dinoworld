# DinoWorld 1.4 — Changelog (Draft)

## Models & Visuals
- Rebuilt geometry and 256×256 textures for **78 species** (Batches 1–6), bringing all **130 DinoWorld models** up to standard while preserving iconic details (such as the alligator gar's spotted amber-orange fins and seamless sauropod necks).

## Keeper Gear, AI & Mounted Combat
- **Live DNA Syringe (`dna_syringe`)**: Extract `1× DNA` non-lethally from sedated wild adults or your own tamed adults (8 uses, 1-day cooldown per animal).
- **Dino Command Whistle (`dino_whistle`)**: Cycle 4 behavior modes (`Wander / Follow / Stay / Guard`, with real `GuardOwnerTargetGoal` defense AI), recall owned pets (`48` blocks, skipping `Stay`), or broadcast group orders (`32` blocks).
- **Veterinary Medkit (`dino_medkit`)** & **Awakening Stimulant (`dino_stimulant`)**: Restore 35% max HP (min 12 HP), cure Poison/Wither/Slowness, +10 Friendliness, or instantly wake sedated dinosaurs (+15 Thirst + Speed I).
- **Synthesized Ration Healing**: Feeding synthesized rations to owned pets now heals `12%` max HP (min 4 HP).
- **Upgraded Cryo-Pod**: Release aquatic dinosaurs directly onto/into water (`SOURCE_ONLY` raycast) and show gender (`♂/♀`) + growth `%` in tooltips. Added full Vietnamese translations for Cryo-Pod messages.
- **Mounted Attack (`G`) & Roar (`V`)**: Cone melee bite/slam (24t cooldown) and intimidation roar shockwave with Weakness II + knockback (80t cooldown), plus a compact bottom-left Mount Controls HUD.

## Lab Automation & Compatibility
- **Hopper & Pipe Support**: All DinoWorld lab machines (`feeder`, `dna_analyzer`, `archaeology_analyzer`, `egg_incubator`, `food_synthesizer`, `hybrid_splicing_chamber`) now implement `WorldlyContainer` and expose `ItemHandler` capabilities (insert from top/sides, extract outputs from bottom).
- **Optional Jade HUD Plugin**: Shows Tier, Gender, Growth/Stunted, Hunger/Thirst, Friendliness, Behavior Mode, Owner, and Sedation/Torpor when Jade is installed (zero hard dependency).

## Balance & Progression
- Adult wild dinosaur kill DNA drop rate reduced from **100% → 4%** (pairs with the new Live DNA Syringe).
- Fossil ore guaranteed bonus **`mutagen_dna`** reduced from **6–14 → 1 per ore**.
- **`fossilDnaChance`** (DNA Analyzer fossil-to-DNA yield) raised from **12.5% → 40%**.
- Machine failure rates lowered: `dnaFailure` & `archaeologyFailure` (**15% → 8%**), `incubationFailure` & `foodFailure` (**10% → 5%**), `coldIncubationFailure` (**18% → 10%**), `hybridFailure` (**20% → 12%**).
- Default **`growthDays`** lowered from **30 → 15 Minecraft days** (still configurable `1–180`).

> **Existing worlds**: Delete `config/dinoworld-server.toml` (or `serverconfig/dinoworld-server.toml`) to regenerate the new 1.4 default balance values.

## Verification
- Automated checks: **44/44 GameTests PASS** (NeoForge 1.21.1).
