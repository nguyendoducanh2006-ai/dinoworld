package com.dinoworldteam.dinoworld.gameplay;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;
import net.fabricmc.loader.api.FabricLoader;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class DinoConfig {
    private static final Logger LOG = LoggerFactory.getLogger("DinoWorld");
    private static final Map<String, Value<?>> SERVER_VALUES = new LinkedHashMap<>();
    private static final Map<String, Value<?>> CLIENT_VALUES = new LinkedHashMap<>();
    private static volatile boolean loaded = false;

    public static class Value<T> {
        private final String key;
        private final T defaultValue;
        private volatile T current;

        Value(Map<String, Value<?>> target, String key, T defaultValue) {
            this.key = key;
            this.defaultValue = defaultValue;
            this.current = defaultValue;
            target.put(key, this);
        }

        public T get() {
            return current;
        }

        public void set(T value) {
            this.current = value;
        }

        void parse(String raw) {
            current = defaultValue;
        }

        String format() {
            return String.valueOf(current);
        }

        public String key() {
            return key;
        }
    }

    public static final class IntValue extends Value<Integer> {
        private final int min;
        private final int max;

        IntValue(Map<String, Value<?>> target, String key, int def, int min, int max) {
            super(target, key, def);
            this.min = min;
            this.max = max;
        }

        @Override
        void parse(String raw) {
            try {
                int v = Integer.parseInt(raw.trim());
                set(Math.max(min, Math.min(max, v)));
            } catch (NumberFormatException ignored) {
            }
        }
    }

    public static final class DoubleValue extends Value<Double> {
        private final double min;
        private final double max;

        DoubleValue(Map<String, Value<?>> target, String key, double def, double min, double max) {
            super(target, key, def);
            this.min = min;
            this.max = max;
        }

        @Override
        void parse(String raw) {
            try {
                double v = Double.parseDouble(raw.trim());
                set(Math.max(min, Math.min(max, v)));
            } catch (NumberFormatException ignored) {
            }
        }
    }

    public static final class BooleanValue extends Value<Boolean> {
        BooleanValue(Map<String, Value<?>> target, String key, boolean def) {
            super(target, key, def);
        }

        @Override
        void parse(String raw) {
            String s = raw.trim().toLowerCase();
            if ("true".equals(s)) set(true);
            else if ("false".equals(s)) set(false);
        }
    }

    public static final IntValue GROWTH = new IntValue(SERVER_VALUES, "growthDays", 30, 1, 180);
    public static final IntValue HUNGER = new IntValue(SERVER_VALUES, "hungerIntervalTicks", 200, 20, 24000);
    public static final IntValue THIRST = new IntValue(SERVER_VALUES, "thirstIntervalTicks", 400, 20, 24000);
    public static final IntValue RADIUS = new IntValue(SERVER_VALUES, "feederRadius", Expansion.CONFIG.feederRadius(), 1, 32);
    public static final IntValue INCUBATION = new IntValue(SERVER_VALUES, "incubationTicks", Expansion.CONFIG.incubationTicks(), 20, 30000);
    public static final BooleanValue PROTECT = new BooleanValue(SERVER_VALUES, "protectOfflinePets", true);
    public static final DoubleValue DNA_YIELD = chance("fossilDnaChance", .125);
    public static final DoubleValue DNA = chance("dnaFailure", .15);
    public static final DoubleValue ARCH = chance("archaeologyFailure", .15);
    public static final DoubleValue WARM = chance("incubationFailure", .10);
    public static final DoubleValue COLD = chance("coldIncubationFailure", .18);
    public static final DoubleValue HYBRID = chance("hybridFailure", .20);
    public static final DoubleValue FOOD = chance("foodFailure", .10);

    private static DoubleValue chance(String key, double value) {
        return new DoubleValue(SERVER_VALUES, key, value, 0.0, 1.0);
    }

    public static final BooleanValue SOCIAL = new BooleanValue(SERVER_VALUES, "wildlife.social", true);
    public static final BooleanValue TERRITORIES = new BooleanValue(SERVER_VALUES, "wildlife.territories", true);
    public static final BooleanValue WILD_BREEDING = new BooleanValue(SERVER_VALUES, "wildlife.wildNests", true);
    public static final BooleanValue BREEDING = new BooleanValue(SERVER_VALUES, "wildlife.breeding", true);
    public static final IntValue BREED_COOLDOWN = new IntValue(SERVER_VALUES, "wildlife.breedingCooldownTicks", 24000, 1200, 240000);
    public static final IntValue HUNT = new IntValue(SERVER_VALUES, "wildlife.huntBelow", 70, 1, 100);
    public static final IntValue ERA_LIMIT = new IntValue(SERVER_VALUES, "wildlife.eraRecoveryLimit", 16, 0, 48);
    public static final IntValue WILDLIFE_RADIUS = new IntValue(SERVER_VALUES, "wildlife.senseRadius", 18, 8, 32);

    private static final BooleanValue MENU = new BooleanValue(CLIENT_VALUES, "customPanorama", true);
    private static final BooleanValue LOADING = new BooleanValue(CLIENT_VALUES, "customLoadingScreens", true);
    private static final BooleanValue HUD = new BooleanValue(CLIENT_VALUES, "creatureBars", true);

    public static boolean panorama() { return loaded && MENU.get(); }
    public static boolean loading() { return loaded && LOADING.get(); }
    public static boolean bars() { return loaded && HUD.get(); }

    public static void register() {
        Path dir = FabricLoader.getInstance().getConfigDir();
        loadOrWrite(dir.resolve("dinoworld-server.toml"), SERVER_VALUES);
        loadOrWrite(dir.resolve("dinoworld-client.toml"), CLIENT_VALUES);
        loaded = true;
    }

    private static void loadOrWrite(Path file, Map<String, Value<?>> values) {
        try {
            if (Files.exists(file)) {
                String section = "";
                for (String line : Files.readAllLines(file, StandardCharsets.UTF_8)) {
                    String trimmed = line.trim();
                    if (trimmed.isEmpty() || trimmed.startsWith("#")) continue;
                    if (trimmed.startsWith("[") && trimmed.endsWith("]")) {
                        section = trimmed.substring(1, trimmed.length() - 1).trim();
                        continue;
                    }
                    int eq = trimmed.indexOf('=');
                    if (eq <= 0) continue;
                    String k = trimmed.substring(0, eq).trim();
                    String v = trimmed.substring(eq + 1).trim();
                    int comment = v.indexOf('#');
                    if (comment >= 0) v = v.substring(0, comment).trim();
                    String fullKey = section.isEmpty() ? k : section + "." + k;
                    Value<?> entry = values.get(fullKey);
                    if (entry != null) entry.parse(v);
                }
            }
            Files.createDirectories(file.getParent());
            StringBuilder out = new StringBuilder();
            String lastSection = "";
            for (Value<?> entry : values.values()) {
                int dot = entry.key().lastIndexOf('.');
                String section = dot >= 0 ? entry.key().substring(0, dot) : "";
                String key = dot >= 0 ? entry.key().substring(dot + 1) : entry.key();
                if (!section.equals(lastSection)) {
                    if (!lastSection.isEmpty() || out.length() > 0) out.append('\n');
                    if (!section.isEmpty()) out.append('[').append(section).append("]\n");
                    lastSection = section;
                }
                out.append(key).append(" = ").append(entry.format()).append('\n');
            }
            Files.writeString(file, out.toString(), StandardCharsets.UTF_8);
        } catch (IOException e) {
            LOG.warn("Could not read/write config {}: {}", file, e.getMessage());
        }
    }
}
