package com.dinoworldteam.dinoworld.mixin.client;

import com.dinoworldteam.dinoworld.client.LocalSession;
import net.minecraft.client.multiplayer.ClientLevel;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ClientLevel.class)
public abstract class LocalDisconnectMixin {
    @Inject(method = "disconnect", at = @At("HEAD"))
    private void dinoworld$finishLocalWrites(CallbackInfo ci) {
        LocalSession.finishWrites((ClientLevel)(Object)this);
    }
}
