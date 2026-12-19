package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.*;
import net.fabricmc.fabric.api.client.item.v1.ItemTooltipCallback;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

public final class HybridTooltips {
    private static final Map<Item, Species.Hybrid> hybrids = new HashMap<>();

    public static void register() {
        ItemTooltipCallback.EVENT.register(HybridTooltips::tooltip);
    }

    public static void tooltip(ItemStack stack, Item.TooltipContext ctx, TooltipFlag flag, List<Component> lines) {
        if (hybrids.isEmpty()) {
            for (var e : DinoRegistry.ENTRIES) {
                var h = e.species().hybrid();
                if (h != null) {
                    for (var item : List.of(e.dna().get(), e.embryo().get(), e.egg().get(), e.naturalEgg().get())) {
                        hybrids.put(item, h);
                    }
                }
            }
        }
        var item = stack.getItem();
        if (item == DinoRegistry.SPLICER.get().asItem()) {
            lines.add(Component.translatable("tooltip.dinoworld.splicer"));
        }
        var h = hybrids.get(item);
        if (h == null) return;
        int color = switch (h.tier()) {
            case "super_rare" -> 0xffda42;
            case "legendary" -> 0xba72ff;
            case "tournament_hybrid" -> 0x36dbc3;
            default -> 0xff5e3a;
        };
        lines.add(Component.translatable("tooltip.dinoworld.hybrid",
                Component.translatable("entity.dinoworld." + h.parents().getFirst()),
                Component.translatable("entity.dinoworld." + h.parents().getLast())).withColor(color));
    }
}
