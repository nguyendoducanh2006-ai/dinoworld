# DinoWorld 1.3 release checks

Tested on 14 December 2026 with Minecraft 1.21.1, NeoForge 21.1.267, Java 21 and GeckoLib 4.9.3. ModDev launched separate game directories with the packaged mod in each mods folder. The automation lived outside the release archive.

## Dedicated server

Two automated Minecraft clients joined a dedicated server bound to 127.0.0.1. Local profiles ran without account authentication. On the first launch the two Gradle jobs shared a username argument file. Staggering the launches allowed two different profiles to connect. The server warned about the initial setup teleport and the clients reported the planned server shutdown.

The server invoked the taming logic with a basic treat, then tried the other player on the same Dodo. Both animals recognized only their original owner. A stationary T-Rex with AI disabled took two player-attributed hits. The health sequence was 201 → 191 → 182.2 and Phase 2 activated.

Both clients reported two players in the Deep Dark realm and again in the Overworld. The departure pads were 20 blocks apart. Each return landed within three blocks of its own pad. The harness called the Sculk travel method every 20 ticks while preparing the destination. This check covers player isolation and synchronization. It does not measure manual combat, every gate, internet latency or authenticated connections.

## Save upgrades

NeoForge detected the version change on both source copies. We chose **Create Backup and Load** each time. After 100 ticks in 1.3 the test placed a feeder five blocks above the player, saved and reopened the world. At the next 100-tick checkpoint the feeder faced north and had a LabStorage block entity in both worlds.

| Source | Overworld coordinates on both loads | Main inventory on both loads |
| --- | --- | --- |
| 1.2 | 32, 88, 76 | One netherite sword |
| 1.2.1 | 19, 77, 90 | One DinoWorld guidebook |

The two samples are small test worlds. Back up your own world before upgrading. This check does not cover every existing machine, pet or third-party mod.

## Survival and mod compatibility

The client loaded Sodium 0.8.13, Iris 1.8.14-beta.1, Jade 15.10.6, Lithium 0.15.4 and FerriteCore 7.0.3 together. Iris used no shader pack. The logs included third-party driver workarounds, nested dependency selection and optional mixins. This check does not cover individual Jade overlays or shader visuals.

A stationary Survival player stayed in a glass shelter in the Overworld on Normal difficulty with natural spawning enabled. The seed was 917324. View and simulation distances were five chunks. The JVM heap limit was 3 GiB. The test sampled every 1,200 ticks and used 2,400 normal ticks, 48,000 sprint ticks and 1,200 more normal ticks. Rate is wall-clock ticks per second over the preceding interval. The first sample includes a partial first tick. MSPT is the server's rolling average at sample time. Heap includes the client and integrated server and varies with garbage collection.

The first automation reset its start state before Minecraft finished stopping. An extra world began to load during shutdown and the executor rejected chunk work. This happened after the planned saves in the first upgrade and Survival runs. We added a terminal state before requesting shutdown and repeated both checks on fresh copies or a new world. We checked the number of server starts and scanned the logs for errors in addition to checking the Gradle exit status.

The [43 samples](survival-13.csv) cover 155–174 loaded entities, including 6–8 DinoWorld animals. Heap use ranged from 428–720 MiB. The accelerated segment averaged 1.13 ms per tick. The final normal minute averaged 20.02 TPS. The player survived and all dimensions saved. The rerun logged one server start and no errors. This short, stationary trial cannot rule out a slow memory leak, performance issues while exploring or trouble on busy servers.

## Archive and tests

Both builds forced compilation with deprecation and removal warnings treated as errors. Both packaged GameTest runs passed all 38 required tests. The final archive matched the copies used by the dedicated server, both clients, save upgrades and the Survival runs. CRC checks passed. All 2,126 JSON files parsed without duplicate keys. Both language files had the same 1,224 keys. The external test probes were absent.

**1.3.jar** · 33,407,954 bytes · SHA-256 `bff1457e047d661ae617da697fd614301c608b19390705b5009af682ba1d165a`
