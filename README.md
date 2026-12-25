<p align="center">
  <img src="src/main/resources/logo.png" alt="DinoWorld logo" width="150">
</p>

# DinoWorld 1.4 · Keeper & Visual Update

**A prehistoric wildlife mod for Minecraft Java Edition 1.21.1**

Your first dinosaur starts with a fossil, a chicken egg and a little luck. Build an automated lab to recover DNA, hatch animals in an incubator, care for your pack with Keeper tools and ride them into battle. When you are ready to meet them in the wild, search an End City for a Time Machine.

**109 wild species** · **18 lab hybrids** · **3 dimensions** · **3 bosses** · **English and Vietnamese**

[Install](#installation) · [What's new in 1.4](#whats-new-in-14) · [Hatch your first animal](#your-first-hatchling) · [Hybrids](#hybrid-recipes) · [Time travel](#time-travel) · [Build](#build-from-source)

| Dinosaur Era | Ice Age | Sculk Abyss |
| --- | --- | --- |
| ![Dinosaur Era landscape](docs/verification/1.2/portals/0_dinosaur_era.png) | ![Ice Age landscape](docs/verification/1.2/portals/2_ice_age_era.png) | ![Sculk Abyss entrance](docs/verification/1.2/portals/4_deep_dark_realm.png) |

## What's new in 1.4

- **78/78 Model Overhauls & Full 127-Species Skins**: Major geometry and 256×256 texture upgrades across 78 species (bringing all 130 models up to standard), preserving iconic markings like the alligator gar's spotted amber fins. All 127 species now actively use **all 7 textures** — distinct `female` coloration, closed-eye `male_sleeping` / `female_sleeping` textures when asleep or sedated, and a unique **Rare Morph (`altMorphName`)** variant (~6% natural/hatch chance).
- **Variant Genetics & 127/127 Collection Tracker**:
  - **Boosted Variant Stats** — **Alpha** (`+35% HP, +25% Atk, +10% Speed, +4 Armor, +0.22 Scale`), **Albino** (`+15% HP, +10% Atk, +12% Speed`, auto-enables rare morph) and **Melanistic** (`+20% HP, +15% Atk, +6 Armor`, auto-enables rare morph).
  - **Brood Nest Inheritance** — variant traits inherit onto laid eggs/embryos (`75%` when both parents are variants, `40%` for one, `4%` mutation; rare morphs `80% / 45% / 6%`), shown in egg tooltips and Jade badges.
  - **25/25 Advancement Rewards & 127/127 Progress Log** — every `prehistoric_journey` advancement now grants XP and themed supply rewards (8 loot tables). Added **Page 4** to the Field Scanner Expedition Log tracking `X / 127` discovered species, decoded lore and tamed species, with milestones expanded to **`5 / 15 / 35 / 70 / 100 / 127`**.
- **Daily Research, Paleontologist Villager & Early Loot**:
  - **Daily Research Contracts (`paleontologist_desk`)** — complete one natural species DNA request per Minecraft day (1 free reroll/day via `Shift + Right-click`) for Mutagen DNA, Emeralds, Map Fragments and Cryo-Pods every 3-day streak, plus a **Live Sample Bonus** (`+2 Mutagen DNA + 1 Dino Medkit`) when extracted with `dna_syringe`.
  - **Paleontologist Villager & Wandering Trader** — unemployed villagers claim `paleontologist_desk` to become Paleontologists (custom profession texture, 5 trade tiers buying relics and selling fossils, darts, rations, keeper gear, Mutagen DNA, Cryo-Pods & DNA). Wandering Traders also offer rare DNA, map fragments and stimulants.
  - **Early-Game Vanilla Chest Loot** — prehistoric finds (`dinoworld:chests/vanilla_paleo_finds`) now generate inside Dungeons, Mineshafts, Desert Pyramids, Jungle Temples and Igloos.
- **Keeper Gear & Pack Commands**:
  - **Live DNA Syringe (`dna_syringe`)** — sample `1× DNA` non-lethally from sedated wild adults or your own tamed adults (8 uses, 1-day cooldown per animal).
  - **Dino Command Whistle (`dino_whistle`)** — cycle 4 modes (`Wander / Follow / Stay / Guard`, with real owner-defense combat AI), recall nearby pets (`48` blocks), or broadcast group orders (`32` blocks).
  - **Veterinary Medkit (`dino_medkit`)** & **Awakening Stimulant (`dino_stimulant`)** — heal 35% max HP (min 12), cure Poison/Wither/Slowness, +10 Friendliness, or wake sedated pets immediately.
  - **Upgraded Cryo-Pod** — release aquatic creatures directly onto/into water and inspect gender (`♂/♀`) and growth `%` in the tooltip.
- **Mounted Combat (`G` / `V`)**: Press **G** for species melee attacks and **V** for an intimidating roar shockwave (Weakness II + knockback), with a compact bottom-left Mount Controls HUD.
- **Automation & Optional Jade HUD**: Full Hopper & modded pipe support (`WorldlyContainer` + `ItemHandler`) on all lab machines, plus an optional **Jade** HUD plugin.
- **Progression Rebalance**: Adult kill DNA drops tuned to **4%**; fossil ore bonus Mutagen tuned to **1 per ore** (was 6–14); DNA Analyzer fossil-to-DNA yield boosted from **12.5% → 40%**; machine failure rates lowered across all machines (**DNA/Arch 8%**, **Warm/Food 5%**, **Cold 10%**, **Hybrid 12%**); default **`growthDays` lowered from 30 → 15 days** (configurable 1–180). Synthesized rations now heal **12% max HP** (min 4 HP) for owned pets.

> Updating an existing world? Delete `config/dinoworld-server.toml` (or `serverconfig/dinoworld-server.toml`) so DinoWorld generates the new 1.4 default rates (`growthDays = 15`, `fossilDnaChance = 0.40`, lowered failure chances).

## Wildlife Update 1.3

A juvenile Triceratops follows the adults in its herd. If it comes under attack, nearby adults can turn to defend it. Velociraptors and dire wolves can recruit up to three nearby packmates to flank prey and share a kill. Watch for territorial displays as you explore. A warning gives you three seconds to retreat.

| Herd behavior | Territorial display |
| --- | --- |
| ![Herd in the Wildlife Update](docs/verification/1.3/herd.png) | ![Territorial animal in the Wildlife Update](docs/verification/1.3/territory.png) |

Build a [Brood Nest](#breeding-in-a-reserve) to raise a second generation in captivity. If you are returning from 1.2 or 1.2.1, back up your world before loading it in 1.3. Choose **Create Backup and Load** when NeoForge prompts you.

## Installation

| Component | Tested version |
| --- | --- |
| Minecraft Java Edition | 1.21.1 |
| Java | 21 |
| NeoForge | 21.1.267 |
| GeckoLib for NeoForge | 4.9.3 |

> Looking for **Fabric 1.21.1**? Switch to the [`fabric-1.21.1`](https://github.com/nguyendoducanh2006-ai/dinoworld/tree/fabric-1.21.1) branch (`Fabric Loader 0.16.10+`, `Fabric API`, `GeckoLib for Fabric`).

1. Launch Minecraft with the NeoForge profile once, then close the game.
2. Put the DinoWorld and GeckoLib JARs in that profile's `mods/` folder. Keep only one version of each. If you downloaded the source ZIP, [build the JAR](#build-from-source) first.
3. Launch the profile and look for **DinoWorld** in the Mods menu. For multiplayer, use matching versions on the server and every client.

Explore newly generated chunks to find fossil ores and ruins in an existing world.

### Optional recipe browser & HUD

Install **JEI 19.76.1.484** and **Mezz Config 0.7.1** for NeoForge 1.21.1. Hover over an item and press **R** for recipes or **U** for uses. JEI covers DNA analysis, archaeology, incubation, hybrid splicing and food synthesis.

**Jade** (15.11.0+ for NeoForge 1.21.1) is also optionally supported to display Tier, Gender, Growth, Hunger/Thirst, Friendliness, Behavior Mode, Owner and Sedation/Torpor on hover.

### Configuration

Launch the game once to generate the settings. Close it before editing the files in `config/`. Check the world's `serverconfig/` folder for overrides.

| File | What you can change |
| --- | --- |
| `dinoworld-client.toml` | Toggle the custom panorama, loading screens and creature bars independently. |
| `dinoworld-server.toml` | Adjust growth (`15` days default), hunger, thirst, feeder range, incubation, wildlife behavior, fossil DNA yield (`0.40`) and machine failure rates. |

By default, a Feeder serves animals within 12 blocks and growth takes 15 Minecraft days of active simulation. Tamed animals stop losing food and water while their owner is offline. Environmental hazards can still hurt them.

## Your first hatchling

If you lose your **DinoWorld Guidebook**, combine a book and a bone anywhere in the crafting grid. Keep a **Field Scanner Book** handy to check an animal's diet, age, health and owner.

| Step | What to do |
| --- | --- |
| 1. Dig | Mine Mesozoic Fossil Ore with an iron pickaxe or better. Search cold biomes for Ice Age Fossil Ore. Bring several samples because extraction can fail. |
| 2. Extract | Feed fossils or frozen meat into the **DNA Analyzer**. The era of the sample determines which species you can recover. |
| 3. Create an embryo | Use the analyzer with DNA from a wild species in your main hand and a chicken egg in your offhand. |
| 4. Hatch | Place the embryo in the **Egg Incubator**. Leave space above it for the animal. A magma block underneath helps keep the incubator warm. |
| 5. Feed | Process two ingredients from the same food group in the **Food Synthesizer**. Stock a **Feeder** with the right rations and provide water nearby. |

Save inscribed stones for the **Archaeology Analyzer**. They can unlock species profiles and yield Ancient Map Fragments. Plant fossils can give you ferns, cycads and other plants for your reserve.

### Caring for your animals

Plan each enclosure around the adult animal. Leave room for flyers to take off and enough water for aquatic species to swim. Hunger and thirst can make animals aggressive. At zero food or water, they start losing health.

Small animals and herbivores accept basic taming treats. Large carnivores need sedation and a treat made from a relic of their own era. Hybrids require the highest tier of care. Stay within 12 blocks and keep both food and water at 60 or above for ten seconds during bonding.

### Breeding in a reserve

Place a **Brood Nest** within eight blocks of both parents. Waterlog the nest for aquatic species. Choose two adults of the same species and opposite sexes that you own. Both must be out of combat with at least 75% health, 70 food and 70 water. Sneak and feed each parent the correct synthesized ration within two minutes. Take the resulting egg or embryo to an incubator.

## Hybrid recipes

All 18 hybrids come from the lab. Upgrade the DNA Splicer to a **Hybrid Splicing Chamber**, supply DNA from both parents and add `mutagen_dna`. Each attempt consumes 30–100 units. Transfer the embryo to an Egg Incubator.

Some recipes build on earlier hybrids. To hatch an **Indoraptor**, first produce **Indominus rex**, then combine its DNA with **Velociraptor** DNA.

<details>
<summary>Show all 18 parent combinations by species ID</summary>

| Hybrid | Parent A | Parent B |
| --- | --- | --- |
| `ankylodocus` | `ankylosaurus` | `diplodocus` |
| `carnoraptor` | `carnotaurus` | `pyroraptor` |
| `dunkleosaurus` | `dunkleosteus` | `mosasaurus` |
| `indominus_rex` | `t_rex` | `velociraptor` |
| `indoraptor` | `indominus_rex` | `velociraptor` |
| `indricoceros` | `paraceratherium` | `megaloceros` |
| `koolasaurus` | `koolasuchus` | `sarcosuchus` |
| `mammotherium` | `woolly_mammoth` | `elasmotherium` |
| `megarchelon` | `megalodon` | `archelon` |
| `metriaphodon` | `metriacanthosaurus` | `dimorphodon` |
| `monostegotops` | `stegoceratops` | `monolophosaurus` |
| `ostaposaurus` | `ostafrikasaurus` | `microposaurus` |
| `pachygalosaurus` | `pachyrhinosaurus` | `megalosaurus` |
| `priotrodon` | `prionosuchus` | `dimetrodon` |
| `spinoraptor` | `spinosaurus` | `utahraptor` |
| `stegoceratops` | `triceratops` | `stegosaurus` |
| `suchoripterus` | `suchomimus` | `dsungaripterus` |
| `yudon` | `yutyrannus` | `troodon` |

</details>

## Time travel

Surround an empty map with **eight Ancient Map Fragments**. Use the resulting map in the Overworld to find ruins or in the End to locate an End City. Search its treasure chests for a **Time Machine**. Give the machine room to open a 4×5 portal.

| Destination | How to enter | Boss | Reward |
| --- | --- | --- | --- |
| Dinosaur Era | Mesozoic Portal Core at a Time Machine | Tyrant T-Rex | Tyrant Scarab |
| Ice Age | Ice Age Portal Core at a Time Machine | Alpha Mammoth | Mammoth Scarab |
| Sculk Abyss | Sculk Convergence Key at an Ancient City | Sculk Sovereign | Abyssal Scale |

Keep two blocks of air above solid ground near your departure point. If the return portal cannot find a safe landing spot, clear the obstruction and try again.

<details>
<summary>Endgame spoilers · Opening the Ancient City portal</summary>

Craft the Sculk Convergence Key in this arrangement.

| Left | Center | Right |
| --- | --- | --- |
| Tyrant Scarab | Echo Shard | Tyrant Scarab |
| Echo Shard | Nether Star | Echo Shard |
| Mammoth Scarab | Echo Shard | Mammoth Scarab |

Use the key on the intact reinforced deepslate frame in an Ancient City. In the Sculk Abyss, cross the stone bridge to the arena. Watch for the Sovereign's ribs to open and expose the Echo Core.

![The Sculk Sovereign in its arena](docs/verification/1.2/return-safety/sovereign.png)

| Primordial Scarab gear | Abyssal Scale gear |
| --- | --- |
| ![Primordial Scarab set](docs/verification/1.2/dinoworld_1.2_03_scarab_gear.png) | ![Abyssal Scale set](docs/verification/1.2/dinoworld_1.2_04_abyssal_gear.png) |

</details>

### Boss encounters

At half health, the Tyrant T-Rex and Alpha Mammoth enter Phase 2. Move sideways out of the T-Rex's fire lanes or leave the Mammoth's ice circle before it erupts.

## Verification

[Release checks](docs/verification/1.3/release-checks.md) · [Survival measurements](docs/verification/1.3/survival-13.csv)

- Two automated clients joined a local dedicated server, tamed separate Dodos and damaged the same boss. Both returned from the Sculk Abyss to their own departure points.
- Copies of 1.2 and 1.2.1 worlds kept player positions and main inventories after saving and reopening. A feeder placed after each upgrade also survived the reload.
- A Survival world ran for 51,600 ticks with Sodium, Iris, Jade, Lithium and FerriteCore. The player stayed in a shelter for the trial. We accelerated 48,000 ticks and measured about 20 TPS during the last minute at normal speed. No shader pack was enabled.
- The packaged 1.4 builds passed all **46 GameTests** on both NeoForge 1.21.1 and Fabric 1.21.1 (including 8 tests in `KeeperQolGameTests` covering Live DNA Syringe, Whistle/Guard AI, Medkit/Stimulant/Ration heal, Mounted Attack/Roar, Hopper/Pipe/Transfer API automation, aquatic Cryo-Pod release, variant genetics + all 25 advancement rewards, daily research contracts + Paleontologist villager trades + vanilla chest loot).

## Build from source

Install JDK 21. The first Gradle run needs an internet connection to download dependencies.

```sh
git clone https://github.com/nguyendoducanh2006-ai/dinoworld.git
cd dinoworld
```

| Task | Windows PowerShell | Linux or macOS |
| --- | --- | --- |
| Build | `.\gradlew.bat build` | `./gradlew build` |
| Launch the development client | `.\gradlew.bat runClient` | `./gradlew runClient` |
| Run GameTests | `.\gradlew.bat runGameTestServer` | `./gradlew runGameTestServer` |

The [Gradle build](build.gradle) produces **`build/libs/dinoworld-1.4-neoforge-1.21.1.jar`** (the `fabric-1.21.1` branch produces **`build/libs/dinoworld-1.4-fabric-1.21.1.jar`**). Add `-PwithJei` to the client command to load JEI and Mezz Config. The generated resources are included, so you can build directly from a fresh clone.

See the [asset guide](ASSETS.md) before editing [models](models) or [generated resources](src/generated/resources).

## Reporting bugs

[Open an issue](https://github.com/nguyendoducanh2006-ai/dinoworld/issues) with your DinoWorld, NeoForge and GeckoLib versions, the steps to reproduce the issue and any relevant log excerpts. Mention whether you played solo or on a server. For world generation issues, include the seed, dimension and coordinates if you can share them. Remove personal information from logs first.

## License

All rights reserved. See the [mod metadata](src/main/resources/META-INF/neoforge.mods.toml).
