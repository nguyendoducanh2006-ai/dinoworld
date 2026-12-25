# Installation

DinoWorld **1.4 (Keeper & Visual Update)** supports **Minecraft Java Edition 1.21.1** with **Java 21** on both **NeoForge** and **Fabric**.

=== "NeoForge 1.21.1"

    - **Loader:** NeoForge **21.1.267**
    - **Required:** **GeckoLib 4.9.3** (NeoForge 1.21.1)
    - **Optional:** **JEI 19.76.1.484** & **Mezz Config 0.7.1** (machine & hybrid recipes)
    - **Mod JAR:** `dinoworld-1.4-neoforge-1.21.1.jar`

=== "Fabric 1.21.1"

    - **Loader:** Fabric Loader **0.16.10+**
    - **Required:** **Fabric API** + **GeckoLib 4.7.5.1+** (Fabric 1.21.1)
    - **Optional:** **JEI** for Fabric 1.21.1 (machine & hybrid recipes)
    - **Mod JAR:** `dinoworld-1.4-fabric-1.21.1.jar`
    - **Source Branch:** [`fabric-1.21.1`](https://github.com/nguyendoducanh2006-ai/dinoworld/tree/fabric-1.21.1)

Download both loader options from the [1.4 release](https://github.com/nguyendoducanh2006-ai/dinoworld/releases/tag/v1.4). Install the one matching your profile.

**Jade** is optional for creature information. On NeoForge, the tested optional version is **15.11.0+**. Use the matching Minecraft and loader build on Fabric.

## First Steps

1. Back up your world before installing or updating.
2. Choose the JAR for your loader. Use matching DinoWorld versions and loader-compatible dependencies on the server and every client.
3. Place the JAR and required dependencies into your `mods/` folder.
4. In an existing world, explore **new chunks** to find fossil ores and prehistoric structures.

## Configuration

DinoWorld creates two TOML configuration files inside your `config/` folder:

- `dinoworld-server.toml` — growth duration (default `15` days), hunger/thirst intervals, feeder radius, incubation time, failure rates, and wildlife AI settings.
- `dinoworld-client.toml` — custom animated title panorama, custom loading screens, and 3D creature stat bars.

## Updating Existing Worlds

Back up the world and configuration before updating. Existing configuration values can override the 1.4 defaults. With the game or server stopped, update the relevant values in `dinoworld-server.toml`, including a world's `serverconfig/` override if present. To regenerate all defaults, back up and remove the applicable file before restarting.

| Setting | 1.4 default |
| --- | --- |
| Growth | 15 Minecraft days of active simulation, configurable from 1 to 180 |
| Fossil-to-DNA chance | 40% |
| DNA / archaeology failure | 8% |
| Warm incubation / food synthesis failure | 5% |
| Cold incubation failure | 10% |
| Hybrid splicing failure | 12% |

Adult wild creature kill DNA drops are 4%. Fossil ore bonus Mutagen DNA is one per ore.

## Languages

- English (`en_us`)
- Vietnamese (`vi_vn`)
