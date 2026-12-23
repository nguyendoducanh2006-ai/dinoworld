# DinoWorld 1.4 — Changelog (Draft)

## Models & Visuals
- Rebuilt geometry and 256×256 textures for **78 species** (Batches 1–6), bringing all **130 DinoWorld models** up to standard while preserving iconic details (such as the alligator gar's spotted amber-orange fins and seamless sauropod necks).
- **Full 127-Species Skins Activated**: Females now display distinct `female` textures, sleeping/sedated dinosaurs close their eyes (`male_sleeping` / `female_sleeping`), and all 127 species can spawn or hatch with their unique **Rare Morph (`altMorphName`)** color variant (~6% base chance).

## Variants, Genetics & Collection Progression
- **Variant Stat Bonuses & Breeding Genetics**: Alpha (`+35% HP, +25% Atk, +10% Speed, +4 Armor`), Albino (`+15% HP, +10% Atk, +12% Speed` + rare morph), and Melanistic (`+20% HP, +15% Atk, +6 Armor` + rare morph) traits now inherit onto Brood Nest eggs/embryos (75% if both parents are variants, 40% if one, 4% mutation; rare morphs 80%/45%/6%) with genetic tooltips and Jade badges.
- **25/25 Advancement Rewards & 127/127 Dinopedia Tracker**: Every `prehistoric_journey` advancement now grants XP and themed supply rewards. Added a 4th page to the Field Scanner Expedition Log tracking `X / 127` discovered species, decoded lore, tamed species, and expanded discovery milestones (`5 / 15 / 35 / 70 / 100 / 127`).

## Daily Research, Villager & Early Exploration
- **Daily Research Contracts (`paleontologist_desk`)**: Each Minecraft day, the Paleontologist Desk requests 1 natural species DNA (1 free reroll/day on sneak-click) for Mutagen DNA, Emeralds, Map Fragments, and streak Cryo-Pods — with a **Live Sample Bonus** (`+2 Mutagen DNA + 1 Dino Medkit`) when extracted using the `dna_syringe`.
- **Paleontologist Villager & Wandering Trader**: Unemployed villagers now claim `paleontologist_desk` to become Paleontologists (5 trade tiers buying relics and selling fossils, darts, rations, keeper gear, Mutagen DNA, Cryo-Pods & DNA). Wandering Traders also offer rare DNA, map fragments, and stimulants.
- **Early-Game Vanilla Chest Loot**: Added prehistoric finds (`dinoworld:chests/vanilla_paleo_finds`) to Dungeons, Mineshafts, Desert Pyramids, Jungle Temples, and Igloos.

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
- Automated checks: **46/46 GameTests PASS** (NeoForge 1.21.1 & Fabric 1.21.1).
