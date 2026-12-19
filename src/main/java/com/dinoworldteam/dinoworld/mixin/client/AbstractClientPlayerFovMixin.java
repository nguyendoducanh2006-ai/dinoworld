package com.dinoworldteam.dinoworld.mixin.client;

import com.dinoworldteam.dinoworld.client.DinoGunClient;
import net.minecraft.client.player.AbstractClientPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(AbstractClientPlayer.class)
public abstract class AbstractClientPlayerFovMixin {
    @Inject(method = "getFieldOfViewModifier", at = @At("RETURN"), cancellable = true)
    private void dinoworld$adjustGunScopeFov(CallbackInfoReturnable<Float> cir) {
        cir.setReturnValue(DinoGunClient.adjustFovModifier(cir.getReturnValue()));
    }
}
