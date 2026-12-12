package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.ProtoChunk;
import net.minecraft.world.level.chunk.UpgradeData;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder(DinoWorld.ID)
@PrefixGameTestTemplate(false)
public class HybridChamberGameTests {
    // WorldGenRegion defers entity creation until the generated chunk is promoted.
    private static void defer(ChunkAccess chunk, BlockPos pos) {
        var tag = new CompoundTag();
        tag.putString("id", "DUMMY");
        tag.putInt("x", pos.getX());
        tag.putInt("y", pos.getY());
        tag.putInt("z", pos.getZ());
        chunk.setBlockEntityNbt(tag);
    }

    @GameTest(template = "empty")
    public static void generatedChamberHasOnlyOneStorage(GameTestHelper test) {
        var level = test.getLevel();
        var chamber = BuiltInRegistries.BLOCK.get(DinoWorld.id("hybrid_splicing_chamber"));
        var lower = new BlockPos(107, -49, 64);
        var upper = lower.above();
        var chest = lower.east();
        for (var facing : Direction.Plane.HORIZONTAL) {
            var proto = new ProtoChunk(new ChunkPos(lower), UpgradeData.EMPTY, level,
                    level.registryAccess().registryOrThrow(Registries.BIOME), null);
            var state = chamber.defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING, facing);
            proto.setBlockState(lower, state, false);
            proto.setBlockState(upper, state.setValue(HybridChamber.HALF, DoubleBlockHalf.UPPER), false);
            proto.setBlockState(chest, Blocks.CHEST.defaultBlockState(), false);
            defer(proto, lower);
            defer(proto, upper);
            defer(proto, chest);
            test.assertTrue(proto.getBlockEntityNbt(upper) == null, "Unexpected pending entity on chamber upper half: " + facing);
            var chunk = new LevelChunk(level, proto, null);
            // Old chunks may also supply a packed placeholder at load time.
            defer(chunk, upper);
            test.assertTrue(chunk.getBlockEntityNbt(upper) == null && chunk.getBlockEntity(upper) == null,
                    "Reload must leave the chamber upper half empty");
            test.assertTrue(chunk.getBlockEntity(lower) instanceof LabStorage, "Lower chamber storage missing");
            test.assertTrue(chunk.getBlockEntity(chest) instanceof ChestBlockEntity, "Neighbouring chest missing");
        }
        test.succeed();
    }
}
