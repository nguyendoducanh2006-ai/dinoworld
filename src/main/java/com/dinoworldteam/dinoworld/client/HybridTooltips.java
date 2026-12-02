package com.dinoworldteam.dinoworld.client;
import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.*;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
@EventBusSubscriber(modid=DinoWorld.ID,value=Dist.CLIENT)
public final class HybridTooltips {
    private static final Map<Item,Species.Hybrid> hybrids=new HashMap<>();
    @SubscribeEvent public static void tooltip(ItemTooltipEvent event){
        if(hybrids.isEmpty()) for(var e:DinoRegistry.ENTRIES){
            var h=e.species().hybrid();
            if(h!=null) for(var item:List.of(e.dna().get(),e.embryo().get(),e.egg().get(),e.naturalEgg().get())) hybrids.put(item,h);
        }
        var item=event.getItemStack().getItem();
        if(item==DinoRegistry.SPLICER.get().asItem())event.getToolTip().add(Component.translatable("tooltip.dinoworld.splicer"));
        var h=hybrids.get(item);if(h==null)return;
        int color=switch(h.tier()){case "super_rare"->0xffda42;case "legendary"->0xba72ff;case "tournament_hybrid"->0x36dbc3;default->0xff5e3a;};
        event.getToolTip().add(Component.translatable("tooltip.dinoworld.hybrid",
            Component.translatable("entity.dinoworld."+h.parents().getFirst()),Component.translatable("entity.dinoworld."+h.parents().getLast())).withColor(color));
    }
}