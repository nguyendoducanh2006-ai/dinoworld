package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.test.GameTestPlayers;
import java.util.function.Consumer;
import java.util.concurrent.CompletableFuture;
import net.minecraft.server.level.ChunkHolder;
import net.minecraft.server.level.ChunkMap;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("dinoworld")
@PrefixGameTestTemplate(false)
public class PortalSafetyGameTests {
    @GameTest(template = "empty")
    public static void staleUnloadCannotReschedule(GameTestHelper t) throws ReflectiveOperationException {
        var level=t.getLevel();
        var map=level.getChunkSource().chunkMap;
        var pos=new ChunkPos(t.absolutePos(BlockPos.ZERO));
        // Reproduce a retry after the holder left pendingUnloads and generation
        // restarted. Use a detached holder so the test cannot unload a real chunk.
        class ReactivatedHolder extends ChunkHolder {
            int scheduled;
            ReactivatedHolder(ChunkPos at) {
                super(at,33,t.getLevel(),t.getLevel().getChunkSource().getLightEngine(),
                        (key,oldLevel,newLevel,listener)->{},map);
            }
            @Override public CompletableFuture<?> getSaveSyncFuture(){
                scheduled++;
                return super.getSaveSyncFuture();
            }
        }
        var holder=new ReactivatedHolder(pos);
        var retry=ChunkMap.class.getDeclaredMethod("scheduleUnload",long.class,ChunkHolder.class);
        retry.setAccessible(true);
        holder.increaseGenerationRefCount();
        try {
            t.assertTrue(!holder.isReadyForSaving(),"Generation must hold the chunk");
            retry.invoke(map,pos.toLong(),holder);
            t.assertTrue(holder.scheduled==0,"Stale unload queued another completed future");
        } finally {
            holder.decreaseGenerationRefCount();
        }
        t.succeed();
    }

    @GameTest(template = "empty")
    public static void cancelledBossSpawnCanRetry(GameTestHelper t) {
        var world = t.getLevel();
        var pos = t.absolutePos(new BlockPos(3, 2, 3));
        var hub = new DeepDarkRealm.Hub();
        var key = new ItemStack(Expansion.item("deep_dark_portal_key"));
        Consumer<EntityJoinLevelEvent> cancel = event -> {
            if (event.getLevel() == world && event.getEntity() instanceof SculkSovereignBoss boss
                    && boss.blockPosition().equals(pos)) event.setCanceled(true);
        };
        NeoForge.EVENT_BUS.addListener(EntityJoinLevelEvent.class, cancel);
        try {
            t.assertTrue(!hub.spawnBoss(world, pos) && !hub.bossSpawned, "Cancelled spawn must remain retryable");
            t.assertTrue(!EndgameBossGear.summonWithKey(world, pos, key, false) && key.getCount() == 1,
                    "Do not consume a key on failed summon");
        } finally {
            NeoForge.EVENT_BUS.unregister(cancel);
        }
        t.assertTrue(!hub.spawnBoss(world, pos), "Wait before retrying");
        t.runAfterDelay(41, () -> {
            t.assertTrue(hub.spawnBoss(world, pos) && hub.bossSpawned, "Spawn after cancellation");
            t.assertTrue(hub.spawnBoss(world, pos), "Already spawned");
            var bosses = world.getEntitiesOfClass(SculkSovereignBoss.class, new net.minecraft.world.phys.AABB(pos));
            t.assertTrue(bosses.size() == 1, "Retry should produce exactly one boss");
            bosses.getFirst().discard();
            t.succeed();
        });
    }

    @GameTest(batch = "eraTravel", template = "empty", timeoutTicks = 60000)
    public static void coldReturnWaitsForChunk(GameTestHelper t) {
        var world = t.getLevel();
        var player = GameTestPlayers.creative(t);
        var home = t.absolutePos(new BlockPos(3, 2, 3));
        int x = (home.getX() >> 4) + (home.getX() > 0 ? -40 : 40);
        int z = home.getZ() >> 4;
        var chunks = world.getChunkSource();
        // Choose a cold chunk even on a reused test world.
        for (int i = 0; i < 64 && chunks.getChunkNow(x, z) != null; i++) z++;
        t.assertTrue(chunks.getChunkNow(x, z) == null, "Expected an unloaded destination");
        var target = new BlockPos(x * 16 + 8, home.getY(), z * 16 + 8);
        var before = player.serverLevel();
        player.setPortalCooldown(0);
        t.assertTrue(DestinationChunks.landingFor(player, world, target, 5, 4).isEmpty(),
                "Cold return must wait");
        t.assertTrue(chunks.getChunkNow(x, z) == null && !player.isOnPortalCooldown(),
                "Do not synchronously generate a cold destination or reject it as unsafe");
        t.startSequence().thenWaitUntil(() -> {
            t.assertTrue(DestinationChunks.around(world, target, 5), "Waiting for destination");
        }).thenExecute(() -> {
            t.assertTrue(player.serverLevel() == before, "Warmup alone must not teleport a player");
            var surface = world.getHeightmapPos(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, target);
            t.assertTrue(DestinationChunks.landingFor(player, world, surface, 5, 4).isPresent(),
                    "Ready chunk must allow a safe return");
        }).thenSucceed();
    }

    @GameTest(template = "empty")
    public static void portalRejectsUnsafeReturn(GameTestHelper t) {
        var w = t.getLevel();
        var pos = t.absolutePos(new BlockPos(3, 3, 3));
        w.setBlockAndUpdate(pos, Blocks.AIR.defaultBlockState());
        w.setBlockAndUpdate(pos.above(), Blocks.AIR.defaultBlockState());
        for (var floor : new net.minecraft.world.level.block.Block[]{Blocks.MAGMA_BLOCK, Blocks.LAVA, Blocks.CACTUS, Blocks.POWDER_SNOW}) {
            w.setBlock(pos.below(), floor.defaultBlockState(), 2);
            t.assertTrue(DestinationChunks.findLanding(w, pos, 0, 0).isEmpty(), "Unsafe floor " + floor);
        }
        w.setBlockAndUpdate(pos.below(), Blocks.STONE.defaultBlockState());
        w.setBlockAndUpdate(pos.above(), Blocks.STONE.defaultBlockState());
        t.assertTrue(DestinationChunks.findLanding(w, pos, 0, 0).isEmpty(), "Blocked headroom");
        w.removeBlock(pos.above(), false);
        t.assertTrue(DestinationChunks.findLanding(w, pos, 0, 0).orElseThrow().equals(pos), "Clear return");
        t.succeed();
    }
}
