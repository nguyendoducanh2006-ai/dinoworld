package com.dinoworldteam.dinoworld.gameplay;

import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.ModConfigSpec;

public final class DinoConfig {
    private static final ModConfigSpec.Builder S = new ModConfigSpec.Builder();
    private static final ModConfigSpec.Builder C = new ModConfigSpec.Builder();

    public static final ModConfigSpec.IntValue GROWTH = S.defineInRange("growthDays", 30, 1, 180);
    public static final ModConfigSpec.IntValue HUNGER = S.defineInRange("hungerIntervalTicks", 200, 20, 24000);
    public static final ModConfigSpec.IntValue THIRST = S.defineInRange("thirstIntervalTicks", 400, 20, 24000);
    public static final ModConfigSpec.IntValue RADIUS = S.defineInRange("feederRadius", Expansion.CONFIG.feederRadius(), 1, 32);
    public static final ModConfigSpec.IntValue INCUBATION = S.defineInRange("incubationTicks", Expansion.CONFIG.incubationTicks(), 20, 30000);
    public static final ModConfigSpec.BooleanValue PROTECT = S.define("protectOfflinePets", true);
    public static final ModConfigSpec.DoubleValue DNA_YIELD = chance("fossilDnaChance", .125);
    public static final ModConfigSpec.DoubleValue DNA = chance("dnaFailure", .15);
    public static final ModConfigSpec.DoubleValue ARCH = chance("archaeologyFailure", .15);
    public static final ModConfigSpec.DoubleValue WARM = chance("incubationFailure", .10);
    public static final ModConfigSpec.DoubleValue COLD = chance("coldIncubationFailure", .18);
    public static final ModConfigSpec.DoubleValue HYBRID = chance("hybridFailure", .20);
    public static final ModConfigSpec.DoubleValue FOOD = chance("foodFailure", .10);
    private static ModConfigSpec.DoubleValue chance(String key, double value) {
        return S.defineInRange(key, value, 0.0, 1.0);
    }

    public static final ModConfigSpec.BooleanValue SOCIAL = S.define("wildlife.social", true);
    public static final ModConfigSpec.BooleanValue TERRITORIES = S.define("wildlife.territories", true);
    public static final ModConfigSpec.BooleanValue WILD_BREEDING = S.define("wildlife.wildNests", true);
    public static final ModConfigSpec.BooleanValue BREEDING = S.define("wildlife.breeding", true);
    public static final ModConfigSpec.IntValue BREED_COOLDOWN = S.defineInRange("wildlife.breedingCooldownTicks", 24000, 1200, 240000);
    public static final ModConfigSpec.IntValue HUNT = S.defineInRange("wildlife.huntBelow", 70, 1, 100);
    public static final ModConfigSpec.IntValue ERA_LIMIT = S
            .comment("Local threshold for extra natural land spawn attempts in the two eras. 0 restores vanilla turnover.")
            .defineInRange("wildlife.eraRecoveryLimit", 16, 0, 48);
    public static final ModConfigSpec.IntValue WILDLIFE_RADIUS = S.defineInRange("wildlife.senseRadius", 18, 8, 32);

    private static final ModConfigSpec.BooleanValue MENU = C.define("customPanorama", true);
    private static final ModConfigSpec.BooleanValue LOADING = C.define("customLoadingScreens", true);
    private static final ModConfigSpec.BooleanValue HUD = C.define("creatureBars", true);
    private static final ModConfigSpec CLIENT = C.build();
    private static final ModConfigSpec SERVER = S.build();
    public static boolean panorama() { return CLIENT.isLoaded() && MENU.get(); }
    public static boolean loading() { return CLIENT.isLoaded() && LOADING.get(); }
    public static boolean bars() { return CLIENT.isLoaded() && HUD.get(); }
    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SERVER, SERVER);
        container.registerConfig(ModConfig.Type.CLIENT, CLIENT);
    }
}
