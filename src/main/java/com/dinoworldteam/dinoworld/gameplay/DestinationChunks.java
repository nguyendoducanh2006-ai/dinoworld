package com.dinoworldteam.dinoworld.gameplay;

import java.util.Comparator;
import java.util.Optional;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.level.ChunkPos;

/** Request generation without blocking the server thread. Only called on that thread. */
final class DestinationChunks {
    // FULL, not ticking. Requests from overlapping portals coalesce and expire after use.
    private static final TicketType<ChunkPos> WARMUP =
            TicketType.create("dinoworld_destination", Comparator.comparingLong(ChunkPos::toLong), 100);

    private DestinationChunks() {}

    // Poll an existing ticket without refreshing it or generating more chunks.
    static boolean loadedAround(ServerLevel level, BlockPos center, int radius) {
        var source=level.getChunkSource();
        for (int x=(center.getX()-radius)>>4; x<=((center.getX()+radius)>>4); x++)
            for (int z=(center.getZ()-radius)>>4; z<=((center.getZ()+radius)>>4); z++)
                if (source.getChunkNow(x,z)==null) return false;
        return true;
    }

    static boolean around(ServerLevel level, BlockPos center, int radius) {
        return ready(level, center.getX() - radius, center.getZ() - radius,
                center.getX() + radius, center.getZ() + radius);
    }

    static boolean ready(ServerLevel level, int minX, int minZ, int maxX, int maxZ) {
        var source = level.getChunkSource();
        // Protect already loaded chunks while slower neighbours finish. Do not refresh
        // every ticket on every collision with the six blocks of a portal.
        boolean refresh = level.getServer().getTickCount() % 40 == 0;
        boolean ready = true;
        for (int x = minX >> 4; x <= maxX >> 4; x++) {
            for (int z = minZ >> 4; z <= maxZ >> 4; z++) {
                boolean loaded = source.getChunkNow(x, z) != null;
                if (!loaded || refresh) {
                    ChunkPos chunk = new ChunkPos(x, z);
                    source.addRegionTicket(WARMUP, chunk, 0, chunk);
                }
                ready &= loaded;
            }
        }
        return ready;
    }

    static boolean isSafe(ServerLevel world, BlockPos pos) {
        if (world.isOutsideBuildHeight(pos.above()) || world.isOutsideBuildHeight(pos.below())
                || !world.getWorldBorder().isWithinBounds(pos)) return false;
        var chunk = world.getChunkSource().getChunkNow(pos.getX() >> 4, pos.getZ() >> 4);
        if (chunk == null) return false;
        var floor = chunk.getBlockState(pos.below());
        return chunk.getBlockState(pos).isAir() && chunk.getBlockState(pos.above()).isAir()
                && floor.isFaceSturdy(world, pos.below(), Direction.UP) && floor.getFluidState().isEmpty()
                && !floor.is(Blocks.MAGMA_BLOCK) && !floor.is(Blocks.CAMPFIRE)
                && !floor.is(Blocks.SOUL_CAMPFIRE) && !floor.is(Blocks.CACTUS)
                && !floor.is(Blocks.POWDER_SNOW) && !floor.is(Blocks.POINTED_DRIPSTONE);
    }

    static Optional<BlockPos> findLanding(ServerLevel world, BlockPos near, int radius, int vertical) {
        return BlockPos.findClosestMatch(near, radius, vertical, p -> isSafe(world, p)).map(BlockPos::immutable);
    }

    static Optional<BlockPos> landingFor(ServerPlayer player, ServerLevel target, BlockPos near, int radius, int vertical) {
        if (!around(target, near, radius)) {
            waiting(player);
            return Optional.empty();
        }
        var destination = findLanding(target, near, radius, vertical);
        if (destination.isEmpty()) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_safe_exit"), true);
            player.setPortalCooldown(40);
        }
        return destination;
    }

    static void waiting(ServerPlayer player) {
        if (player.getServer().getTickCount() % 20 == 0) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.portal_preparing"), true);
        }
    }
}
