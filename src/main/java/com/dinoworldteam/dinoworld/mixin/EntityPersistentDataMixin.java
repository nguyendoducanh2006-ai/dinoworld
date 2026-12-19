package com.dinoworldteam.dinoworld.mixin;

import com.dinoworldteam.dinoworld.gameplay.DinoPersistentDataHolder;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Entity.class)
public abstract class EntityPersistentDataMixin implements DinoPersistentDataHolder {
    @Unique
    private CompoundTag dinoworld$persistentData;

    @Override
    public CompoundTag dinoworld$getPersistentData() {
        if (this.dinoworld$persistentData == null) {
            this.dinoworld$persistentData = new CompoundTag();
        }
        return this.dinoworld$persistentData;
    }

    @Inject(method = "saveWithoutId", at = @At("HEAD"))
    private void dinoworld$savePersistentData(CompoundTag tag, CallbackInfoReturnable<CompoundTag> cir) {
        if (this.dinoworld$persistentData != null && !this.dinoworld$persistentData.isEmpty()) {
            tag.put("DinoWorldData", this.dinoworld$persistentData.copy());
        }
    }

    @Inject(method = "load", at = @At("HEAD"))
    private void dinoworld$loadPersistentData(CompoundTag tag, CallbackInfo ci) {
        if (tag.contains("DinoWorldData", Tag.TAG_COMPOUND)) {
            this.dinoworld$persistentData = tag.getCompound("DinoWorldData").copy();
        } else if (tag.contains("NeoForgeData", Tag.TAG_COMPOUND)) {
            this.dinoworld$persistentData = tag.getCompound("NeoForgeData").copy();
        }
    }
}
