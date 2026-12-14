package com.dinoworldteam.dinoworld.mixin.client;

import com.dinoworldteam.dinoworld.client.DinoMenuBackdrop;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Screen.class)
public abstract class ScreenBackgroundMixin {
    // Draw after vanilla's background, before the screen draws its widgets.
    @Inject(method = "renderBackground", at = @At("TAIL"))
    private void dinoworld$drawBackground(GuiGraphics graphics, int mouseX, int mouseY,
                                          float partialTick, CallbackInfo ci) {
        DinoMenuBackdrop.renderScreenBackground((Screen) (Object) this, graphics);
    }
}
