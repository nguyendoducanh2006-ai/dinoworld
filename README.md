<p align="center">
  <img src="src/main/resources/logo.png" alt="DinoWorld" width="180">
</p>

# DinoWorld 1.2

**Minecraft Java 1.21.1 · NeoForge 21.1.267 · GeckoLib 4.9.3 · Java 21**

DinoWorld lets you build a prehistoric wildlife reserve in Minecraft. Dig up fossils, extract DNA, and hatch your first animal. Once your reserve is running, look for a Time Machine in an End City. Two journeys into the past will give you what you need to open the portal at the heart of an Ancient City.

| Wildlife | Exploration | Languages |
| --- | --- | --- |
| 109 naturally occurring species and 18 hybrids | 3 new dimensions, 28 structure templates, and 3 bosses | English and Vietnamese |

[Installation](#installation) · [Getting started](#getting-started) · [Hybrid recipes](#hybrid-recipes) · [Time travel](#time-travel) · [Build from source](#build-from-source)

| Dinosaur Era | Ice Age | Sculk Abyss |
| --- | --- | --- |
| ![Arrival in the Dinosaur Era](docs/verification/1.2/portals/0_dinosaur_era.png) | ![Arrival in the Ice Age](docs/verification/1.2/portals/2_ice_age_era.png) | ![Entrance to the Sculk Abyss](docs/verification/1.2/portals/4_deep_dark_realm.png) |

## Installation

1. Set up **Minecraft Java Edition 1.21.1** with **NeoForge 21.1.267** and **Java 21**.
2. Place DinoWorld's `1.2.jar` and the **GeckoLib 4.9.3** JAR for NeoForge 1.21.1 in your profile's `mods` folder. If you downloaded the source code from GitHub, [build the JAR](#build-from-source) first.
3. Remove any older DinoWorld JAR from that folder. Launch Minecraft and check the Mods menu for **DinoWorld 1.2**. For multiplayer, install matching versions of DinoWorld and GeckoLib on the server and every client.
4. Start a new world to find ores and structures near spawn. If you prefer an existing world, back it up first and explore newly generated chunks.

## Getting started

Craft the [DinoWorld Guidebook](src/generated/resources/data/dinoworld/recipe/guidebook.json) with **one book and one bone** anywhere in the crafting grid. Use it to look up recipes and procedures. The [Field Scanner Book](src/generated/resources/data/dinoworld/recipe/field_scanner_book.json) lets you examine individual animals.

### Hatch your first animal

1. **Collect samples.** Use an iron pickaxe or better to mine Mesozoic Fossil Ore underground. Look for Ice Age Fossil Ore in cold biomes. Keep any inscribed stones, plant fossils, and relics you find.
2. **Study your finds.** Process inscribed stones in the Archaeology Analyzer to unlock species profiles and occasionally recover map fragments. Plant fossils can yield prehistoric plants or saplings, including ferns, horsetails, and cycads.
3. **Extract DNA.** Place fossils, prehistoric bones, or frozen meat in the DNA Analyzer. The sample's era determines which species you can recover. Bring several samples because extraction can fail.
4. **Create an embryo.** Combine DNA from a naturally occurring species with a chicken egg in the DNA Analyzer. For quick interaction, hold the DNA in your main hand and the egg in your offhand, then use the analyzer.
5. **Incubate the egg or embryo.** Leave room above the Egg Incubator for the hatchling. Watch the temperature and progress bar. Incubation slows below 30 °C. Place a magma block underneath to warm the incubator.

### Run a wildlife reserve

Young animals take about **30 Minecraft days** to reach adulthood naturally. Size each enclosure for the adult animal. Give aquatic species room to swim and flying species enough overhead space.

- **Food.** Combine two ingredients from the same food group in the Food Synthesizer. Stock the Feeder's six slots with rations suited to your animals' diets. Each Feeder serves animals within 12 blocks.
- **Water and health.** Give animals easy access to water. Hunger and thirst can increase aggression. Animals lose health if either meter reaches zero.
- **Monitoring.** Use the Field Scanner Book to check age, sex, health, hunger, thirst, ownership, behavior, and unlocked species profiles.
- **Taming.** Small animals and herbivores accept basic taming items. Large carnivores require sedation and a taming item made with a relic from their era. Hybrids require the highest taming tier. Stay within 12 blocks and keep both hunger and thirst at 60 or higher for 10 seconds.

## Hybrid recipes

Upgrade the DNA Splicer to a **Hybrid Splicing Chamber**. The chamber is two blocks tall, and either half opens the same inventory. Load both parents' DNA and `mutagen_dna`. The reservoir holds 256 units, and each attempt consumes 30–100 units. Move the resulting embryo to the Egg Incubator.

All 18 hybrids come from the lab. Some require DNA from an earlier hybrid. To create **Indoraptor**, for example, you need DNA from **Indominus rex** and **Velociraptor**.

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

Surround an empty map with **eight Ancient Map Fragments** to craft an Ancient Explorer Map. Use it in the Overworld to locate ruins or in the End to find an End City. Search the treasure chests for a **Time Machine**. Leave room beside the machine for a 4×5 portal, then use the portal core for your destination.

| Destination | Activation item | Boss | Main reward |
| --- | --- | --- | --- |
| Dinosaur Era | Mesozoic Portal Core | Tyrant T. rex · 400 HP | Tyrant Scarab |
| Ice Age | Ice Age Portal Core | Alpha Mammoth · 400 HP | Mammoth Scarab |
| Sculk Abyss | Sculk Convergence Key | Sculk Sovereign · 1,000 HP | Abyssal Scale |

**Before you leave**, keep at least two blocks of air above solid ground beside your original portal. On the return trip, stay inside the portal while the destination loads. If every landing spot is blocked, the portal will wait until someone clears space on the other side. In multiplayer, another player in the Overworld can help.

<details>
<summary>Endgame spoilers — the Ancient City portal and the Echo Core</summary>

Craft the [Sculk Convergence Key](src/generated/resources/data/dinoworld/recipe/deep_dark_portal_key.json) with **two Tyrant Scarabs, two Mammoth Scarabs, four Echo Shards, and one Nether Star**.

| Left | Center | Right |
| --- | --- | --- |
| Tyrant Scarab | Echo Shard | Tyrant Scarab |
| Echo Shard | Nether Star | Echo Shard |
| Mammoth Scarab | Echo Shard | Mammoth Scarab |

Find the reinforced deepslate frame at the center of an Ancient City. Make sure the 22×8 frame is intact and the opening is clear, then use the key on the frame. In the Sculk Abyss, follow the stone bridge from the arrival court to the arena.

![Sculk Sovereign in the final arena](docs/verification/1.2/return-safety/sovereign.png)

Watch the **Sculk Sovereign's** rib cage. When the ribs swing open, the Echo Core is vulnerable for a short time. After defeating the boss, use another key on the Sculk Catalyst at the center of the arena to summon it again. If the boss is still alive, you keep the key.

Craft **Primordial Scarab** gear with scarabs from both era bosses and **Abyssal Scale** gear with scales from the Sculk Sovereign. Each set includes 3D armor and a matching greatsword.

| Primordial Scarab | Abyssal Scale |
| --- | --- |
| ![Primordial Scarab armor and greatsword](docs/verification/1.2/dinoworld_1.2_03_scarab_gear.png) | ![Abyssal Scale armor and greatsword](docs/verification/1.2/dinoworld_1.2_04_abyssal_gear.png) |

</details>

## Build from source

Install **JDK 21** and connect to the internet for the first build so Gradle can download dependencies. The repository includes the Gradle Wrapper and generated resources. You can build directly from a fresh clone.

```sh
git clone https://github.com/nguyendoducanh2006-ai/dinoworld.git
cd dinoworld
```

| Task | Windows PowerShell | Linux or macOS |
| --- | --- | --- |
| Build the JAR | `.\gradlew.bat build` | `./gradlew build` |
| Launch the development client | `.\gradlew.bat runClient` | `./gradlew runClient` |
| Run GameTests | `.\gradlew.bat runGameTestServer` | `./gradlew runGameTestServer` |

Gradle writes the mod to **`build/libs/1.2.jar`**. The `runClient` task runs the development build. To test the packaged JAR, install it in a separate NeoForge profile.

### Project layout

| Path | Contents |
| --- | --- |
| [Species manifest](docs/all_127_species_manifest.json) | IDs, hitboxes, behavior, parent combinations, and asset paths for all 127 species |
| [Java source](src/main/java/com/dinoworldteam/dinoworld) | Registration, AI, machines, rendering, and tests |
| [Models](models) | Models, animations, textures, and editable Blockbench files |
| [Gameplay data](src/main/resources/dinoworld) | Balance settings and the Sculk Abyss layout |
| [Generated resources](src/generated/resources) | Recipes, translations, structures, dimensions, and guidebook entries |
| [Tools](tools) | Data generators and validators |

Read the [asset guide](ASSETS.md) before editing the manifest. To validate models and structures, run the following commands from the repository root.

```sh
python tools/validate_models.py
python tools/validate_ancient_structures.py
python tools/validate_deep_dark.py
```

## Version 1.2 testing

DinoWorld 1.2 passed all 20 GameTests. In single-player tests, all three portals loaded previously unloaded return chunks and refused to teleport the player when every landing spot was blocked. These scenarios still need multiplayer testing.

Generating a new destination can take several seconds. During one trip to the Dinosaur Era, the integrated server fell about 2.1 seconds behind.

## Reporting bugs

When [opening an issue](https://github.com/nguyendoducanh2006-ai/dinoworld/issues), include your DinoWorld, NeoForge, and GeckoLib versions, whether you were playing alone or on a server, steps to reproduce the problem, and relevant log excerpts. For terrain or portal issues, include the seed, dimension, and coordinates if you can share them. Remove personal information from logs before posting.

## License

DinoWorld is **All Rights Reserved**, as declared in the [mod metadata](src/main/resources/META-INF/neoforge.mods.toml).
