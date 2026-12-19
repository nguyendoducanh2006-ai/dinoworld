package com.dinoworldteam.dinoworld.gameplay;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

public record LabMenuData(BlockPos pos, String machine) {
    public static final StreamCodec<RegistryFriendlyByteBuf, LabMenuData> STREAM_CODEC = StreamCodec.composite(
            BlockPos.STREAM_CODEC, LabMenuData::pos,
            ByteBufCodecs.stringUtf8(64), LabMenuData::machine,
            LabMenuData::new
    );
}
