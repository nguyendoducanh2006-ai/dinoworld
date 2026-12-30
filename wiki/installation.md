# Installation

DinoWorld **1.5 — Inventory Update** runs on Minecraft Java Edition **1.21.1** with **Java 21**. Choose the same loader and matching mod versions on the server and every client.

| Tested setup | NeoForge | Fabric |
| --- | --- | --- |
| Loader | 21.1.267 | 0.19.3 |
| GeckoLib for that loader | 4.9.3 | 4.9.3 |
| Fabric API | Not needed | 0.115.0+1.21.1 |
| File | `dinoworld-1.5-neoforge-1.21.1.jar` | `dinoworld-1.5-fabric-1.21.1.jar` |
| Source and build instructions | [master](https://github.com/nguyendoducanh2006-ai/dinoworld/tree/master#build-from-source) | [fabric-1.21.1](https://github.com/nguyendoducanh2006-ai/dinoworld/tree/fabric-1.21.1#build-from-source) |

**Upgrading Fabric from 1.4?** Update Fabric Loader to at least 0.17.0 and GeckoLib for Fabric to at least 4.9.3. Remove the older JARs before starting. GeckoLib 4.7.5.1 can prevent a dedicated server from starting.

[Check published builds](https://github.com/nguyendoducanh2006-ai/dinoworld/releases) for your loader or use the source instructions above. Install only one DinoWorld JAR. JEI and Mezz Config are optional for recipes. Jade is optional for creature information.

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

Back up the world and configuration before updating. Existing configuration values can override the 1.5 defaults. With the game or server stopped, update the relevant values in `dinoworld-server.toml`, including a world's `serverconfig/` override if present. To regenerate all defaults, back up and remove the applicable file before restarting.

| Setting | 1.5 default |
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
