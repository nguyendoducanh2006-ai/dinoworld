package com.dinoworldteam.dinoworld.mixin;

import com.dinoworldteam.dinoworld.gameplay.HybridChamber;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.chunk.ChunkAccess;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ChunkAccess.class)
public abstract class HybridChamberChunkMixin {
    @Shadow @Final protected Map<BlockPos, CompoundTag> pendingBlockEntities;

    // 1.21.1 infers hasBlockEntity from the block class, not the half property.
    // Both worldgen and packed chunk loads pass deferred records through this method.
    @Inject(method = "setBlockEntityNbt", at = @At("TAIL"))
    private void dinoworld$discardUpperChamberPlaceholder(CompoundTag tag, CallbackInfo ci) {
        if (!"DUMMY".equals(tag.getString("id"))) return;
        BlockPos pos = BlockEntity.getPosFromTag(tag);
        var state = ((ChunkAccess) (Object) this).getBlockState(pos);
        if (state.getBlock() instanceof HybridChamber && state.getValue(HybridChamber.HALF) == DoubleBlockHalf.UPPER) {
            pendingBlockEntities.remove(pos, tag);
        }
    }
}
