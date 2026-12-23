package com.dinoworldteam.dinoworld.registry;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner;
import java.util.List;
import java.util.function.Supplier;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.*;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.context.UseOnContext;
public final class IncubationItem extends Item {
    private final Supplier<EntityType<Dinosaur>> type;
    IncubationItem(Supplier<EntityType<Dinosaur>> type){super(new Properties());this.type=type;}
    @Override public InteractionResult useOn(UseOnContext ctx){
        if(ctx.getPlayer()!=null)ctx.getPlayer().displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.incubator_required"),true);
        return InteractionResult.FAIL;
    }
    @Override public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
        var tag = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
        String variant = tag.getString("dw_egg_variant");
        if (!variant.isEmpty() && !WildVariantsAndScanner.VARIANT_NORMAL.equals(variant)) {
            tooltip.add(Component.translatable("tooltip.dinoworld.egg_variant",
                    Component.translatable("survey.dinoworld." + variant)).withStyle(ChatFormatting.GOLD));
        }
        if (tag.getBoolean("dw_egg_rare_morph")) {
            tooltip.add(Component.translatable("tooltip.dinoworld.egg_rare_morph").withStyle(ChatFormatting.LIGHT_PURPLE));
        }
    }
}
