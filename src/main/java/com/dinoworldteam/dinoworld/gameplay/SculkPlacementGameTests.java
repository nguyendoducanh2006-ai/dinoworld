package com.dinoworldteam.dinoworld.gameplay;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("dinoworld")
@PrefixGameTestTemplate(false)
public class SculkPlacementGameTests {
    // Reproduce WorldGenRegion's deferred block entities without depending on a random sculk patch.
    private static void pending(ServerLevel level, BlockPos pos, Block block) {
        level.setBlock(pos, block.defaultBlockState(), Block.UPDATE_CLIENTS);
        var chunk = level.getChunkAt(pos);
        chunk.removeBlockEntity(pos);
        var tag = new CompoundTag();
        tag.putString("id", "DUMMY");
        tag.putInt("x", pos.getX());
        tag.putInt("y", pos.getY());
        tag.putInt("z", pos.getZ());
        chunk.setBlockEntityNbt(tag);
    }

    @GameTest(template = "empty")
    public static void sculkFoundationReplacesPendingEntities(GameTestHelper test) {
        var level = test.getLevel();
        var source = test.absolutePos(new BlockPos(1, 2, 1));
        var start = source.south(2);
        var foundation = new StructureTemplate();
        level.setBlock(source, Blocks.DEEPSLATE_BRICKS.defaultBlockState(), Block.UPDATE_CLIENTS);
        level.setBlock(source.east(), Blocks.DEEPSLATE.defaultBlockState(), Block.UPDATE_CLIENTS);
        foundation.fillFromWorld(level, source, new Vec3i(2, 1, 1), false, null);

        pending(level, start, Blocks.SCULK_SENSOR);
        pending(level, start.east(), Blocks.SCULK_CATALYST);
        var adjacent = start.south();
        pending(level, adjacent, Blocks.SCULK_SENSOR);
        test.assertTrue(DeepDarkRealm.placeHubTemplate(level, start, foundation), "Place Sculk foundation");
        test.assertTrue(level.getBlockState(start).is(Blocks.DEEPSLATE_BRICKS)
                && level.getBlockState(start.east()).is(Blocks.DEEPSLATE), "Foundation was placed");
        for (var pos : new BlockPos[]{start, start.east()}) {
            var chunk = level.getChunkAt(pos);
            test.assertTrue(chunk.getBlockEntityNbt(pos) == null, "Stale pending block entity under foundation at " + pos);
            test.assertTrue(chunk.getBlockEntity(pos) == null, "No live block entity under foundation");
        }
        test.assertTrue(level.getBlockEntity(adjacent) instanceof net.minecraft.world.level.block.entity.SculkSensorBlockEntity,
                "Neighbouring sculk sensor remains functional");
        test.succeed();
    }
}
