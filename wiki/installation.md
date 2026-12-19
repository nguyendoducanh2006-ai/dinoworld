# Installation

DinoWorld **1.3 (Wildlife Update)** supports **Minecraft Java Edition 1.21.1** with **Java 21** on both **NeoForge** and **Fabric**.

=== "NeoForge 1.21.1"

    - **Loader:** NeoForge **21.1.267**
    - **Required:** **GeckoLib 4.9.3** (NeoForge 1.21.1)
    - **Optional:** **JEI 19.76.1.484** & **Mezz Config 0.7.1** (machine & hybrid recipes)
    - **Mod JAR:** `1.3.jar`

=== "Fabric 1.21.1"

    - **Loader:** Fabric Loader **0.16+**
    - **Required:** **Fabric API** + **GeckoLib 4.7.5.1+** (Fabric 1.21.1)
    - **Optional:** **JEI** for Fabric 1.21.1 (machine & hybrid recipes)
    - **Mod JAR:** `dinoworld-1.3-fabric-1.21.1.jar`
    - **Source Branch:** [`fabric-1.21.1`](https://github.com/nguyendoducanh2006-ai/dinoworld/tree/fabric-1.21.1)

## First Steps

1. Back up your world before installing or updating.
2. Make sure the server and every client run the **exact same DinoWorld JAR**.
3. Place the JAR and required dependencies into your `mods/` folder.
4. In an existing world, explore **new chunks** to find fossil ores and prehistoric structures.

## Configuration

DinoWorld creates two TOML configuration files inside your `config/` folder:

- `dinoworld-server.toml` — growth duration (default `30` days), hunger/thirst intervals, feeder radius, incubation time, failure rates, and wildlife AI settings.
- `dinoworld-client.toml` — custom animated title panorama, custom loading screens, and 3D creature stat bars.

## Languages

- English (`en_us`)
- Vietnamese (`vi_vn`)
