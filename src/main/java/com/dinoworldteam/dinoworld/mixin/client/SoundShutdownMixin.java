package com.dinoworldteam.dinoworld.mixin.client;

import net.minecraft.client.sounds.SoundEngine;
import net.minecraft.client.sounds.SoundEngineExecutor;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(SoundEngine.class)
public abstract class SoundShutdownMixin {
    @Shadow @Final private SoundEngineExecutor executor;

    // Vanilla queues Channel.stop on the audio worker, then releases the same
    // OpenAL sources on the calling thread. Drain those stops before release.
    @Inject(method = "stopAll", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/sounds/ChannelAccess;clear()V"))
    private void dinoworld$finishStopsBeforeRelease(CallbackInfo ci) {
        executor.executeBlocking(() -> {});
    }
}
