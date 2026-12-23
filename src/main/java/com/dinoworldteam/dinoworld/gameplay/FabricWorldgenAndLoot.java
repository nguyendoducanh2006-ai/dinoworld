package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.Predicate;
import java.util.stream.Stream;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectionContext;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.loot.v3.LootTableEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;
import net.minecraft.world.level.storage.loot.LootPool;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.entries.NestedLootTable;
import net.minecraft.world.level.storage.loot.providers.number.ConstantValue;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class FabricWorldgenAndLoot {
    private static final Logger LOG = LoggerFactory.getLogger("DinoWorld");
    private static final ResourceKey<LootTable> ANCIENT_CITY = ResourceKey.create(
            Registries.LOOT_TABLE, ResourceLocation.withDefaultNamespace("chests/ancient_city"));
    private static final ResourceKey<LootTable> END_CITY = ResourceKey.create(
            Registries.LOOT_TABLE, ResourceLocation.withDefaultNamespace("chests/end_city_treasure"));
    private static final ResourceKey<LootTable> ANCIENT_CITY_VAULT = ResourceKey.create(
            Registries.LOOT_TABLE, DinoWorld.id("chests/ancient_city_hybrid_vault"));
    private static final ResourceKey<LootTable> TIME_MACHINE_LOOT = ResourceKey.create(
            Registries.LOOT_TABLE, DinoWorld.id("chests/time_machine"));
    private static final ResourceKey<LootTable> VANILLA_PALEO_FINDS = ResourceKey.create(
            Registries.LOOT_TABLE, DinoWorld.id("chests/vanilla_paleo_finds"));
    private static final java.util.Set<ResourceKey<LootTable>> EARLY_VANILLA_CHESTS = java.util.Set.of(
            ResourceKey.create(Registries.LOOT_TABLE, ResourceLocation.withDefaultNamespace("chests/simple_dungeon")),
            ResourceKey.create(Registries.LOOT_TABLE, ResourceLocation.withDefaultNamespace("chests/abandoned_mineshaft")),
            ResourceKey.create(Registries.LOOT_TABLE, ResourceLocation.withDefaultNamespace("chests/desert_pyramid")),
            ResourceKey.create(Registries.LOOT_TABLE, ResourceLocation.withDefaultNamespace("chests/jungle_temple")),
            ResourceKey.create(Registries.LOOT_TABLE, ResourceLocation.withDefaultNamespace("chests/igloo_chest"))
    );

    private FabricWorldgenAndLoot() {}

    public static void register() {
        registerBiomeModifiers();
        registerLootModifiers();
    }

    private static void registerBiomeModifiers() {
        var containerOpt = FabricLoader.getInstance().getModContainer(DinoWorld.ID);
        if (containerOpt.isEmpty()) return;
        var dirOpt = containerOpt.get().findPath("data/dinoworld/neoforge/biome_modifier");
        if (dirOpt.isEmpty()) {
            LOG.warn("Missing biome_modifier directory in mod resources");
            return;
        }
        Path dir = dirOpt.get();
        int spawns = 0;
        int features = 0;
        try (Stream<Path> files = Files.list(dir)) {
            for (Path file : files.filter(p -> p.toString().endsWith(".json")).sorted().toList()) {
                String text = Files.readString(file, StandardCharsets.UTF_8);
                JsonObject obj = JsonParser.parseString(text).getAsJsonObject();
                String type = obj.get("type").getAsString();
                Predicate<BiomeSelectionContext> selector = parseBiomes(obj.get("biomes"));
                if ("neoforge:add_spawns".equals(type)) {
                    JsonElement spawnersEl = obj.get("spawners");
                    if (spawnersEl.isJsonArray()) {
                        for (JsonElement s : spawnersEl.getAsJsonArray()) {
                            applySpawn(selector, s.getAsJsonObject());
                            spawns++;
                        }
                    } else {
                        applySpawn(selector, spawnersEl.getAsJsonObject());
                        spawns++;
                    }
                } else if ("neoforge:add_features".equals(type)) {
                    GenerationStep.Decoration step = GenerationStep.Decoration.valueOf(
                            obj.get("step").getAsString().toUpperCase(Locale.ROOT));
                    JsonElement featEl = obj.get("features");
                    if (featEl.isJsonArray()) {
                        for (JsonElement f : featEl.getAsJsonArray()) {
                            applyFeature(selector, step, f.getAsString());
                            features++;
                        }
                    } else {
                        applyFeature(selector, step, featEl.getAsString());
                        features++;
                    }
                }
            }
        } catch (IOException e) {
            LOG.error("Failed reading biome modifiers from {}", dir, e);
        }
        LOG.info("Applied {} Fabric biome spawn modifiers and {} feature modifiers", spawns, features);
    }

    private static Predicate<BiomeSelectionContext> parseBiomes(JsonElement el) {
        if (el.isJsonPrimitive()) {
            String raw = el.getAsString();
            if (raw.startsWith("#")) {
                TagKey<Biome> tag = TagKey.create(Registries.BIOME, ResourceLocation.parse(raw.substring(1)));
                return BiomeSelectors.tag(tag);
            }
            return BiomeSelectors.includeByKey(ResourceKey.create(Registries.BIOME, ResourceLocation.parse(raw)));
        }
        JsonArray arr = el.getAsJsonArray();
        List<ResourceKey<Biome>> keys = new ArrayList<>();
        List<TagKey<Biome>> tags = new ArrayList<>();
        for (JsonElement item : arr) {
            String raw = item.getAsString();
            if (raw.startsWith("#")) {
                tags.add(TagKey.create(Registries.BIOME, ResourceLocation.parse(raw.substring(1))));
            } else {
                keys.add(ResourceKey.create(Registries.BIOME, ResourceLocation.parse(raw)));
            }
        }
        Predicate<BiomeSelectionContext> result = ctx -> false;
        if (!keys.isEmpty()) {
            result = result.or(BiomeSelectors.includeByKey(keys));
        }
        for (TagKey<Biome> tag : tags) {
            result = result.or(BiomeSelectors.tag(tag));
        }
        return result;
    }

    private static void applySpawn(Predicate<BiomeSelectionContext> selector, JsonObject spawner) {
        ResourceLocation entityId = ResourceLocation.parse(spawner.get("type").getAsString());
        EntityType<?> type = BuiltInRegistries.ENTITY_TYPE.get(entityId);
        int weight = spawner.get("weight").getAsInt();
        int minCount = spawner.get("minCount").getAsInt();
        int maxCount = spawner.get("maxCount").getAsInt();
        BiomeModifications.addSpawn(selector, type.getCategory(), type, weight, minCount, maxCount);
    }

    private static void applyFeature(Predicate<BiomeSelectionContext> selector, GenerationStep.Decoration step, String id) {
        ResourceKey<PlacedFeature> key = ResourceKey.create(Registries.PLACED_FEATURE, ResourceLocation.parse(id));
        BiomeModifications.addFeature(selector, step, key);
    }

    private static void registerLootModifiers() {
        LootTableEvents.MODIFY.register((key, tableBuilder, source, registries) -> {
            if (!source.isBuiltin()) return;
            if (ANCIENT_CITY.equals(key)) {
                tableBuilder.pool(LootPool.lootPool()
                        .setRolls(ConstantValue.exactly(1))
                        .add(NestedLootTable.lootTableReference(ANCIENT_CITY_VAULT))
                        .build());
            } else if (END_CITY.equals(key)) {
                tableBuilder.pool(LootPool.lootPool()
                        .setRolls(ConstantValue.exactly(1))
                        .add(NestedLootTable.lootTableReference(TIME_MACHINE_LOOT))
                        .build());
            } else if (EARLY_VANILLA_CHESTS.contains(key)) {
                tableBuilder.pool(LootPool.lootPool()
                        .setRolls(ConstantValue.exactly(1))
                        .add(NestedLootTable.lootTableReference(VANILLA_PALEO_FINDS))
                        .build());
            }
        });
    }
}
