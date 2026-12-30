package com.dinoworldteam.dinoworld.client;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.Objects;
import java.util.stream.Collectors;

import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ModelEvent;

// Cache identifiers only. Resource reloads replace the baked models.
@EventBusSubscriber(modid = "dinoworld", value = Dist.CLIENT)
public final class InventoryIcons {
    private static final Map<ResourceLocation, ModelResourceLocation> MODELS = loadIds();

    private InventoryIcons() {}

    private static Map<ResourceLocation, ModelResourceLocation> loadIds() {
        var stream = Objects.requireNonNull(InventoryIcons.class.getResourceAsStream("/dinoworld-inventory.txt"));
        try (var reader = new BufferedReader(new InputStreamReader(stream, StandardCharsets.UTF_8))) {
            return reader.lines().filter(s -> !s.isBlank()).collect(Collectors.toUnmodifiableMap(
                    id -> ResourceLocation.fromNamespaceAndPath("dinoworld", id),
                    id -> ModelResourceLocation.standalone(ResourceLocation.fromNamespaceAndPath("dinoworld", "item/inventory/" + id))));
        } catch (IOException ex) {
            throw new UncheckedIOException(ex);
        }
    }

    @SubscribeEvent
    public static void register(ModelEvent.RegisterAdditional event) {
        MODELS.values().forEach(event::register);
    }

    public static BakedModel forGui(ItemStack stack, BakedModel original) {
        var modelId = MODELS.get(BuiltInRegistries.ITEM.getKey(stack.getItem()));
        if (modelId == null) return original;
        var manager = Minecraft.getInstance().getModelManager();
        var icon = manager.getModel(modelId);
        return icon == null || icon == manager.getMissingModel() ? original : icon;
    }
}
