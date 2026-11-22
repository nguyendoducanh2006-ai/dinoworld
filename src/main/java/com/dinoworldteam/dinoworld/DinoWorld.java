package com.dinoworldteam.dinoworld;

import com.dinoworldteam.dinoworld.datagen.SpeciesData;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;

@Mod(DinoWorld.ID)
public final class DinoWorld {
    public static final String ID = "dinoworld";

    public DinoWorld(IEventBus bus) {
        DinoRegistry.register(bus);
        bus.addListener(SpeciesData::gather);
    }

    public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(ID, path);
    }
}
