package com.dinoworldteam.dinoworld.mixin.client;

import com.dinoworldteam.dinoworld.client.DinoGunClient;
import net.minecraft.client.Minecraft;
import net.minecraft.world.InteractionHand;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Minecraft.class)
public abstract class MinecraftGunInputMixin {
    @Inject(method = "startAttack", at = @At("HEAD"), cancellable = true)
    private void dinoworld$interceptGunAttack(CallbackInfoReturnable<Boolean> cir) {
        if (DinoGunClient.handleAttackInput()) {
            cir.setReturnValue(false);
        }
    }

    @Inject(method = "startUseItem", at = @At("HEAD"), cancellable = true)
    private void dinoworld$interceptGunUse(CallbackInfo ci) {
        if (DinoGunClient.handleUseInput(InteractionHand.MAIN_HAND)) {
            ci.cancel();
        }
    }
}
