package com.dinoworldteam.dinoworld.registry;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.entity.*;
import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.DeferredSpawnEggItem;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class DinoRegistry {
    private static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, DinoWorld.ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(DinoWorld.ID);
    public record Entry(Species species, DeferredHolder<EntityType<?>, EntityType<Dinosaur>> type,
                        DeferredItem<DeferredSpawnEggItem> egg) {}
    public static final List<Entry> ENTRIES = Species.load().stream().map(DinoRegistry::define).toList();

    private static Entry define(Species species) {
        EntityType.EntityFactory<Dinosaur> factory = switch (species.archetype()) {
            case "predatory_theropod" -> (type, level) -> new Theropod(type, level, species);
            case "large_herbivore", "defensive_herbivore" -> (type, level) -> new LargeHerbivore(type, level, species);
            default -> throw new IllegalArgumentException("Unsupported archetype: " + species.archetype());
        };
        var type = TYPES.register(species.id(), () -> EntityType.Builder.of(factory, MobCategory.CREATURE)
                .sized(species.width(), species.height()).clientTrackingRange(10)
                .build(DinoWorld.id(species.id()).toString()));
        var egg = ITEMS.register(species.id() + "_spawn_egg", () -> new DeferredSpawnEggItem(type,
                Integer.parseInt(species.eggBase(), 16), Integer.parseInt(species.eggSpots(), 16), new Item.Properties()));
        return new Entry(species, type, egg);
    }

    public static void register(IEventBus bus) {
        TYPES.register(bus);
        ITEMS.register(bus);
        bus.addListener(DinoRegistry::attributes);
        bus.addListener(DinoRegistry::creativeTab);
    }

    private static void attributes(EntityAttributeCreationEvent event) {
        ENTRIES.forEach(entry -> event.put(entry.type().get(), Dinosaur.attributes(entry.species())));
    }

    private static void creativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() == CreativeModeTabs.SPAWN_EGGS) {
            ENTRIES.forEach(entry -> event.accept(entry.egg().get()));
        }
    }
}
