package com.dinoworldteam.dinoworld.mixin.client;
import com.dinoworldteam.dinoworld.gameplay.DinoConfig;

import com.dinoworldteam.dinoworld.client.DinoMenuBackdrop;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.PanoramaRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(PanoramaRenderer.class)
public abstract class PanoramaRendererMixin {
    @Inject(method = "render", at = @At("HEAD"), cancellable = true)
    private void dinoworld$renderBackdrop(GuiGraphics graphics, int width, int height, float fade, float partialTick, CallbackInfo ci) {
        if (!DinoConfig.panorama()) return;
        DinoMenuBackdrop.renderAnimatedBackdrop(graphics, width, height, fade, false);
        RenderSystem.disableDepthTest();
        ci.cancel();
    }
}
