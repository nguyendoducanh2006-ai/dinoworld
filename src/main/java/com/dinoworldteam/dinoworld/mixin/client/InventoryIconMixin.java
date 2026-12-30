package com.dinoworldteam.dinoworld.mixin.client;

import com.dinoworldteam.dinoworld.client.InventoryIcons;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

@Mixin(ItemRenderer.class)
public abstract class InventoryIconMixin {
    @ModifyVariable(method = "render", at = @At("HEAD"), argsOnly = true, ordinal = 0)
    private BakedModel dinoworld$inventoryIcon(BakedModel original, ItemStack stack, ItemDisplayContext context) {
        // Some modded menus bypass GuiGraphics and submit a 3D model directly.
        return context == ItemDisplayContext.GUI && !stack.isEmpty() && original.isGui3d()
                ? InventoryIcons.forGui(stack, original) : original;
    }
}
