package com.dinoworldteam.dinoworld.mixin;

import it.unimi.dsi.fastutil.longs.Long2ObjectLinkedOpenHashMap;
import net.minecraft.server.level.ChunkHolder;
import net.minecraft.server.level.ChunkMap;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ChunkMap.class)
public abstract class ChunkUnloadMixin {
    @Shadow @Final private Long2ObjectLinkedOpenHashMap<ChunkHolder> pendingUnloads;

    // A ticket can reclaim a holder before its queued save callback runs.
    // On 1.21.1 the callback retries before checking ownership. With a completed
    // save future and new generation references, shutdown drains that retry loop
    // forever. Leave all saves and retries for genuinely pending holders intact.
    @Inject(method = "scheduleUnload", at = @At("HEAD"), cancellable = true)
    private void dinoworld$skipReclaimedUnload(long key, ChunkHolder holder, CallbackInfo ci) {
        if (pendingUnloads.get(key) != holder) {
            ci.cancel();
        }
    }
}
