package com.dinoworldteam.dinoworld.gameplay;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.Entity;

public final class DinoPersistentData {
    public static final String PERSISTED_NBT_TAG = "PlayerPersisted";

    private DinoPersistentData() {}

    public static CompoundTag get(Entity entity) {
        return ((DinoPersistentDataHolder) entity).dinoworld$getPersistentData();
    }
}
