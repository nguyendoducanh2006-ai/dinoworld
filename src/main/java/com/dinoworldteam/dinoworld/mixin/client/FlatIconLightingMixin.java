package com.dinoworldteam.dinoworld.mixin.client;

import com.dinoworldteam.dinoworld.client.InventoryIcons;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

@Mixin(GuiGraphics.class)
public abstract class FlatIconLightingMixin {
    // Select the sprite before vanilla chooses depth and flat vs block lighting.
    @ModifyVariable(method = "renderItem(Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/world/level/Level;Lnet/minecraft/world/item/ItemStack;IIII)V",
            at = @At("STORE"), ordinal = 0)
    private BakedModel dinoworld$flatIcon(BakedModel original, LivingEntity entity, Level level, ItemStack stack) {
        return InventoryIcons.forGui(stack, original);
    }
}
