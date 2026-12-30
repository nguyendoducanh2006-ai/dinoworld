# Lab Machines, Care & Breeding

Craft a **DinoWorld Guidebook** anytime by combining **1 Book + 1 Bone**.

## Laboratory Machines

| Machine | Function | Notes |
| --- | --- | --- |
| **DNA Analyzer** | Extracts DNA from fossils/frozen meat; combines DNA + chicken egg into an embryo. | Fossil era determines recovered species. |
| **Archaeology Analyzer** | Decodes inscribed stones & plant fossils. | Yields species profiles, Ancient Map Fragments & prehistoric flora. |
| **Egg Incubator** | Hatches embryos and natural eggs into live juveniles. | Leave space above it. Keep the temperature at 30°C or above. |
| **Food Synthesizer** | Processes two ingredients from the same food group into rations. | Creates Herbivore, Carnivore, Fish & Insect rations. |
| **Feeder** | Automatically feeds nearby creatures within its radius. | Stock with matching synthesized rations. |
| **DNA Splicer** | Base block upgraded into the Hybrid Splicing Chamber. | Upgrade before attempting hybrid splicing. |
| **Hybrid Splicing Chamber** | Splices 2 parent DNA samples + 30–100 **Mutagen DNA** into a hybrid embryo. | See [Hybrids (18 Lab)](hybrids.md). |
| **Time Machine** | Opens 4×5 portals to the Dinosaur Era and Ice Age. | Found in End City treasure chests. |

## Incubation and heat

Insert an egg or embryo and leave space above the incubator. At the default settings, a warm egg needs 2,400 ticks, about two minutes at 20 TPS. Below 30°C it progresses every other tick. The machine checks temperature when it attempts to hatch. Failure consumes one egg.

| Heat source | Effect |
| --- | --- |
| Normal or snowy biome | Starts at 30°C or 24°C respectively |
| Magma block underneath | +5°C |
| Coal, charcoal, blaze powder or a magma block in the heater slot | +6°C |
| A nearby boss trophy within 16 blocks | +6°C, faster incubation and half the failure chance |

In a snowy biome, a magma block underneath reaches only 29°C. Use the heater slot to reach 30°C. The default failure chance is 5% when warm and 10% when cold. Waiting alone never heats the machine.

## Automation

| Machine | Top | Side | Bottom extraction |
| --- | --- | --- | --- |
| DNA Analyzer | Fossil sample or natural DNA | Chicken egg | Result |
| Archaeology Analyzer | Inscribed stone or plant fossil | Same as top | Both outputs |
| Egg Incubator | One egg or embryo | Heater item | None |
| Hybrid Splicing Chamber | Parent DNA | Mutagen DNA | Hybrid embryo |
| Food Synthesizer | Raw ingredients | Raw ingredients | Rations |
| Feeder | Food | Food | None |

Keep the space immediately above the incubator clear at hatch time. A hopper directly on top can block the animal. If progress is complete but nothing hatches, remove the obstruction. The incubator retries without consuming the egg while blocked.

Changing the egg resets progress. Old saves with multiple eggs in one incubator keep the remaining eggs after each attempt. In shared labs, the player who loads the main input gets research credit if online at completion. Opening the menu does not transfer credit. Automated input into an empty machine has no player attached. Breaking or replacing a machine invalidates its old menu.

## Growth, Care & Taming

- **Growth:** Hatchlings grow naturally to adult size over **15 Minecraft days** (360,000 ticks of active simulation) by default; configurable from 1 to 180 days.
- **Growth Serum / Stunt Elixir:** Adjusts growth by five percentage points (0.75 Minecraft days at the default growth rate). Growth Serum removes stunting and slightly lowers friendliness. Stunt Elixir pauses further natural growth until Growth Serum is used.
- **Hunger & Thirst:** At 0 food or water, creatures lose health and may become aggressive. Provide fresh water and stocked Feeders.
- **Taming Tiers:**
  - Small animals & herbivores accept basic taming treats.
  - Large carnivores require sedation with a Tranquilizer Rifle and an era-matched treat.
  - Hybrids require top-tier care — stay within 12 blocks and keep both food and water ≥ 60 for 10 seconds during bonding.
- **Riding:** 85/127 species support riding with a **Dino Saddle** (or vanilla saddle). Aquatic mounts grant extended air and prevent drowning while ridden.

## Keeper Tools and Combat

Use a DNA Syringe to obtain live DNA samples, a Dino Command Whistle to manage Wander / Follow / Stay / Guard, and a Medkit or Stimulant for veterinary care. While mounted, press **G** to attack or **V** to roar. Synthesized rations heal owned pets by **12% max HP**, with a **4 HP minimum**.

See [Keeper & Research](keeper-and-research.md) for controls, cooldowns, variants and daily contracts.

## Breeding (Brood Nest)

![A Dodo family around a Brood Nest filled with eggs](https://raw.githubusercontent.com/nguyendoducanh2006-ai/dinoworld/1445e73f7b2ec06ca35badda7614f1c9e80ff17c/curseforge/DinoWorld-1.3/images/02-Brood-Nest.png)

1. Place a **Brood Nest** within **8 blocks** of both parents (waterlog the nest for aquatic species).
2. Both parents must be **adults**, the **same species**, **opposite sexes**, and **owned by you**.
3. Both must be out of combat with at least **75% health**, **70 food**, and **70 water**.
4. **Sneak and feed** each parent the matching synthesized ration within **2 minutes**.
5. Collect the resulting egg or embryo and hatch it inside an **Egg Incubator**.
