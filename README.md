<p align="center">
  <img src="src/main/resources/logo.png" alt="DinoWorld logo" width="150">
</p>

# DinoWorld 1.5 · Inventory Update

**A prehistoric wildlife mod for Minecraft Java Edition 1.21.1**

Your first dinosaur starts with a fossil, a chicken egg and a little luck. Build an automated lab to recover DNA, hatch animals in an incubator, care for your pack with Keeper tools and ride them into battle. When you are ready to meet them in the wild, search an End City for a Time Machine.

**109 wild species** · **18 lab hybrids** · **3 dimensions** · **3 bosses** · **English and Vietnamese**

[Wiki](https://nguyendoducanh2006-ai.github.io/dinoworld/) · [Install](#installation) · [What's new in 1.5](#whats-new-in-15) · [Hatch your first animal](#your-first-hatchling) · [Hybrids](#hybrid-recipes) · [Time travel](#time-travel) · [Build](#build-from-source)

| Dinosaur Era | Ice Age | Sculk Abyss |
| --- | --- | --- |
| ![Dinosaur Era landscape](docs/verification/1.2/portals/0_dinosaur_era.png) | ![Ice Age landscape](docs/verification/1.2/portals/2_ice_age_era.png) | ![Sculk Abyss entrance](docs/verification/1.2/portals/4_deep_dark_realm.png) |

## What's new in 1.5

- **Inventory art.** Each of the 127 species has a matching DNA vial, embryo, egg and spawn egg. Another 110 dedicated 16×16 icons help distinguish gear, machines, plants and building blocks. Greatswords retain their 3D models in hand.
- **World textures.** All 127 species use updated pixel art with their existing geometry and animations. The update also covers fossil ores, portals, prehistoric plants, lab equipment and armor.
- **Wildlife.** Great Auks can search for breathing holes under ice. Keep open water in enclosures. A fully sealed cave can still drown them.
- **Laboratories.** A hopper feeds one egg at a time. Replacing the egg resets incubation. Opening another player's machine no longer redirects their research credit.
- **Multiplayer and audio.** Replacing a machine closes its old menu. The client finishes pending sound stops before releasing audio channels when leaving a world.

See the [incubation and automation guide](https://nguyendoducanh2006-ai.github.io/dinoworld/machines-and-breeding/) for hopper placement, heat sources and hatch times.

## Keeper features

- **Creature appearances.** Male and female textures include sleeping variants. Rare morphs add alternative markings, and parents can pass traits to offspring.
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
- **Automation & Optional Jade HUD**: Full Hopper & modded pipe support (`WorldlyContainer` + Fabric Transfer API `ItemStorage.SIDED`) on all lab machines, plus an optional **Jade** HUD plugin.
- **Progression Rebalance**: Adult kill DNA drops tuned to **4%**; fossil ore bonus Mutagen tuned to **1 per ore** (was 6–14); DNA Analyzer fossil-to-DNA yield boosted from **12.5% → 40%**; machine failure rates lowered across all machines (**DNA/Arch 8%**, **Warm/Food 5%**, **Cold 10%**, **Hybrid 12%**); default **`growthDays` lowered from 30 → 15 days** (configurable 1–180). Synthesized rations now heal **12% max HP** (min 4 HP) for owned pets.

> Back up your world before updating. Replace the previous DinoWorld JAR and keep your custom configuration.

## Wildlife behavior

A juvenile Triceratops follows the adults in its herd. If it comes under attack, nearby adults can turn to defend it. Velociraptors and dire wolves can recruit up to three nearby packmates to flank prey and share a kill. Watch for territorial displays as you explore. A warning gives you three seconds to retreat.

| Herd behavior | Territorial display |
| --- | --- |
| ![Herd in the Wildlife Update](docs/verification/1.3/herd.png) | ![Territorial animal in the Wildlife Update](docs/verification/1.3/territory.png) |

Build a [Brood Nest](#breeding-in-a-reserve) to raise a second generation in captivity.

## Installation

Use **`dinoworld-1.5-fabric-1.21.1.jar`** on this branch. Back up your world and configuration before updating. [Check available releases](https://github.com/nguyendoducanh2006-ai/dinoworld/releases) or [build from source](#build-from-source).

| Component | Tested version |
| --- | --- |
| Minecraft Java Edition | 1.21.1 |
| Java | 21 |
| Fabric Loader | 0.19.3 |
| Fabric API | 0.115.0+1.21.1 |
| GeckoLib for Fabric | 4.9.3 |

Fabric requires Loader **0.17.0+**, Fabric API and **GeckoLib 4.9.3+** for Minecraft 1.21.1. Replace older GeckoLib builds on the server and every client before starting the game.

> Looking for **NeoForge 1.21.1**? Switch to the [`master`](https://github.com/nguyendoducanh2006-ai/dinoworld/tree/master) branch.

1. Launch Minecraft with the Fabric profile once, then close the game.
2. Put the DinoWorld, Fabric API and GeckoLib JARs in that profile's `mods/` folder. Keep only one version of each. If you downloaded the source ZIP, [build the JAR](#build-from-source) first.
3. Launch the Fabric profile and check for DinoWorld in the Creative inventory. For multiplayer, use matching versions on the server and every client.

Explore newly generated chunks to find fossil ores and ruins in an existing world.

### Optional recipe browser & HUD

Install **JEI 19.21.0.247** and **Mezz Config 0.7.1** for Fabric 1.21.1. Hover over an item and press **R** for recipes or **U** for uses. JEI covers DNA analysis, archaeology, incubation, hybrid splicing and food synthesis.

**Jade** (15.11.1+fabric for Fabric 1.21.1) is also optionally supported to display Tier, Gender, Growth, Hunger/Thirst, Friendliness, Behavior Mode, Owner and Sedation/Torpor on hover.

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
| 4. Hatch | Place the embryo in the **Egg Incubator**. Leave space above it for the animal. Keep it at 30°C or higher. In snowy biomes, put coal in the heater slot for +6°C. |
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

Both 1.5 builds passed **60/60 GameTests**. Each packaged JAR was also tested with two independent clients on a local dedicated server. The checks covered joining together, spawning a Dodo, running an incubator, saving the world and keeping one player connected while the other quit during sound playback. These sessions used local offline profiles on one computer. Internet play and Microsoft account authentication were outside this test.

## Build from source

Install JDK 21 and use the included Gradle 9.5.0 wrapper with Fabric Loom 1.17.21. The first Gradle run needs an internet connection to download dependencies.

```sh
git clone --branch fabric-1.21.1 https://github.com/nguyendoducanh2006-ai/dinoworld.git
cd dinoworld
```

| Task | Windows PowerShell | Linux or macOS |
| --- | --- | --- |
| Build | `.\gradlew.bat build` | `./gradlew build` |
| Launch the development client | `.\gradlew.bat runClient` | `./gradlew runClient` |
| Run GameTests | `.\gradlew.bat runGametest` | `./gradlew runGametest` |

The [Gradle build](build.gradle) produces **`build/libs/dinoworld-1.5-fabric-1.21.1.jar`** (the `master` branch produces **`build/libs/dinoworld-1.5-neoforge-1.21.1.jar`**). Add `-PwithJei` to the client command to load JEI and Mezz Config. The generated resources are included, so you can build directly from a fresh clone.

See the [asset guide](ASSETS.md) before editing [source models](models), [in-game skins and UV layouts](models16) or [generated resources](src/generated/resources).

## Reporting bugs

[Open an issue](https://github.com/nguyendoducanh2006-ai/dinoworld/issues) with your DinoWorld, Fabric Loader, Fabric API and GeckoLib versions, the steps to reproduce the issue and any relevant log excerpts. Mention whether you played solo or on a server. For world generation issues, include the seed, dimension and coordinates if you can share them. Remove personal information from logs first.

## License

All rights reserved. See the [mod metadata](src/main/resources/fabric.mod.json).
